"""Own-chip build driver. Core experiment first; strict readiness stays separate."""
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import tomllib
from .report import render

import pdk
import run_physical
from .nspl import prepare, sha
from .reference import convert
from .lvs_reduce import reduce_netlist
from .pinplan import make_plan, tcl as pin_tcl
from .drc_antenna import report_problems as antenna_problems
from .synth_equiv import check as synth_equiv
from . import chip_lvs

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# asic-antenna / asic-chip-antenna: the kit ANT deck's 12 RULECHECKs (drc_antenna.py) on the core / chip GDS.
# asic-synth-equiv: this run's Yosys netlist against the RTL (synth_equiv.py; SPEC 0019 table row synth).
# asic-chip-lvs: the whole chip GDS against core schematic + kit cell CDL + GPIO pad auCdl (chip_lvs.py).
CORE_CHECKS = {'asic-input', 'asic-synth', 'asic-synth-equiv', 'asic-pnr', 'asic-cts', 'asic-route',
               'asic-gds', 'asic-drc-subset', 'asic-antenna', 'asic-extract', 'asic-lvs', 'asic-gate',
               'asic-pex', 'asic-drc', 'asic-estimated-sta'}
CHIP_CHECKS = {'asic-chip-gds', 'asic-chip-connectivity', 'asic-chip-antenna', 'asic-chip-lvs',
               'asic-chip-timing', 'asic-pinmap'}
# --experimental: the fixed set of process-qualification gaps a manual trial may leave unsupported.
UNQUALIFIED_DEFAULT = frozenset({'asic-pex', 'asic-drc', 'asic-chip-timing', 'asic-pinmap'})
# --gate (SPEC 0019): the merge gate reads the same kind of set from the unverified list instead.
UNVERIFIED = ROOT/'verification/reliability/unverified.json'


def outcome(checks, error=None, target='core'):
    required = CORE_CHECKS | (CHIP_CHECKS if target == 'chip' else set())
    if error or any(c.get('status') == 'fail' for c in checks.values()):
        return 'fail'
    if not required.issubset(checks) or any(c.get('status') != 'pass' for c in checks.values()):
        return 'incomplete'
    return 'pass'


def load_allowed(path=UNVERIFIED):
    """Checks the unverified list lets stay `unsupported`: the union of every item's allows_checks."""
    known = CORE_CHECKS | CHIP_CHECKS
    allowed = set()
    for item in json.loads(Path(path).read_text(encoding='utf-8'))['items']:
        names = set(item.get('allows_checks', ()))
        if names - known:  # a misspelt name would silently allow nothing and hide the item's intent
            raise ValueError(f'unverified item {item.get("id")!r} names unknown checks: {sorted(names-known)}')
        allowed |= names
    return frozenset(allowed)


def exit_status(checks, error=None, target='core', allowed=frozenset()):
    """0 on a full pass; otherwise 0 only when every non-pass check is `unsupported` and in `allowed`."""
    status = outcome(checks, error, target)
    if status == 'pass':
        return 0
    required = CORE_CHECKS | (CHIP_CHECKS if target == 'chip' else set())
    if not allowed or status != 'incomplete' or not required.issubset(checks):
        return 1
    return int(any(c.get('status') != 'pass' and
                   not (name in allowed and c.get('status') == 'unsupported')
                   for name, c in checks.items()))


RCX = ROOT/'verification/asic/rcx'


def stage_log(log, stage):
    """The part of the OpenROAD log between `SSC_STAGE stage` and the next SSC_STAGE line ('' if absent)."""
    m = re.search(r'^SSC_STAGE '+re.escape(stage)+r' \d+\n(.*?)(?=^SSC_STAGE |\Z)', log, re.M | re.S)
    return m[1] if m else ''


def worst_slacks(log):
    return [float(s) for s in re.findall(r'worst slack(?: max| min)?\s+(-?[\d.]+)', log)]


