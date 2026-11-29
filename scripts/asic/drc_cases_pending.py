"""Fixtures of DRC/ANT rules KLayout does not implement yet, with their Calibre verdicts (2026-11-28).

The three groups were written outside this repository in the `drc_cases.py` format and run through
Calibre one GDS at a time (golden: verification/reliability/golden/drc-unported-20261128/):

- C1a: front-end rules (well, active, poly, implant, contact) + FLAG SKEW / ACUTE / NONSIMPLE, 229 fixtures
- C1b: metal/via/pad spacing and enclosure + all 12 RULECHECKs of the separate ANT deck, 330 fixtures
- C1c: device-recognition rules (resistor, PIP cap, BJT, ESD, latch-up, diodes), 298 fixtures

A fourth group answers what the ports left open (golden: verification/reliability/golden/drc-unported-20261128b/):

- C10: 132 fixtures (DRC deck 109, ANT deck 23) for batch 1/2/3/4, the global input flags and the antenna
  connectivity. Only 34 are pending here: the batch 2 rules (EXTENT, NWELL strap, tap distance; 19) and the
  flags OFFGRID / ACUTE / NONSIMPLE (15). The batch 1, batch 4 and ANT fixtures moved to drc_cases.py with
  this branch (golden/drc-fixtures-20261128g, golden/ant-fixtures-20261128b); the batch 3 ones (33) moved with
  batch 3 (golden/drc-fixtures-20261128f) and are left out here as MOVED_RULES.

`drc_cases_pending_c1a.py`, `_c1b.py` and `_c1c.py` are the generator files copied unchanged (line endings
LF), so `reliability.case_sha256` of every case equals the hash in the manifest of the GDS Calibre read.
`fail` was our hypothesis; three fixtures are corrected below to what Calibre reported, and each record keeps
the hash of the definition Calibre ran (`run_case_sha256`). The two fixtures Calibre refused as input
(C1a 0225/0226, self-crossing polygons) stay as run: `raises` means our GDS writer or KLayout raises, as in
drc_cases.py, and the golden marks those two `refused` with Calibre's reason (excluded, like 0169/0170).

These fixtures are not in `drc_cases.py`: `drc_fixture_test.py` requires every fixture rule to be a KLayout
port. When a rule is ported, move its fixtures to `drc_cases.py` and its golden entries with them: the
entries are copied unchanged into a new fixture golden folder (golden files are never edited), the rule
goes into MOVED_RULES and is verified in drc-rules.json, and only then `check-pending` reads the pending
golden's entries of that rule as moved (`reliability.check_pending`).

Moved so far: the 12 ANT deck RULECHECKs (102 fixtures, drc_antenna.py; golden/ant-fixtures-20261128),
including the two ANT_06 equality fixtures Calibre fired on (now `fail=True` in drc_cases.py), and the 17
DRC deck rules of batch 1 (228 C1b fixtures, drc_ports.py; golden/drc-fixtures-20261128c, SPEC 0021), and
the 11 rules of batch 4 (SKEW: 6 C1a fixtures, 14.PL2PR.*: 43 C1c fixtures; golden/drc-fixtures-20261128e,
SPEC 0023). Their definitions stay in the pending files only as the record of what Calibre ran (the files are
the verbatim generators); records() leaves them out and nothing checks them there. drc_cases.py is the source.
The C1a ACUTE and NONSIMPLE fixtures stay here: they test the deck's global input flags, not rules, and
tests/asic/test_drc_geometry.py compares KLayout's input check with their Calibre verdicts (SPEC 0023).

Batch 3 (SPEC 0021) moved the 21 front-end DRC deck rules the same way: 142 C1a fixtures, golden/drc-fixtures-
20261128d. Their definitions stay in drc_cases_pending_c1a.py as the record of what Calibre ran; the 2.ACT.E4/E5
fixtures of that file stay pending for batch 2.

Batch 2 (SPEC 0021) moved 8 well, tap and poly-antenna rules the same way: 56 C1a fixtures (golden/drc-fixtures-
20261128h) and 11 C10 fixtures (golden/drc-fixtures-20261128i, copied from the pending C10 golden). The
2.ACT.T1/T2 fixtures (C1a 18, C10 8) stay pending: SIZE ... INSIDE OF ... STEP ... TRUNCATE ... BEVEL has no
KLayout equivalent fixed by Calibre yet.
"""
import json

import reliability
# No `as` aliases and no module objects in variables: baseline_guard.py's scan allows only
# <pending module>.cases / .records / .cases_with_meta (SPEC 0019).
import drc_cases_pending_c1a
import drc_cases_pending_c1b
import drc_cases_pending_c1c
import drc_cases_pending_c10

