"""When can a Calibre DRC rule not fire on a GDS? Deck emptiness analysis and per-GDS verdicts (SPEC 0025).

The kit DRC deck (`drc_catalog.CALIBRE`, sha256 `drc_catalog.SOURCE_SHA`) is read as layer expressions:
the `LAYER` lines, the derived layers (`NAME = ...`), the `DMACRO`s and every rule body. For each rule the
analysis gives `empty_when`: a list of sets of drawn deck layers. If every layer of one set has no polygon
in a GDS (texts do not count), the rule's output is empty on that GDS whatever the geometry is, so Calibre
cannot report a violation of it there. An empty list means no such set is known: the rule can fire.

Emptiness rules (E(X) = "X has no shape"):
- `A AND B`: E(A) or E(B). `A OR B`, `A XOR B`: E(A) and E(B). `A NOT B`: E(A).
- Selecting A by B (`INTERACT`, `INSIDE`, `ENCLOSE`, `CUT`, `TOUCH`, `COIN[CIDENT] [INSIDE|OUTSIDE] EDGE`,
  `INSIDE EDGE`, `TOUCH [INSIDE|OUTSIDE] EDGE`, `WITH EDGE`): E(A) or E(B). With a count constraint or
  negated (`NOT INTERACT`, `NOT INSIDE`, `OUTSIDE`, `OUTSIDE EDGE`, every `NOT ...` form): E(A) only, since
  an empty B can only let more of A through.
- `INT`/`EXT`/`ENC` of one layer: E(A). Of two layers: E(A) or E(B) (no edge pair without both layers).
- Shape operations of one layer (`SIZE` with any options, `HOLES`, `DONUT`, `COPY`, `[NOT] RECTANGLE`,
  `[NOT] WITH WIDTH`, `[NOT] LENGTH`, `CONVEX EDGE`, `EXPAND EDGE`, `OFFGRID`): E(A).
- `EXTENT` (and so `BULK`, `PSUB`, `PWELL`): never empty.
- `NET AREA RATIO` and `DFM PROPERTY`: their output comes from their input layers, so it is empty when
  every input layer is empty (recorded as `conservative`).
- Anything else (`DRAWN SKEW`, unknown keywords or options, chained infix operators without brackets,
  a formula above FORMULA_LIMIT terms): the rule is `fail_closed` and can always fire.

`analyze()` and `verdicts()` need no KLayout. The layer census of a GDS (`census()`) runs KLayout with this
file as the script: `pya.Region(cell.begin_shapes_rec(layer)).count()` per layer and datatype, so a layer
with text labels only counts as absent. A deck layer reads every datatype of its number.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

try:
    from .drc_catalog import CALIBRE, SOURCE_SHA, parse_checks, sha, strip_comments
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from drc_catalog import CALIBRE, SOURCE_SHA, parse_checks, sha, strip_comments

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ANALYSIS = ROOT/'verification/asic/drc-vacuity.json'
CORPUS = ROOT/'verification/asic/drc-vacuity-corpus.json'
FORMULA_LIMIT = 4096
CMP = {'<', '<=', '>', '>=', '==', '!='}
NUMBER = re.compile(r'-?\d+(?:\.\d+)?$')
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(?::\d+)?$')
TOKEN = re.compile(r'==|!=|<=|>=|-?\d+(?:\.\d+)?|[A-Za-z_][A-Za-z0-9_]*(?::\d+)?|\S')

NEVER = frozenset()                    # no set of absent layers empties it
ALWAYS = frozenset({frozenset()})      # empty whatever the GDS holds


class Unknown(Exception):
    """An operation this analysis cannot judge: the rule stays able to fire (fail closed)."""


def _minimal(terms):
    keep = []
    for term in sorted(set(terms), key=lambda t: (len(t), sorted(t))):
        if not any(k <= term for k in keep):
            keep.append(term)
    if len(keep) > FORMULA_LIMIT:
        raise Unknown(f'emptiness formula above {FORMULA_LIMIT} terms')
    return frozenset(keep)


def either(a, b):
    """Empty when a is empty or b is empty."""
    return _minimal(a | b)


def both(a, b):
    """Empty when a and b are both empty."""
    return _minimal(x | y for x in a for y in b)


# Two-operand operators: (keywords, kind). Longest keyword sequence first.
BINARY = sorted([
    (('AND',), 'and'), (('OR',), 'or'), (('XOR',), 'or'), (('NOT',), 'not'),
    (('INTERACT',), 'select'), (('INSIDE',), 'select'), (('ENCLOSE',), 'select'), (('CUT',), 'select'),
    (('TOUCH',), 'select'), (('OUTSIDE',), 'reject'),
    (('INSIDE', 'EDGE'), 'select'), (('OUTSIDE', 'EDGE'), 'reject'), (('WITH', 'EDGE'), 'select'),
    (('TOUCH', 'EDGE'), 'select'), (('TOUCH', 'INSIDE', 'EDGE'), 'select'), (('TOUCH', 'OUTSIDE', 'EDGE'), 'select'),
    (('COIN', 'EDGE'), 'select'), (('COIN', 'INSIDE', 'EDGE'), 'select'), (('COIN', 'OUTSIDE', 'EDGE'), 'select'),
    (('COINCIDENT', 'EDGE'), 'select'), (('COINCIDENT', 'INSIDE', 'EDGE'), 'select'),
    (('COINCIDENT', 'OUTSIDE', 'EDGE'), 'select'),
] + [(('NOT',)+keys, 'reject') for keys in [
    ('INTERACT',), ('INSIDE',), ('ENCLOSE',), ('CUT',), ('TOUCH',), ('OUTSIDE',), ('INSIDE', 'EDGE'),
    ('OUTSIDE', 'EDGE'), ('WITH', 'EDGE'), ('TOUCH', 'EDGE'), ('TOUCH', 'INSIDE', 'EDGE'),
    ('TOUCH', 'OUTSIDE', 'EDGE'), ('COIN', 'EDGE'), ('COIN', 'INSIDE', 'EDGE'), ('COIN', 'OUTSIDE', 'EDGE'),
    ('COINCIDENT', 'EDGE'), ('COINCIDENT', 'INSIDE', 'EDGE'), ('COINCIDENT', 'OUTSIDE', 'EDGE')]],
    key=lambda item: -len(item[0]))
# One-layer shape operations: keywords -> option words allowed after the layer (numbers and CMP always are).
UNARY = {
    ('SIZE',): {'BY', 'STEP', 'TRUNCATE', 'BEVEL', 'UNDEROVER', 'OVERUNDER'},  # + INSIDE OF / OUTSIDE OF layer
    ('HOLES',): set(), ('DONUT',): set(), ('COPY',): set(),
    ('RECTANGLE',): {'BY'}, ('NOT', 'RECTANGLE'): {'BY'},
    ('WITH', 'WIDTH'): set(), ('NOT', 'WITH', 'WIDTH'): set(), ('LENGTH',): set(), ('NOT', 'LENGTH'): set(),
    ('CONVEX', 'EDGE'): {'ANGLE1', 'ANGLE2'}, ('EXPAND', 'EDGE'): {'INSIDE', 'OUTSIDE', 'BY'},
    ('OFFGRID',): set(),
}
MEASURE = {'INT', 'EXT', 'ENC'}
MEASURE_OPTIONS = {'ABUT', 'SINGULAR', 'REGION', 'OVERLAP', 'OPPOSITE', 'CONNECTED'}
# Statements outside rule bodies that define no layer.
TOP_IGNORED = {'DRC', 'FLAG', 'PRECISION', 'RESOLUTION', 'UNIT', 'TEXT', 'LAYOUT', 'CONNECT', 'SCONNECT', 'GROUP'}


def tokens(text):
    return TOKEN.findall(text)


def statements(body, first_line):
    """Split a comment-masked block into (tokens, line) statements: one per line, a line starting with `[`
    or following an unclosed bracket continues the statement before it."""
    result = []
    for offset, line in enumerate(body.split('\n')):
        found = tokens(line)
        if not found:
            continue
        if result and (found[0] == '[' or _depth(result[-1][0]) > 0):
            result[-1] = (result[-1][0]+found, result[-1][1])
        else:
            result.append((found, first_line+offset))
    return result


def _depth(found):
    return sum((t in '([') - (t in ')]') for t in found)


def read_deck(text):
    """Base layers, derived layers, macros and rule bodies of the deck, with line numbers."""
    clean = strip_comments(text)
    header = re.compile(r'(?m)^(?:DMACRO[ \t]+(\w+)((?:[ \t]+\w+)*)|([A-Za-z0-9_][A-Za-z0-9_.]*))[ \t]*\{')
    rules, macros, top = {}, {}, list(clean)
    position = 0
    for match in header.finditer(clean):
        if match.start() < position:
            continue
        end, depth = match.end(), 1
        while end < len(clean) and depth:
            depth += (clean[end] == '{') - (clean[end] == '}')
            end += 1
        if depth:
            raise ValueError('unterminated block at line '+str(clean.count('\n', 0, match.start())+1))
        line = clean.count('\n', 0, match.start())+1
        body = statements(clean[match.end():end-1], line)
        if match[1]:
            macros[match[1]] = {'params': match[2].split(), 'body': body, 'line': line}
        else:
            rules[match[3]] = {'line': line, 'body': body}
        for i in range(match.start(), end):
            if top[i] != '\n':
                top[i] = ' '
        position = end
    if set(rules) != set(parse_checks(text)):
        raise ValueError('rule blocks differ from drc_catalog.parse_checks')
    layers, defs = {}, {}
    for found, line in statements(''.join(top), 1):
        if found[0] == 'LAYER':
            if len(found) != 3 or not NAME.match(found[1]) or not found[2].isdigit():
                raise ValueError(f'line {line}: unsupported LAYER statement')
            layers[found[1]] = {'number': int(found[2]), 'line': line}
        elif len(found) > 2 and found[1] == '=' and NAME.match(found[0]):
            if found[0] in defs:
                raise ValueError(f'line {line}: {found[0]} defined twice')
            defs[found[0]] = {'tokens': found[2:], 'line': line}
        elif found[0] not in TOP_IGNORED:
            raise ValueError(f'line {line}: unreviewed top-level statement {found[0]}')
    if set(layers) & set(defs):
        raise ValueError('a name is both a LAYER and a derived layer')
    return {'layers': layers, 'defs': defs, 'macros': macros, 'rules': rules}


class Trace:
    def __init__(self):
        self.lines, self.unknown, self.conservative = set(), set(), set()

    def merge(self, other):
        self.lines |= other.lines
        self.unknown |= other.unknown
        self.conservative |= other.conservative


class Analyzer:
    def __init__(self, deck):
        self.deck = deck
        self.cache = {}
        self.active = []
        words = {w for keys, _ in BINARY for w in keys} | {w for keys in UNARY for w in keys} | MEASURE
        words |= MEASURE_OPTIONS | {'EXTENT', 'DRAWN', 'NET', 'DFM', 'CMACRO', 'OF', 'BY'}
        clash = words & (set(deck['layers']) | set(deck['defs']))
        if clash:
            raise ValueError('layer names that are also operator words: '+', '.join(sorted(clash)))
        self.words = words

    # -- names
    def is_layer(self, name, scope):
        return name in scope or name in self.deck['defs'] or name in self.deck['layers']

    def layer(self, name, scope, trace):
        if name in scope:
            entry = scope[name]
            if entry.get('busy'):
                raise Unknown('local layer defined through itself: '+name)
            if 'formula' not in entry:
                entry['busy'] = True
                local = Trace()
                local.lines.add(entry['line'])
                try:
                    entry['formula'] = self.statement_value(entry['tokens'], entry['line'], scope, local)
                except Unknown as error:
                    local.unknown.add(f'line {entry["line"]}: {error}')
                    entry['formula'] = NEVER
                entry['trace'] = local
                entry['busy'] = False
            trace.merge(entry['trace'])
            return entry['formula']
        if name in self.deck['layers']:
            trace.lines.add(self.deck['layers'][name]['line'])
            return frozenset({frozenset({name})})
        if name in self.deck['defs']:
            if name not in self.cache:
                if name in self.active:
                    raise Unknown('derived layer defined through itself: '+name)
                self.active.append(name)
                entry, local = self.deck['defs'][name], Trace()
                local.lines.add(entry['line'])
                try:
                    formula = self.statement_value(entry['tokens'], entry['line'], {}, local)
                except Unknown as error:
                    local.unknown.add(f'line {entry["line"]} ({name}): {error}')
                    formula = NEVER
                self.active.pop()
                self.cache[name] = (formula, local)
            formula, local = self.cache[name]
            trace.merge(local)
            return formula
        raise Unknown('undefined layer '+name)

    # -- statements
    def expand(self, found, line, trace):
        """CMACRO name args -> the macro's statements with the arguments substituted."""
        name, args = found[1], found[2:]
        macro = self.deck['macros'].get(name)
        if macro is None or len(args) != len(macro['params']):
            raise Unknown(f'CMACRO {name} unknown or wrong argument count')
        if any(not (NAME.match(a) or NUMBER.match(a)) for a in args):
            raise Unknown(f'CMACRO {name}: an argument is not a single name or number')
        trace.lines.add(macro['line'])
        mapping = dict(zip(macro['params'], args))
        return [([mapping.get(t, t) for t in body], line) for body, _ in macro['body']]

    def statement_value(self, found, line, scope, trace):
        if found[0] == 'CMACRO':
            body = self.expand(found, line, trace)
            if len(body) != 1:
                raise Unknown(f'CMACRO {found[1]} gives {len(body)} outputs where one layer is needed')
            found = body[0][0]
        if found[:2] == ['DFM', 'PROPERTY']:
            names = [t for t in found[2:] if NAME.match(t) and self.is_layer(t, scope)]
            if not names or found[2] not in names:
                raise Unknown('DFM PROPERTY without a known primary layer')
            trace.conservative.add('DFM PROPERTY: empty when every input layer is empty')
            formula = ALWAYS
            for name in names:
                formula = both(formula, self.layer(name, scope, trace))
            return formula
        value, i = self.expr(found, 0, scope, trace)
        if i != len(found):
            raise Unknown('unparsed words: '+' '.join(found[i:i+6]))
        return value

    def rule(self, name):
        entry = self.deck['rules'][name]
        trace, scope, outputs = Trace(), {}, []
        trace.lines.add(entry['line'])
        pending = []
        for found, line in entry['body']:
            if len(found) > 2 and found[1] == '=' and NAME.match(found[0]):
                if found[0] in scope:
                    trace.unknown.add(f'line {line}: local {found[0]} assigned twice')
                scope[found[0]] = {'tokens': found[2:], 'line': line}
            elif found[0] == 'CMACRO':
                try:
                    pending += self.expand(found, line, trace)
                except Unknown as error:
                    trace.unknown.add(f'line {line}: {error}')
            else:
                pending.append((found, line))
        for found, line in pending:
            trace.lines.add(line)
            try:
                outputs.append(self.statement_value(found, line, scope, trace))
            except Unknown as error:
                trace.unknown.add(f'line {line}: {error}')
        if not outputs and not trace.unknown:
            trace.unknown.add('no output statement')
        formula = ALWAYS
        try:
            for value in outputs:
                formula = both(formula, value)
        except Unknown as error:  # a formula above FORMULA_LIMIT closes this rule, not the whole analysis
            trace.unknown.add(str(error))
        if trace.unknown:
            formula = NEVER
        return {'source_line': entry['line'],
                'empty_when': sorted(sorted(term) for term in formula),
                'deck_lines': sorted(trace.lines),
                'fail_closed': sorted(trace.unknown),
                'conservative': sorted(trace.conservative)}

    # -- expressions
    def match(self, found, i, table):
        for keys, kind in table:
            if tuple(found[i:i+len(keys)]) == keys:
                return keys, kind
        return None, None

    def expr(self, found, i, scope, trace):
        left, i, prefix = self.operand(found, i, scope, trace)
        keys, kind = self.match(found, i, BINARY)
        if keys is None:
            return left, i
        if prefix:
            raise Unknown('infix operator after a prefix operation without brackets')
        right, i, _ = self.operand(found, i+len(keys), scope, trace)
        value, i = self.combine(kind, left, right, found, i)
        if self.match(found, i, BINARY)[0] is not None:
            raise Unknown('two infix operators without brackets')
        return value, i

    def combine(self, kind, left, right, found, i):
        constrained = i < len(found) and found[i] in CMP
        while i < len(found) and (found[i] in CMP or NUMBER.match(found[i])):
            i += 1
        if constrained and kind != 'select':
            raise Unknown('count constraint on '+kind)
        if kind in ('and', 'select') and not constrained:
            return either(left, right), i
        if kind == 'or':
            return both(left, right), i
        return left, i  # not, reject, select with a count constraint

    def operand(self, found, i, scope, trace):
        """(formula, next index, is a prefix operation)."""
        if i >= len(found):
            raise Unknown('missing operand')
        word = found[i]
        if word == '(':
            value, i = self.expr(found, i+1, scope, trace)
            if i >= len(found) or found[i] != ')':
                raise Unknown('unbalanced bracket')
            return value, i+1, False
        if word == 'EXTENT':
            if i+1 < len(found) and found[i+1] not in (')',) and self.is_layer(found[i+1], scope):
                raise Unknown('EXTENT of a layer')
            return NEVER, i+1, True
        if word in ('DRAWN',):
            raise Unknown(word+' '+' '.join(found[i+1:i+2]))
        if found[i:i+3] == ['NET', 'AREA', 'RATIO']:
            i, names = i+3, []
            while i < len(found) and NAME.match(found[i]) and self.is_layer(found[i], scope):
                names.append(found[i])
                i += 1
            if not names:
                raise Unknown('NET AREA RATIO without layers')
            i = self.options(found, i, set())
            trace.conservative.add('NET AREA RATIO: empty when every input layer is empty')
            formula = ALWAYS
            for name in names:
                formula = both(formula, self.layer(name, scope, trace))
            return formula, i, True
        if word in MEASURE:
            first, i = self.measured(found, i+1, scope, trace)
            value = first
            if i < len(found) and (found[i] in ('(', '[') or (NAME.match(found[i]) and self.is_layer(found[i], scope))):
                second, i = self.measured(found, i, scope, trace)
                value = either(first, second)
            i = self.options(found, i, MEASURE_OPTIONS, measure=True)
            return value, i, True
        for keys, allowed in sorted(UNARY.items(), key=lambda item: -len(item[0])):
            if tuple(found[i:i+len(keys)]) == keys:
                value, i, _ = self.operand(found, i+len(keys), scope, trace)
                i = self.options(found, i, allowed)
                # SIZE ... INSIDE OF / OUTSIDE OF layer only limits the growth of the first layer.
                while keys == ('SIZE',) and found[i:i+1] in (['INSIDE'], ['OUTSIDE']) and found[i+1:i+2] == ['OF']:
                    _, i, _ = self.operand(found, i+2, scope, trace)
                    i = self.options(found, i, allowed)
                return value, i, True
        keys, kind = self.match(found, i, BINARY)
        if keys is not None:
            left, i, _ = self.operand(found, i+len(keys), scope, trace)
            right, i, _ = self.operand(found, i, scope, trace)
            value, i = self.combine(kind, left, right, found, i)
            return value, i, True
        if NAME.match(word) and word not in self.words:
            return self.layer(word, scope, trace), i+1, False
        raise Unknown('unknown operation '+word)

    def measured(self, found, i, scope, trace):
        if i < len(found) and found[i] == '[':
            if found[i+2:i+3] != [']'] or not NAME.match(found[i+1]):
                raise Unknown('unsupported bracketed operand')
            return self.layer(found[i+1], scope, trace), i+3
        value, i, prefix = self.operand(found, i, scope, trace)
        if prefix:
            raise Unknown('measurement of a prefix operation without brackets')
        return value, i

    def options(self, found, i, allowed, measure=False):
        while i < len(found) and found[i] != ')':
            word = found[i]
            if word in CMP or NUMBER.match(word) or word in allowed:
                i += 1
            elif measure and word == 'NOT' and found[i+1:i+2] == ['CONNECTED']:
                i += 2
            else:
                break
        return i