def spef_rc(path):
    """Totals of a SPEF: D_NET count, nets whose total C is 0 (and of those, nets that still have resistors, i.e.
    a wire without C), total C, resistor count and sum (SPEF units)."""
    nets = zero = zero_wired = res = 0
    total = rsum = 0.0
    section, cap, wired = None, None, False

    def close():
        nonlocal zero, zero_wired
        if cap is not None and cap == 0:
            zero += 1
            zero_wired += wired
    for line in Path(path).read_text(errors='replace').splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] == '*D_NET':
            close()
            nets += 1
            cap, wired, section = float(t[2]), False, None
            total += cap
        elif t[0] in ('*CONN', '*CAP', '*RES', '*END'):
            section = t[0]
        elif section == '*RES' and len(t) >= 4:
            res += 1
            wired = True
            rsum += float(t[3])
    close()
    return {'d_nets': nets, 'zero_c_nets': zero, 'zero_c_wired_nets': zero_wired, 'total_c': round(total, 6),
            'resistors': res, 'resistance_sum': round(rsum, 3)}


def estimated_sta(log, spef=None):
    """asic-estimated-sta from the OpenROAD log: setup and hold worst slack must both be >= 0.
    With `spef` (estimated.spef), the estimate must also carry wire RC: total C and resistance above 0 and no net
    with resistors but zero C (SPEC 0026)."""
    slacks = worst_slacks(log)
    check = {'status': 'pass' if len(slacks) == 2 and min(slacks) >= 0 else 'fail',
             'slacks_ns': slacks, 'clock': 'propagated', 'corner': 'TT 5V 25C',
             'derates': 'none; typical trial only',
             'rc': 'global-route estimate with layer RC from the kit MIPT (verification/asic/rcx/layer_rc.tcl)'}
    if spef is not None:
        check['spef'] = spef_rc(spef)
        rc = check['spef']
        if not (rc['total_c'] > 0 and rc['resistance_sum'] > 0) or rc['zero_c_wired_nets']:
            check.update(status='fail',
                         detail=f"estimated.spef has no wire RC or {rc['zero_c_wired_nets']} wired nets without C")
    return check


def annotation(log):
    """(unannotated, partially unannotated) driver counts from report_parasitic_annotation; None if not reported."""
    full = re.findall(r'^Found (\d+) unannotated drivers', log, re.M)
    part = re.findall(r'^Found (\d+) partially unannotated drivers', log, re.M)
    return (int(full[-1]), int(part[-1])) if full and part else None


def lef_widths(lef):
    """Default WIDTH (um) of each routing layer in a LEF."""
    out, layer, routing = {}, None, False
    for line in Path(lef).read_text(errors='replace').splitlines():
        t = line.replace(';', ' ').split()
        if t[:1] == ['LAYER'] and len(t) == 2:
            layer, routing = t[1], False
        elif t[:2] == ['TYPE', 'ROUTING']:
            routing = True
        elif t[:1] == ['WIDTH'] and layer and routing and layer not in out:
            out[layer] = float(t[1])
        elif t[:1] == ['END'] and len(t) == 2 and t[1] == layer:
            layer = None
    return out


# Widest special-net (power) wire in the core DEF compared with Calibre (MET1 followpins, MET2/MET3 ring: 2 um).
PEX_SPECIAL_MAX_UM = 2.0


def pex_scope(def_path, widths):
    """Structures the OpenRCX rules were not shown to handle (SPEC 0026, unverified `pex`). Fail closed on any
    non-default rule or taper rule, on a signal-net RECT wider than its layer's default width, and on a
    special-net (power) wire wider than PEX_SPECIAL_MAX_UM: signal wires over a wide plane are where OpenRCX
    was far off Calibre (patterns over a 21 um plane, up to +381 % C)."""
    text = Path(def_path).read_text(errors='replace')
    problems = []
    m = re.search(r'^\s*NONDEFAULTRULES\s+(\d+)', text, re.M)
    if m and int(m[1]):
        problems.append(f'final.def has {m[1]} non-default rules')
    nets = re.search(r'^\s*NETS\s+\d+\s*;(.*?)^\s*END NETS', text, re.M | re.S)
    body = nets[1] if nets else ''
    if re.search(r'\+\s*NONDEFAULTRULE\b|\bTAPERRULE\b', body):
        problems.append('a signal net uses a non-default or taper rule')
    dbu = re.search(r'^\s*UNITS DISTANCE MICRONS (\d+)', text, re.M)
    dbu = int(dbu[1]) if dbu else 1000
    wide = 0
    for layer, x0, y0, x1, y1 in re.findall(
            r'(\w+)\s+\(\s*-?\d+\s+-?\d+[^)]*\)\s+RECT\s+\(\s*(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*\)', body):
        side = min(abs(int(x1) - int(x0)), abs(int(y1) - int(y0))) / dbu
        if side > widths.get(layer, 0) + 1e-9:
            wide += 1
    if wide:
        problems.append(f'{wide} signal-net RECT shapes wider than the layer default width')
    special = re.search(r'^\s*SPECIALNETS\s+\d+\s*;(.*?)^\s*END SPECIALNETS', text, re.M | re.S)
    wide_power = [int(w) / dbu for w in re.findall(r'(?:ROUTED|NEW)\s+\w+\s+(\d+)', special[1] if special else '')
                  if int(w) / dbu > PEX_SPECIAL_MAX_UM + 1e-9]
    if wide_power:
        problems.append(f'{len(wide_power)} special-net wires wider than {PEX_SPECIAL_MAX_UM} um '
                        f'(widest {max(wide_power)} um): plane-like metal is outside the compared range')
    return problems