# Rules ported to KLayout since the batch: their fixtures live in drc_cases.py now, so records() leaves
# them out (the GDS names of the rest stay as Calibre ran them).
MOVED_RULES = {'ANT_01', 'ANT_02_1', 'ANT_02_2', 'ANT_02_3', 'ANT_03_1', 'ANT_03_2', 'ANT_03_3', 'ANT_04',
               'ANT_05_1', 'ANT_05_2', 'ANT_06_01', 'ANT_06_02',
               # DRC deck batch 1 (SPEC 0021): C1b metal/via/pad rules, golden/drc-fixtures-20261128c
               '8.MET1.S1', '8.MET1.S2', '9.VIA1.S2', '9.VIA1.E1', '9.VIA1.E2', '9.VIA1.E3', '9.VIA1.E4',
               '10.MET2.S1', '10.MET2.S2', '11.VIA2.S2', '11.VIA2.E1', '11.VIA2.E2', '11.VIA2.E3', '11.VIA2.E4',
               '12.MET3.S1', '12.MET3.S2', '13.PAD.P',
               # DRC deck batch 4 (SPEC 0023): C1a SKEW and C1c 14.PL2PR, golden/drc-fixtures-20261128e
               'SKEW', '14.PL2PR.W', '14.PL2PR.L', '14.PL2PR.S1', '14.PL2PR.S2', '14.PL2PR.E1', '14.PL2PR.E2',
               '14.PL2PR.bad1', '14.PL2PR.bad2', '14.PL2PR.bad3', '14.PL2PR.bad4'}
# DRC deck batch 3 (SPEC 0021): C1a front-end rules, golden/drc-fixtures-20261128d
MOVED_RULES |= {'2.ACT.W2', '2.ACT.E1', '2.ACT.bad1', '2.ACT.bad2', '2.ACT.bad3', '3.PL1.W2', '3.PL1.S1', '3.PL1.S2',
                '3.PL1.S3', '3.PL1.S4', '3.PL1.O', '5.NSD.E', '5.NSD.bad1', '6.PSD.E', '6.PSD.bad1', '7.CONT.S3',
                '7.CONT.S4', '7.CONT.S6', '7.CONT.S7', '7.CONT.S8', '7.CONT.E4'}
# DRC deck batch 2 (SPEC 0021): C1a well/tap/antenna rules, golden/drc-fixtures-20261128h, and their C10
# fixtures, golden/drc-fixtures-20261128i
MOVED_RULES |= {'1.NWL.S.1', '1.NWL.S.2', '1.NWL.bad2', '1.PWL.bad1', '1.PWL.bad2', '2.ACT.E4', '2.ACT.E5',
                '3.PL1.ANT'}
# DRC deck batch 2, tap distance (SPEC 0021, C15): golden/drc-fixtures-20261129a (C1a) and -20261129b (C10)
MOVED_RULES |= {'2.ACT.T1', '2.ACT.T2'}

# (group, GDS name Calibre ran) -> fields replaced by the Calibre verdict, and why. The ANT_06 equality
# fixtures C1b 0315/0323 (fail=True, Calibre 124) moved with their rules to drc_cases.py.
CORRECTIONS = {
    ('C1a', '0227-NONSIMPLE-self-touching-vertex.gds'): (
        {'fail': False}, 'Calibre는 꼭짓점 하나로만 닿는 두 사각형을 NONSIMPLE로 보지 않음(경고 0)'),
}


def _decks(group):
    if group == 'C1b':
        return [record['deck'] for record in drc_cases_pending_c1b.records()]
    if group == 'C10':
        return [meta['deck'] for case, meta in drc_cases_pending_c10.cases_with_meta()]
    return None


def records():
    """One dict per pending fixture: group, index (in its group), gds, deck, case, run_case_sha256, correction.

    Fixtures of MOVED_RULES are left out; index and gds stay those of the
    Calibre batch."""
    result, used = [], set()
    for group, group_cases_of in (('C1a', drc_cases_pending_c1a.cases), ('C1b', drc_cases_pending_c1b.cases),
                                  ('C1c', drc_cases_pending_c1c.cases), ('C10', drc_cases_pending_c10.cases)):
        # JSON round trip: plain lists and dicts, so the hash and the GDS see the same shapes.
        group_cases, decks = json.loads(json.dumps(group_cases_of())), _decks(group)
        for index, case in enumerate(group_cases):
            if case['rule'] in MOVED_RULES:
                continue
            gds = reliability.fixture_name(index, case)+'.gds'
            change, why = CORRECTIONS.get((group, gds), ({}, None))
            if change:
                used.add((group, gds))
            result.append({'group': group, 'index': index, 'gds': gds, 'deck': decks[index] if decks else 'DRC',
                           'case': dict(case, **change), 'run_case_sha256': reliability.case_sha256(case),
                           'correction': why})
    if used != set(CORRECTIONS):
        raise ValueError('corrections name fixtures that do not exist: '+', '.join(sorted(map(str, set(CORRECTIONS)-used))))
    return result


def cases():
    return [record['case'] for record in records()]