def analyze(text):
    """Analysis document of a deck text: every active rule with its emptiness condition."""
    deck = read_deck(text)
    analyzer = Analyzer(deck)
    rules = {name: analyzer.rule(name) for name in deck['rules']}
    return {'layers': {name: value['number'] for name, value in sorted(deck['layers'].items())},
            'rules': rules}


def document(pdk):
    """The committed analysis file's content for the kit at pdk (deck hash checked)."""
    data = (Path(pdk)/CALIBRE).read_bytes()
    if sha(data) != SOURCE_SHA:
        raise ValueError('unreviewed Calibre DRC source')
    result = analyze(data.decode())
    return {'version': 1, 'deck': {'path': CALIBRE, 'sha256': SOURCE_SHA},
            'generator': 'scripts/asic/drc_vacuity.py analyze',
            'note': 'empty_when: if every layer of one list has no polygon in the GDS, the rule cannot fire there. '
                    '[] = it can always fire. Layer names are the deck LAYER names; numbers in `layers`.',
            **result}


def validate(pdk, path=ANALYSIS):
    """Raise unless the committed analysis equals the one made from the kit deck now."""
    committed = json.loads(Path(path).read_text(encoding='utf-8'))
    if committed != json.loads(json.dumps(document(pdk))):
        raise ValueError(f'{Path(path).name} differs from the kit deck analysis; rerun drc_vacuity.py analyze')
    return committed