def pex_sta(log, spef, rules, def_path=None, widths=None, mipt=None):
    """asic-pex: OpenRCX extraction with the MIPT rules (SPEC 0026). Pass when
    - the kit MIPT at `mipt` is the one the rules were made from (verification/asic/rcx/manifest.json),
    - final.def has no structure outside the rules' compared range (`pex_scope`),
    - extracted.spef has nets, C and resistance (sum > 0) and no wired net without C,
    - report_parasitic_annotation after read_spef finds 0 unannotated and 0 partially unannotated drivers,
    - setup and hold worst slack on that SPEF are >= 0.
    Accuracy against Calibre is recorded in verification/reliability/golden/pex-openrcx-20261129 and is not a gate
    condition (SPEC 0019)."""
    slacks = worst_slacks(log)
    rc = spef_rc(spef) if Path(spef).is_file() else None
    problems = []
    if mipt is not None:
        expect = json.loads((RCX/'manifest.json').read_text(encoding='utf-8'))['mipt_sha256']['typical']
        if not Path(mipt).is_file():
            problems.append(f'kit MIPT missing: {mipt}')
        elif sha(mipt) != expect:
            problems.append('kit MIPT differs from the one the rules were made from (manifest.json)')
    if def_path is not None:
        problems += pex_scope(def_path, widths or {})
    if rc is None:
        problems.append('extracted.spef missing')
    elif (not rc['d_nets'] or rc['zero_c_wired_nets'] or not rc['resistors'] or rc['total_c'] <= 0
          or rc['resistance_sum'] <= 0):
        problems.append(f"extracted.spef: {rc['zero_c_wired_nets']} of {rc['d_nets']} wired nets without C, "
                        f"{rc['resistors']} resistors, resistance sum {rc['resistance_sum']}")
    found = annotation(log)
    if found is None:
        problems.append('parasitic annotation not reported')
    elif any(found):
        problems.append(f'{found[0]} unannotated and {found[1]} partially unannotated drivers after read_spef')
    if len(slacks) != 2:
        problems.append('worst setup/hold slack not reported')
    elif min(slacks) < 0:
        problems.append('negative slack')
    check = {'status': 'fail' if problems else 'pass', 'slacks_ns': slacks, 'spef': rc, 'corner': 'typical',
             'unannotated_drivers': found, 'rules': 'verification/asic/rcx/rcx_typical.rules',
             'rules_sha256': sha(rules) if Path(rules).is_file() else None}
    if problems:
        check['detail'] = '; '.join(problems)
    return check


def synth_equivalence(netlist, lib, out):
    """asic-synth-equiv: this run's Yosys netlist against the RTL (scripts/asic/synth_equiv.py): ports and
    clock structure, every register pair's next-state function (equiv_induct) and the start condition after
    one reset cycle. The FSM recodings come from this run's synthesis log."""
    start = time.perf_counter()
    try:
        r = synth_equiv(netlist, lib, out/'synth-equiv', synth_log=out/'synth/synth.log')
    except Exception as error:  # a broken check must fail the gate, never pass it
        return {'status': 'fail', 'detail': f'{type(error).__name__}: {error}'[:500],
                'wall_seconds': round(time.perf_counter()-start, 3)}
    equiv = r.get('equiv', {})
    detail = (f"짝 {equiv.get('proven')}/{equiv.get('cells')} 증명, 포트 {r.get('ports', {}).get('status')}, "
              f"클록 구조 {r.get('clocks', {}).get('status')}, 리셋 뒤 출발 조건 {r.get('base_case', {}).get('status')}")
    if r['problems']:
        detail += '; ' + '; '.join(r['problems'][:5])
    return {'status': r['status'], 'detail': detail[:600], 'pairs': equiv.get('cells'), 'proven': equiv.get('proven'),
            'summary': 'synth-equiv/summary.json', 'wall_seconds': round(time.perf_counter()-start, 3)}