def load(path=ANALYSIS):
    return json.loads(Path(path).read_text(encoding='utf-8'))


# DRC-only marker layers whose device is drawn on other layers (design rule v1.1 layer table: ESDI 26 "ESD
# implant", ESDD 59 "ESD device drain electrode", ESD 52 "ESD device region for DRC"). A rule that is empty only
# because the marker is missing while those device layers are present is `marker_absent`, not `impossible`:
# Calibre does not check that device either (unverified esd-marker-absent).
MARKERS = {'ESD': ('ESDI', 'ESDD')}


def verdicts(analysis, rule_ids, present):
    """Per rule: `impossible` (a device layer it needs is absent), `marker_absent` (only a missing DRC marker
    empties it while the marked device is drawn) with the absent layers, or `possible`.

    present: GDS layer numbers holding at least one polygon (any datatype)."""
    numbers = analysis['layers']
    impossible, marker_absent, possible = {}, {}, []

    def marker_only(term):
        return any(name in MARKERS and any(numbers[d] in present for d in MARKERS[name]) for name in term)

    for rule in rule_ids:
        conditions = analysis['rules'][rule]['empty_when']
        if any(not term for term in conditions):
            raise ValueError(f'{rule}: an empty layer set would make it impossible on every GDS')
        terms = [term for term in conditions if all(numbers[name] not in present for name in term)]
        real = [term for term in terms if not marker_only(term)]
        if real or terms:
            term = min(real or terms, key=lambda t: (len(t), t))
            (impossible if real else marker_absent)[rule] = [f'{name}({numbers[name]})' for name in term]
        else:
            possible.append(rule)
    return {'impossible': impossible, 'marker_absent': marker_absent, 'possible': sorted(possible)}