def drc_decision(audits):
    """asic-drc from drc_audit.py results ({name: result.json}) of the core and, for a chip run, the chip GDS.

    fail: a geometry violation or audit error on any GDS. pass: every GDS passed (implemented rules 0, all
    ported rules verified, every unported rule impossible there for lack of its input layers, SPEC 0025).
    unsupported: otherwise; the detail names the unported rules that can fire (unverified drc-unported-rules),
    the rules only a missing ESD marker empties (esd-marker-absent) and ported rules not yet verified."""
    failed = [f'{name}: {a.get("error") or str(a.get("errors")) + " violation markers"}'
              for name, a in audits.items() if a.get('status') not in ('pass', 'incomplete')]
    if not audits or failed:
        return {'status': 'fail', 'detail': '; '.join(failed) or 'no DRC audit ran'}
    possible = sorted({rule for a in audits.values() for rule in a.get('unported_possible', [])})
    parts = [f'{name}: 미이식 {a["unported"]} = 위반 불가 {len(a["unported_impossible"])} + '
             f'표시층 없음 {len(a.get("unported_marker_absent", {}))} + 위반 가능 {len(a["unported_possible"])}'
             for name, a in audits.items()]
    marker = sorted({rule for a in audits.values() for rule in a.get('unported_marker_absent', {})})
    ported = {name: a['rule_states']['ported'] for name, a in audits.items() if a['rule_states']['ported']}
    result = {'status': 'pass' if all(a['status'] == 'pass' for a in audits.values()) else 'unsupported',
              'unported_possible': possible, 'unported_marker_absent': marker,
              'audits': {name: f'drc-audit-{name}/summary.md' for name in audits}}
    detail = '; '.join(parts)
    if possible:
        detail += '; 위반 가능(미검증): '+', '.join(possible)
    if marker:
        detail += '; ESD 표시층 없음(열린 항목 esd-marker-absent): '+', '.join(marker)
    if ported:
        detail += f'; 옮겼지만 Calibre 대조 전: {ported}'
    result['detail'] = detail[:1500]
    return result


def run_drc_audits(pdk, targets, out):
    """drc_audit.py on each (name, gds, top); returns {name: result.json}."""
    audits = {}
    for name, gds, top in targets:
        folder = out/f'drc-audit-{name}'
        with (out/f'asic-drc-{name}.log').open('w') as log:
            subprocess.run([sys.executable, str(HERE/'drc_audit.py'), '--pdk', str(pdk), '--gds', str(gds),
                            '--top', top, '--out', str(folder)], stdout=log, stderr=subprocess.STDOUT, timeout=1200)
        path = folder/'result.json'
        audits[name] = json.loads(path.read_text()) if path.is_file() else {'status': 'fail', 'error': 'no result.json'}
    return audits


def chip_level_lvs(out, top):
    """asic-chip-lvs: chip GDS (pads + core) against the plan's pads (GPIO auCdl) + core schematic."""
    start = time.perf_counter()
    gds = out/'ternary8_sop28.gds'
    if not gds.is_file():
        return {'status': 'not_run', 'detail': 'chip GDS was not built'}
    folder = out/'lvs-chip'
    try:
        folder.mkdir()
        for name in ('schematic.spice', 'cells.spice'):
            shutil.copyfile(out/'lvs'/name, folder/name)
        plan = dict(json.loads((out/'chip-plan.json').read_text()), top='ternary8_sop28')
        (folder/'source.spice').write_text(chip_lvs.build_source(plan, folder/'schematic.spice', top),
                                           encoding='utf-8')
        check = chip_lvs.compare(gds, 'ternary8_sop28', folder/'source.spice', folder)
    except Exception as error:  # a broken check must fail the gate, never pass it
        check = {'status': 'fail', 'detail': f'{type(error).__name__}: {error}'[:500]}
    check['wall_seconds'] = round(time.perf_counter()-start, 3)
    return check


def tool_environment(executable):
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
    base = Path(executable).resolve().parents[2]
    candidates = [base/'usr/lib/x86_64-linux-gnu', base/'opt/or-tools/lib']
    env['LD_LIBRARY_PATH'] = ':'.join([str(p) for p in candidates if p.is_dir()]
                                     + [env.get('LD_LIBRARY_PATH', '')])
    return env