def unported(catalog):
    return [rule['id'] for rule in catalog['rules'] if rule['implementation'] != 'geometry_port']


def describe(result, limit=None):
    """One Korean line per reason group: `CAP(53) 없음: 15.CAP.W2, ...`; marker_absent groups say so."""
    groups = {}
    for rule, absent in result['impossible'].items():
        groups.setdefault(', '.join(absent)+' 없음', []).append(rule)
    for rule, absent in result.get('marker_absent', {}).items():
        groups.setdefault(', '.join(absent)+' 표시층 없음(소자는 있음, 열린 항목 esd-marker-absent)', []).append(rule)
    lines = [f'{reason}: {", ".join(rules)}' for reason, rules in sorted(groups.items())]
    return lines if limit is None else lines[:limit]


# -- KLayout layer census ---------------------------------------------------------------------------------
def _klayout_census():
    """Run inside KLayout: SSC_CENSUS_IN is a JSON list of {gds, top?}; writes per GDS the polygon count per
    layer number (summed over datatypes, texts excluded) and, when SSC_CENSUS_HASH is set, mutate's
    geometry_sha256 of the top cell."""
    import pya
    jobs = json.loads(Path(os.environ['SSC_CENSUS_IN']).read_text(encoding='utf-8'))
    out = []
    for job in jobs:
        layout = pya.Layout()
        layout.read(job['gds'])
        tops = [cell for cell in layout.top_cells()]
        if job.get('top'):
            top = layout.cell(job['top'])
            if top is None:
                raise ValueError(f'{job["gds"]}: no cell {job["top"]}')
        elif len(tops) == 1:
            top = tops[0]
        else:
            raise ValueError(f'{job["gds"]}: {len(tops)} top cells and no --top')
        counts = {}
        for index in layout.layer_indexes():
            info = layout.get_info(index)
            # count(), not is_empty(): a Region from text labels only is "not empty" but has no polygon.
            found = pya.Region(top.begin_shapes_rec(index)).count()
            if found:
                counts[str(info.layer)] = counts.get(str(info.layer), 0)+found
        record = {'gds': job['gds'], 'top': top.name, 'dbu': round(layout.dbu, 9),
                  'layers': dict(sorted(counts.items(), key=lambda item: int(item[0])))}
        if os.environ.get('SSC_CENSUS_HASH'):
            sys.path.insert(0, str(HERE))
            from mutate import geometry_sha256
            record['geometry_sha256'], record['polygons'] = geometry_sha256(layout, top)
        out.append(record)
    Path(os.environ['SSC_CENSUS_OUT']).write_text(json.dumps(out, indent=1)+'\n', encoding='utf-8')