def run_core(args):
    out = args.out.resolve()
    if out.exists():
        raise ValueError('result directory already exists; choose a new path')
    out.mkdir(parents=True)
    start = time.perf_counter()
    checks = {}
    result = {'target': args.target, 'top': pdk.DESIGN['top'], 'scope': 'experimental',
              'mode': args.mode, 'allowed_unsupported': sorted(args.allowed),
              'commit': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
              'dirty_checkout': bool(subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain'], text=True).strip()),
              'status': 'running', 'checks': checks, 'ready_for_submission': False}
    source_files = set(pdk.sources()) | set(HERE.glob('*.py')) | set(HERE.glob('*.tcl'))
    source_files |= set((ROOT/'verification/asic').glob('*')) | {ROOT/'scripts/pdk.py', ROOT/'scripts/run_physical.py'}
    source_files |= set(RCX.glob('*'))
    source_files |= set((ROOT/'tests/rtl').glob('*.py')) | set(chip_lvs.PADS.glob('*.cdl'))
    source_files |= {ROOT/name for name in ['scripts/run_asic.py', 'scripts/run_rtl.py',
                     'requirements-ci.txt', 'verification/designs/ternary8.json',
                     'verification/scenarios.json', 'verification/pdk/pdk.toml',
                     'verification/reliability/unverified.json', '.github/workflows/asic.yml']}
    result['source_hashes'] = {str(p.relative_to(ROOT)): sha(p) for p in sorted(source_files) if p.is_file()}

    def write():
        result['wall_seconds'] = round(time.perf_counter()-start, 3)
        (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')

    def command(stage, argv, cwd=out, env=None, timeout=600):
        before = time.perf_counter()
        log = out/(stage+'.log')
        resource_file = out/(stage+'.resources')
        invocation = list(map(str, argv))
        if Path('/usr/bin/time').is_file():
            invocation = ['/usr/bin/time', '-f', '%M %U %S %e', '-o', str(resource_file), *invocation]
        try:
            with log.open('w') as stream:
                execution = subprocess.Popen(invocation, cwd=cwd, env=env, stdout=stream,
                                             stderr=subprocess.STDOUT, start_new_session=True)
                try:
                    code = execution.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    os.killpg(execution.pid, signal.SIGKILL)
                    execution.wait()
                    code = 124
        except OSError as error:
            log.write_text(str(error)+'\n')
            code = 127
        checks[stage] = {'status': 'pass' if code == 0 else 'fail',
                         'wall_seconds': round(time.perf_counter()-before, 3),
                         'exit_code': code, 'log': log.name}
        if resource_file.is_file():
            values = resource_file.read_text().splitlines()[-1].split()
            if len(values) == 4:
                checks[stage].update(peak_rss_kib=int(values[0]), user_seconds=float(values[1]),
                                     system_seconds=float(values[2]))
        write()
        print(stage, checks[stage]['status'], checks[stage]['wall_seconds'], flush=True)
        if code:
            raise RuntimeError(stage+' failed; see '+str(log))

    try:
        result['tools'] = {}
        for name, argv in {'openroad': [args.openroad, '-version'], 'yosys': ['yosys', '-V'],
                           'klayout': ['klayout', '-v'], 'iverilog': ['iverilog', '-V']}.items():
            version = subprocess.run(argv, capture_output=True, text=True, timeout=30)
            if version.returncode:
                raise RuntimeError(name+' version check failed')
            result['tools'][name] = (version.stdout or version.stderr).splitlines()[0]
        lock = json.loads((ROOT/'verification/asic/tools.json').read_text())
        if result['tools']['openroad'].strip() != lock['openroad_version']:
            raise RuntimeError('OpenROAD differs from reviewed tools.json')
        # Yosys too: CI (apt 0.33) and a local build (0.68) once mapped different netlists, so the same
        # commit placed differently and only CI made filler-only rows (SPEC 0017). setup_tools.py installs it.
        if result['tools']['yosys'].strip() != lock['yosys_version']:
            raise RuntimeError('Yosys differs from reviewed tools.json (put the setup_tools.py bin first in PATH): '
                               + result['tools']['yosys'])
        netgen = subprocess.run([run_physical.executable('netgen'), '-batch'],
                                capture_output=True, text=True, timeout=30)
        version = re.search(r'Netgen\s+1\.5\.\d+', netgen.stdout+netgen.stderr)
        if netgen.returncode or not version:
            raise RuntimeError('Netgen VLSI comparator version check failed')
        result['tools']['netgen'] = version[0]
        result['tools']['python'] = sys.version.split()[0]
        result['tool_lock_sha256'] = sha(ROOT/'verification/asic/tools.json')
        prepare(args.pdk.resolve(), out/'technology')
        checks['asic-input'] = {'status': 'pass', 'adapter': 'technology/adapter.json'}
        top = result['top']
        lib = out/'technology/cells.lib'
        restrictions = tomllib.loads((ROOT/'verification/asic/cells.toml').read_text())
        checks['asic-synth'], netlist = pdk.synthesize(pdk.sources(), top, lib, out/'synth',
                                                     dont_use=restrictions['dont_use'])
        checks['asic-synth']['excluded_cells'] = restrictions['dont_use']
        write()
        if checks['asic-synth']['status'] != 'pass':
            raise RuntimeError('mapped synthesis failed')
        checks['asic-synth-equiv'] = synth_equivalence(netlist, lib, out)
        write()
        print('asic-synth-equiv', checks['asic-synth-equiv']['status'], flush=True)
        area = checks['asic-synth']['area_um2']
        width = math.ceil(math.sqrt(area/0.30)/3.2)*3.2
        height = math.ceil(math.sqrt(area/0.30)/36)*36
        road = out/'pnr'
        road.mkdir()
        for name in ['cells.lib', 'cells.lef', 'technology.lef']:
            shutil.copyfile(out/'technology'/name, road/name)
        for name in ['layer_rc.tcl', 'rcx_typical.rules']:
            shutil.copyfile(RCX/name, road/name)
        shutil.copyfile(netlist, road/'input.v')
        (road/'settings.tcl').write_text(f'set top {top}\nset dont_use {{{" ".join(restrictions["dont_use"])}}}\nset die {{0 0 {width+32} {height+72}}}\n'
                                        f'set core {{16 36 {width+16} {height+36}}}\n')
        if args.target == 'chip':
            plan = make_plan(ROOT/'verification/asic/pinmap.toml', width+32, height+72)
            (out/'chip-plan.json').write_text(json.dumps(plan, indent=2)+'\n')
            (road/'io.tcl').write_text(pin_tcl(plan))
        # Line 2 names the data inputs: standard SDC that OpenSTA and Tempus read alike (SPEC 0019).
        data_in = pdk.sdc_data_inputs(pdk.input_ports(netlist, top, lib, out/'synth'))
        (road/'constraints.sdc').write_text('''create_clock -name CLK -period 100 [get_ports CLK]
'''+data_in+'''
set_input_delay 50 -clock CLK $data_in
set_output_delay 20 -clock CLK [all_outputs]
set_driving_cell -lib_cell BUFX2 -pin Y $data_in
set_load 0.5 [all_outputs]
''')
        env = tool_environment(args.openroad)
        command('asic-pnr', [args.openroad, '-exit', HERE/'core_flow.tcl'], road, env)
        drc = road/'route.drc'
        if not drc.is_file() or drc.read_text().strip():
            checks['asic-route'] = {'status': 'fail', 'detail': 'missing or nonzero router DRC'}
        else:
            checks['asic-route'] = {'status': 'pass', 'router_drc': 0}
        timing = (out/'asic-pnr.log').read_text()
        checks['asic-estimated-sta'] = estimated_sta(stage_log(timing, 'asic-estimated-timing'), road/'estimated.spef')
        checks['asic-pex'] = pex_sta(stage_log(timing, 'asic-pex'), road/'extracted.spef', road/'rcx_typical.rules',
                                     road/'final.def', lef_widths(road/'technology.lef'),
                                     args.pdk.resolve()/'Calibre/PEX/MIPT/typical.mipt')
        sink_counts = re.findall(r'Total number of Sinks:\s*(\d+)', timing)
        sinks = int(sink_counts[-1]) if sink_counts else None
        checks['asic-cts'] = {'status': 'pass' if sinks == checks['asic-synth']['flops'] else 'fail',
                              'clock_sinks': sinks, 'expected_flops': checks['asic-synth']['flops']}
        env.update(SSC_DEF=str(road/'final.def'), SSC_TECH_LEF=str(road/'technology.lef'),
                   SSC_CELL_LEF=str(road/'cells.lef'), SSC_CELL_GDS=str(out/'technology/cells.gds'),
                   SSC_TOP=top, SSC_GDS_OUT=str(out/(top+'.gds')))
        command('asic-gds', ['klayout', '-b', '-r', HERE/'stream.py'], env=env)
        env.update(SSC_GDS=str(out/(top+'.gds')), SSC_DRC_OUT=str(out/'drc-subset.json'))
        # Run independent checks even when a routing subset violation exists.
        try:
            command('asic-drc-subset', ['klayout', '-b', '-r', HERE/'drc.py'], env=env)
        except RuntimeError:
            if not (out/'drc-subset.json').is_file():
                raise
        checks['asic-drc-subset']['errors'] = json.loads((out/'drc-subset.json').read_text())['errors']

        def antenna(stage, gds, cell, report):
            # Kit ANT deck, all 12 RULECHECKs; a violating net fails the check, report keeps the nets.
            try:
                command(stage, ['klayout', '-b', '-r', HERE/'drc.py'], env=dict(
                    env, SSC_DRC_PROFILE='antenna', SSC_GDS=str(gds), SSC_TOP=cell, SSC_DRC_OUT=str(out/report)))
            except RuntimeError:
                if not (out/report).is_file():
                    raise
            found = json.loads((out/report).read_text())
            checks[stage].update(errors=found.get('errors'), report=report, rulechecks=len(found.get('rules') or {}))
            # Fail closed: an input error, a wrong deck, missing RULECHECKs or a GDS without any gate net
            # cannot be a pass even when the tool exits 0.
            problems = antenna_problems(found)
            if problems:
                checks[stage].update(status='fail', detail='; '.join(problems))
            write()
        antenna('asic-antenna', out/(top+'.gds'), top, 'antenna.json')
        if args.target == 'chip':
            try:
                env.update(SSC_PAD_ROOT=str(args.pdk.resolve()), SSC_CORE_GDS=str(out/(top+'.gds')),
                           SSC_CORE_TOP=top, SSC_CHIP_PLAN=str(out/'chip-plan.json'),
                           SSC_POWER_ANCHORS=str(road/'power-anchors.txt'), SSC_CHIP_OUT=str(out/'ternary8_sop28.gds'))
                command('asic-chip-gds', ['klayout', '-b', '-r', HERE/'chip.py'], env=env)
                env.update(SSC_CHIP_GDS=str(out/'ternary8_sop28.gds'), SSC_CHIP_ASSEMBLY=str(out/'ternary8_sop28.json'),
                           SSC_CHIP_CHECK_OUT=str(out/'chip-connectivity.json'))
                command('asic-chip-connectivity', ['klayout', '-b', '-r', HERE/'chip_check.py'], env=env)
                antenna('asic-chip-antenna', out/'ternary8_sop28.gds', 'ternary8_sop28', 'chip-antenna.json')
            except Exception as error:
                result['chip_error'] = str(error)
                if not any(checks.get(name, {}).get('status') == 'fail' for name in CHIP_CHECKS):
                    checks['asic-chip-connectivity'] = {'status': 'fail', 'detail': str(error)}
                write()
            checks['asic-chip-timing'] = {'status': 'unsupported', 'detail': 'qualified GPIO and package timing/RC unavailable'}
            checks['asic-pinmap'] = {'status': 'unsupported', 'detail': f'{plan["status"]} (team lead 2026-11-29) {plan["used_pins"]} used pads, {len(plan["nc_pads"])} NC, '
                                     f'contract limit {plan["guide_used_pin_limit"]}; NC bonding answer (ETRI) pending'}
        lvs = out/'lvs'
        lvs.mkdir()
        env.update(SSC_GDS=str(out/(top+'.gds')), SSC_SPICE=str(lvs/'layout.spice'))
        # The core runs like its Calibre run: one top, no same-name net joining (a leftover shell
        # SSC_JOIN_NETS=VDD,VSS would hide a supply open).
        for name in ('SSC_JOIN_NETS', 'SSC_TOPS'):
            env.pop(name, None)
        command('asic-extract', ['klayout', '-b', '-r', HERE/'extract.py'], env=env)
        code, message = pdk.yosys([f'read_liberty -lib {lib}', f'read_verilog {road/"final.v"}',
                                  f'hierarchy -check -top {top}', f'write_json {lvs/"mapped.json"}'], lvs, 'mapped')
        if code:
            raise RuntimeError('final mapped netlist invalid: '+message)
        cdl = out/'technology/cells.cdl'
        (lvs/'schematic.spice').write_text(convert(json.loads((lvs/'mapped.json').read_text()), cdl.read_text(), top))
        shutil.copyfile(cdl, lvs/'cells.spice')
        (lvs/'run.tcl').write_text(run_physical.NETGEN_SCRIPT)
        # Same kit-deck reductions on both sides before Netgen (lvs_reduce.py); raw netlists stay.
        reduce_netlist(lvs/'layout.spice', lvs/'layout.reduced.spice')
        reduce_netlist(lvs/'schematic.spice', lvs/'schematic.reduced.spice')
        env.update(SSC_EXTRACTED=str(lvs/'layout.reduced.spice'), SSC_SCHEMATIC=str(lvs/'schematic.reduced.spice'),
                   SSC_SETUP=str(ROOT/'verification/asic/netgen_setup.tcl'))
        command('asic-netgen', [run_physical.executable('netgen'), '-batch', 'source', lvs/'run.tcl'], lvs, env)
        report = (lvs/'lvs.log').read_text()
        cells = json.loads((lvs/'lvs.json').read_text())
        # Netgen prints and skips a failing setup command ("Error ... (ignoring)") or only warns that the setup
        # file stopped ("errors reading the setup file"); treat either as a failure (same check as chip LVS).
        console = (out/'asic-netgen.log').read_text(errors='replace')
        match = ((lvs/'netgen-complete.txt').is_file() and run_physical.lvs_verdict(report, cells, top)
                 and not re.search(chip_lvs.CONSOLE_ERROR, console, re.M))
        checks['asic-lvs'] = {'status': 'pass' if match else 'fail', 'report': 'lvs/lvs.log'}
        checks['asic-lvs']['devices'] = json.loads((lvs/'layout.json').read_text())['devices']
        write()
        print('asic-lvs', checks['asic-lvs']['status'], flush=True)
        if args.target == 'chip':
            checks['asic-chip-lvs'] = chip_level_lvs(out, top)
            write()
            print('asic-chip-lvs', checks['asic-chip-lvs']['status'], flush=True)
        checks['asic-gate'] = pdk.gate_level(road/'final.v', top, lib, out/'gate', 'pr')
        checks['asic-gate']['wall_seconds'] = checks['asic-gate'].get('seconds')
        # asic-drc (SPEC 0025): drc_audit.py on the core and the chip GDS; implemented rules plus the unported
        # rules that this GDS's layers cannot trigger. Router DRC is asic-route.
        before = time.perf_counter()
        targets = [('core', out/(top+'.gds'), top)]
        if args.target == 'chip':
            targets.append(('chip', out/'ternary8_sop28.gds', 'ternary8_sop28'))
        if all(gds.is_file() for _, gds, _ in targets):
            checks['asic-drc'] = drc_decision(run_drc_audits(args.pdk.resolve(), targets, out))
        else:
            checks['asic-drc'] = {'status': 'not_run', 'detail': 'core or chip GDS missing'}
        checks['asic-drc']['wall_seconds'] = round(time.perf_counter()-before, 3)
        write()
        print('asic-drc', checks['asic-drc']['status'], flush=True)
        result['artifacts'] = {str(p.relative_to(out)): sha(p) for p in out.rglob('*')
                               if p.is_file() and p.suffix in {'.gds', '.spice', '.spef', '.sdc', '.def', '.v', '.odb'}}
    except Exception as error:
        result['error'] = f'{type(error).__name__}: {error}'
    changed = [name for name, digest in result['source_hashes'].items()
               if not (ROOT/name).is_file() or sha(ROOT/name) != digest]
    if changed:
        result['error'] = 'Inputs changed during this run: '+', '.join(changed)
    for name in sorted(CORE_CHECKS | (CHIP_CHECKS if args.target == 'chip' else set())):
        checks.setdefault(name, {'status': 'not_run', 'detail': 'earlier execution failed; see error and logs'})
    status = outcome(checks, result.get('error'), args.target)
    actual_failure = status == 'fail'
    result['execution_status'] = 'fail' if actual_failure else 'pass'
    result['status'] = status
    write()
    render(result, out)
    return exit_status(checks, result.get('error'), args.target, args.allowed)