def census(jobs, klayout='klayout', geometry_hash=False, timeout=1800):
    """Layer census of GDS files with KLayout. jobs: [{'gds': path, 'top': name or None}]."""
    with tempfile.TemporaryDirectory() as work:
        given, out = Path(work)/'in.json', Path(work)/'out.json'
        given.write_text(json.dumps([{'gds': str(Path(j['gds']).resolve()), 'top': j.get('top')} for j in jobs]),
                         encoding='utf-8')
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', SSC_CENSUS_IN=str(given), SSC_CENSUS_OUT=str(out),
                   PYTHONDONTWRITEBYTECODE='1')
        if geometry_hash:
            env['SSC_CENSUS_HASH'] = '1'
        done = subprocess.run([klayout, '-b', '-r', str(Path(__file__).resolve())], env=env,
                              capture_output=True, text=True, timeout=timeout)
        if done.returncode or not out.is_file():
            raise RuntimeError('KLayout layer census failed: '+(done.stdout+done.stderr)[-2000:])
        return json.loads(out.read_text(encoding='utf-8'))


def present(record):
    """Layer numbers with polygons: census output ({number: count}) or a corpus record ([numbers])."""
    layers = record['layers']
    if isinstance(layers, dict):
        return {int(number) for number, count in layers.items() if count}
    return {int(number) for number in layers}


def build_corpus(mutation_dirs, chips, golden_dir=ROOT/'verification/reliability/golden', klayout='klayout'):
    """drc-vacuity-corpus.json content: layer census of Calibre-checked GDS that are not in the repository.

    mutation_dirs: {golden folder: GDS folder}; every GDS of the golden must be there and its
    mutate.geometry_sha256 must equal the golden's. chips: [(golden folder, gds path, top or None)]; the
    file sha256 binds the record to the golden's gds_sha256 / sha256."""
    import hashlib
    records = []
    for golden, folder in sorted(mutation_dirs.items()):
        doc = json.loads((Path(golden_dir)/golden/'golden.json').read_text(encoding='utf-8'))
        entries = {entry['gds']: entry for entry in doc['mutations']}
        files = sorted(Path(folder).glob('*.gds'))
        if {f.name for f in files} != set(entries):
            raise ValueError(f'{folder}: GDS files differ from {golden}')
        for f, rec in zip(files, census([{'gds': f} for f in files], klayout, geometry_hash=True, timeout=3600)):
            if rec['geometry_sha256'] != entries[f.name]['geometry_sha256']:
                raise ValueError(f'{golden}/{f.name}: geometry differs from the golden')
            records.append({'name': f.name, 'golden': golden, 'binding': 'geometry_sha256',
                            'sha256': rec['geometry_sha256'], 'top': rec['top'], 'layers': sorted(present(rec))})
    found = census([{'gds': gds, 'top': top} for _, gds, top in chips], klayout) if chips else []
    for (golden, gds, _), rec in zip(chips, found):
        records.append({'name': rec['top'], 'golden': golden, 'binding': 'file_sha256',
                        'sha256': hashlib.sha256(Path(gds).read_bytes()).hexdigest(), 'top': rec['top'],
                        'layers': sorted(present(rec))})
    return {'version': 1, 'generator': 'scripts/asic/drc_vacuity.py corpus',
            'note': 'KLayout census (Region count per layer, every datatype, texts excluded) of Calibre-checked GDS '
                    'kept outside the repository. sha256 binds a record to its golden: mutate.geometry_sha256 '
                    'for mutations, the file sha256 for chips. layers: GDS layer numbers holding polygons.',
            'gds': records}


def write_corpus(doc, path):
    """One record per line: the file stays reviewable and diffs stay small."""
    lines = [json.dumps(record, separators=(',', ':')) for record in doc['gds']]
    head = json.dumps({k: value for k, value in doc.items() if k != 'gds'}, ensure_ascii=False)[:-1]
    text = head+', "gds": [\n'+',\n'.join(lines)+'\n]}\n'
    Path(path).write_text(text, encoding='utf-8', newline='\n')


# -- Calibre cross-check ----------------------------------------------------------------------------------
def _fixture_layers(case):
    return {int(layer) for layer, _shape in case['shapes']}


def golden_runs(golden_dir=ROOT/'verification/reliability/golden', corpus=CORPUS, catalog=None):
    """Every Calibre DRC-deck run in the golden folder whose drawn layers are known here.

    Fixture goldens (also pending ones) bind to fixture definitions through case_sha256 (layers = the
    definition's shape layers). Mutation and chip goldens bind to the layer census in drc-vacuity-corpus.json
    through geometry_sha256 / sha256. Returns (runs, unbound): runs are
    {'source', 'gds', 'present', 'fired'}; unbound lists runs whose layers are not known."""
    sys.path.insert(0, str(HERE))
    from drc_cases import cases
    from drc_cases_pending import records
    from reliability import case_sha256
    catalog = catalog or json.loads((ROOT/'verification/asic/drc-rules.json').read_text(encoding='utf-8'))
    drc_rules = {rule['id'] for rule in catalog['rules']}
    definitions = {case_sha256(case): case for case in cases()}
    for record in records():
        definitions.setdefault(case_sha256(record['case']), record['case'])
    census_doc = json.loads(Path(corpus).read_text(encoding='utf-8'))
    by_hash = {}
    for record in census_doc['gds']:
        by_hash.setdefault(record['sha256'], record)
    runs, unbound = [], []
    golden_dir = Path(golden_dir)
    for path in sorted(golden_dir.glob('*/golden.json')):
        source = path.parent.name
        doc = json.loads(path.read_text(encoding='utf-8'))
        for entry in doc.get('fixtures', []):
            if entry.get('deck', 'DRC') != 'DRC' or entry['calibre'] == 'refused':
                continue
            case = definitions.get(entry['case_sha256'])
            fired = {entry['rule']} if entry['calibre'] == 'fired' else set()
            fired |= {rule for rule, count in entry.get('other_rules', {}).items() if count}
            fired &= drc_rules
            if case is None:
                unbound.append(f'{source}/{entry["gds"]}')
                continue
            if case['rule'] not in drc_rules:
                continue  # an ANT deck fixture: no DRC deck run
            runs.append({'source': source, 'gds': entry['gds'], 'present': _fixture_layers(case), 'fired': fired,
                         'case_sha256': entry['case_sha256']})
        for entry in doc.get('mutations', []):
            if entry['calibre'] != 'ok':
                continue
            record = by_hash.get(entry['geometry_sha256'])
            fired = {rule for rule, count in entry['rules_fired'].items() if count} & drc_rules
            if record is None:
                unbound.append(f'{source}/{entry["gds"]}')
                continue
            runs.append({'source': source, 'gds': entry['gds'], 'present': present(record), 'fired': fired})
    for path in sorted(golden_dir.glob('*/vacuity.json')):
        # Layer-removed fixtures (SPEC 0025 direct evidence): the repository definition minus one GDS layer.
        for entry in json.loads(path.read_text(encoding='utf-8'))['fixtures']:
            if entry['calibre'] == 'refused':
                continue
            case = removed_layer_case(definitions.get(entry['source_case_sha256']), entry)
            if case is None or case_sha256(case) != entry['case_sha256']:
                unbound.append(f'{path.parent.name}/{entry["gds"]}')
                continue
            fired = {entry['rule']} if entry['calibre'] == 'fired' else set()
            fired |= {rule for rule, count in entry.get('other_rules', {}).items() if count}
            runs.append({'source': path.parent.name, 'gds': entry['gds'], 'present': _fixture_layers(case),
                         'fired': fired & drc_rules, 'source_case_sha256': entry['source_case_sha256'],
                         'removed_layer': entry['removed_layer']})
    for path in sorted(golden_dir.glob('*/summary.json')):
        for name, digest, fired in _chip_runs(json.loads(path.read_text(encoding='utf-8')), drc_rules):
            record = by_hash.get(digest)
            if record is None:
                unbound.append(f'{path.parent.name}/{name}')
                continue
            runs.append({'source': path.parent.name, 'gds': name, 'present': present(record), 'fired': fired})
    return runs, unbound


def removed_layer_case(source, entry):
    """The layer-removed variant of a fixture definition as build_c14.py made it (its hash binds it to the golden)."""
    if source is None:
        return None
    shapes = [shape for shape in source['shapes'] if int(shape[0]) != entry['removed_layer']]
    return dict(rule=entry['rule'], label=entry['label'], shapes=shapes, fail=entry['fail'],
                hierarchy=source['hierarchy'], dbu=source['dbu'], raises=False)


def direct_evidence(analysis, runs, rule_ids=None):
    """Per rule, the layer-removed runs where Calibre fired it on the source fixture and reported 0 once the layer
    was gone, while the analysis says it is impossible there: [(gds, removed layer number)]. This is direct
    Calibre evidence for the condition, unlike cross_check, which only shows conditions are not too strong."""
    rule_ids = set(analysis['rules'] if rule_ids is None else rule_ids)
    fired_by_case = {}
    for run in runs:
        if 'case_sha256' in run:
            fired_by_case.setdefault(run['case_sha256'], set()).update(run['fired'])
    evidence = {}
    for run in runs:
        if 'removed_layer' not in run:
            continue
        result = verdicts(analysis, sorted(rule_ids), run['present'])
        claimed = set(result['impossible']) | set(result['marker_absent'])
        for rule in sorted((fired_by_case.get(run['source_case_sha256'], set()) - run['fired']) & claimed):
            evidence.setdefault(rule, []).append((run['gds'], run['removed_layer']))
    return evidence


def weak_conditions(analysis, runs, rule_ids):
    """(rule, layer name) pairs the cross-check cannot refute: the layer is drawn in every run where Calibre fired
    the rule, and [layer] is not already a condition of it. Such a wrong condition would pass unnoticed."""
    numbers = analysis['layers']
    weak = set()
    for rule in rule_ids:
        present_sets = [set(run['present']) for run in runs if rule in run['fired']]
        if not present_sets:
            continue
        singles = {term[0] for term in analysis['rules'][rule]['empty_when'] if len(term) == 1}
        common = set.intersection(*present_sets)
        weak |= {(rule, name) for name, number in numbers.items() if number in common and name not in singles}
    return weak


def import_direct(manifest, counts_csv, meta):
    """vacuity.json content from the C14 manifest (variant definitions) and Calibre's calibre_counts.csv."""
    import csv
    variants = {Path(v['gds']).name: v for v in json.loads(Path(manifest).read_text(encoding='utf-8'))['variants']}
    fixtures = []
    with open(counts_csv, newline='', encoding='utf-8') as stream:
        for row in csv.DictReader(stream):
            v = variants.pop(Path(row['gds']).name)
            refused = row['status'] == 'refused'
            count = 0 if refused else int(row['target_rule_count'])
            other = {}
            for item in filter(None, row['other_rules_fired'].split(';')):
                name, value = item.rsplit(':', 1)
                other[name] = int(value)
            fixtures.append({'gds': Path(row['gds']).name, 'rule': v['case']['rule'], 'label': v['case']['label'],
                             'fail': v['case']['fail'], 'case_sha256': v['case_sha256'],
                             'source_case_sha256': v['source_case_sha256'], 'removed_layer': v['removed_layer'],
                             'calibre': 'refused' if refused else 'fired' if count else 'clean',
                             'target_count': count, 'other_rules': other,
                             'calibre_exit': int(row['calibre_exit']) if row['calibre_exit'] else None})
    if variants:
        raise ValueError(f'{len(variants)} variants have no Calibre row')
    return {'meta': meta, 'fixtures': fixtures}


def _chip_runs(doc, drc_rules):
    """(name, sha256, fired rules) of chip goldens with a Calibre DRC result."""
    for name, design in doc.get('designs', {}).items():
        calibre = design.get('calibre', {})
        if 'drc' in calibre and 'gds_sha256' in design:
            if calibre['drc'] != 0:
                raise ValueError(f'{name}: chip golden gives a DRC total without per-rule counts')
            yield name, design['gds_sha256'], set()
    for item in doc.get('gds', []):
        if 'calibre_drc' in item and 'sha256' in item:
            yield item['name'], item['sha256'], {r for r, c in item['calibre_drc'].items() if c} & drc_rules


def cross_check(analysis, runs, rule_ids=None):
    """Calibre fired a rule the analysis calls impossible on that GDS = an analysis error.

    By itself this only shows the conditions are not too strong where Calibre fired: a layer present in every
    fired run of a rule could be wrongly named in its condition without a contradiction (the 2026-11-29 review
    planted such conditions: 196 of 2,251 on the chip-claimed rules went unnoticed). The layer-removed golden
    (vacuity.json, C14) gives direct evidence (direct_evidence) and leaves 7 such pairs open (weak_conditions)."""
    rule_ids = sorted(analysis['rules']) if rule_ids is None else rule_ids
    contradictions, fired_pairs, impossible_pairs = [], 0, 0
    fired_rules = set()
    for run in runs:
        result = verdicts(analysis, rule_ids, run['present'])
        claimed = dict(result['impossible'], **result['marker_absent'])  # both claim Calibre reports nothing
        impossible_pairs += len(claimed)
        for rule in sorted(run['fired'] & set(rule_ids)):
            fired_pairs += 1
            fired_rules.add(rule)
            if rule in claimed:
                contradictions.append(f'{run["source"]}/{run["gds"]}: Calibre fired {rule}, analysis says '
                                      f'impossible ({", ".join(claimed[rule])} absent)')
    return {'runs': len(runs), 'fired_pairs': fired_pairs, 'fired_rules': sorted(fired_rules),
            'impossible_pairs': impossible_pairs, 'contradictions': contradictions}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    one = sub.add_parser('analyze', help='write the deck emptiness analysis (verification/asic/drc-vacuity.json)')
    one.add_argument('--pdk', type=Path, required=True)
    one.add_argument('--out', type=Path, default=ANALYSIS)
    one = sub.add_parser('gds', help='verdicts of the unported rules on one GDS')
    one.add_argument('--gds', type=Path, required=True)
    one.add_argument('--top')
    one.add_argument('--all-rules', action='store_true', help='every active rule, not only unported ones')
    one = sub.add_parser('census', help='layer census of GDS files for drc-vacuity-corpus.json')
    one.add_argument('--gds', type=Path, nargs='+', required=True)
    one.add_argument('--hash', action='store_true', help='also mutate.geometry_sha256 of the top cell')
    one.add_argument('--out', type=Path, required=True)
    one = sub.add_parser('corpus', help='write drc-vacuity-corpus.json from the mutation corpora and chip GDS')
    one.add_argument('--mutations', action='append', default=[], metavar='GOLDEN=DIR')
    one.add_argument('--chip', action='append', default=[], metavar='GOLDEN=GDS[@TOP]')
    one.add_argument('--out', type=Path, default=CORPUS)
    one = sub.add_parser('import-direct', help='golden vacuity.json from a layer-removed Calibre batch (C14)')
    one.add_argument('--manifest', type=Path, required=True)
    one.add_argument('--counts', type=Path, required=True)
    one.add_argument('--meta', type=Path, required=True, help='JSON: calibre_version, deck_sha256, tarball sha256, ...')
    one.add_argument('--out', type=Path, required=True)
    sub.add_parser('cross-check', help='Calibre goldens against the analysis (no KLayout)')
    args = parser.parse_args(argv)
    if args.command == 'analyze':
        args.out.write_text(json.dumps(document(args.pdk), indent=1, ensure_ascii=False)+'\n', encoding='utf-8')
        print(f'wrote {args.out}')
    elif args.command == 'gds':
        catalog = json.loads((ROOT/'verification/asic/drc-rules.json').read_text(encoding='utf-8'))
        analysis = load()
        rules = [r['id'] for r in catalog['rules']] if args.all_rules else unported(catalog)
        record = census([{'gds': args.gds, 'top': args.top}])[0]
        result = verdicts(analysis, rules, present(record))
        print(json.dumps({'top': record['top'], 'layers': record['layers'], 'rules': len(rules),
                          'impossible': len(result['impossible']), 'marker_absent': sorted(result['marker_absent']),
                          'possible': result['possible']}, indent=1))
        print('\n'.join(describe(result)))
    elif args.command == 'census':
        records = census([{'gds': g} for g in args.gds], geometry_hash=args.hash)
        args.out.write_text(json.dumps(records, indent=1)+'\n', encoding='utf-8')
    elif args.command == 'corpus':
        mutations = dict(item.split('=', 1) for item in args.mutations)
        chips = []
        for item in args.chip:
            golden, rest = item.split('=', 1)
            gds, _, top = rest.partition('@')
            chips.append((golden, gds, top or None))
        write_corpus(build_corpus(mutations, chips), args.out)
        print(f'wrote {args.out}')
    elif args.command == 'import-direct':
        if args.out.exists():
            raise SystemExit(f'{args.out} exists; golden files are never overwritten')
        doc = import_direct(args.manifest, args.counts, json.loads(args.meta.read_text(encoding='utf-8')))
        args.out.write_text(json.dumps(doc, indent=1, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')
        print(f'wrote {args.out}: {len(doc["fixtures"])} entries')
    else:
        runs, unbound = golden_runs()
        result = cross_check(load(), runs)
        print(json.dumps(dict(result, unbound=len(unbound)), indent=1, ensure_ascii=False))
        return int(bool(result['contradictions'] or unbound))
    return 0


if os.environ.get('SSC_CENSUS_IN'):  # run by KLayout from census()
    _klayout_census()
elif __name__ == '__main__':
    raise SystemExit(main())
