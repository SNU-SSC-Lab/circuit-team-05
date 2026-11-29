"""Chip LVS: the whole SOP28 GDS against core schematic + kit cell CDL + GPIO pad CDL.

The source is built the way the Calibre chip runs C7/C11 built theirs (golden/lvs-20261128,
golden/chip-openflow17-20261128): the GPIO pad subcircuits are the Virtuoso auCdl netlists of the
kit (golden/gpio-lvs-20261128/cdl, unedited), the core is the flow's lvs/schematic.spice (which
includes the kit cell CDL), and the top instantiates one pad per used pin of the chip plan and the
core. A signal pad's PAD terminal carries the package net; its core-side terminal (PIC Y, POB4 A)
and the core pin of the same name share the net ``core_<name>``. VDD/VSS pads and the core supply
pins share VDD and VSS. NC positions of the plan hold no device and get no instance.

The layout is the chip GDS extracted flat by extract.py (top-level PAD labels are the ports, no
net joining: the pad ring joins the rails, as in the Calibre chip runs). Both sides are flattened
and reduced by lvs_reduce.py and compared by Netgen with verification/asic/netgen_setup.tcl.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_physical
from lvs_reduce import reduce_netlist

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PADS = ROOT/'verification/reliability/golden/gpio-lvs-20261128/cdl'
SETUP = ROOT/'verification/asic/netgen_setup.tcl'
# The pad's core-side terminal; PAD is the package side. Other masters are not planned.
CORE_SIDE = {'PIC': 'Y', 'POB4': 'A'}
SUPPLY = {'PVDD', 'PVSS'}
CONSOLE_ERROR = r'^Error\b|SSC_NETGEN_ERROR|errors reading the setup file'


def subckts(text):
    """name -> (ports, block) for every .SUBCKT ... .ENDS block."""
    found = {}
    for match in re.finditer(r'^\.SUBCKT\s+(\S+)([^\n]*)\n.*?^\.ENDS\b[^\n]*\n', text, re.S | re.M | re.I):
        if match[1] in found:
            raise ValueError('subcircuit defined twice in one pad netlist: '+match[1])
        found[match[1]] = (match[2].split(), match[0])
    return found


def core_net(name):
    return 'core_'+re.sub(r'\W', '_', name).strip('_')


def build_source(plan, core_spice, core_top, pads=PADS):
    """Chip source text. core_spice is included as written (its own .include stays relative)."""
    rows = sorted(plan['pads'], key=lambda row: row['number'])
    masters = sorted({row['master'] for row in rows})
    unknown = [m for m in masters if m not in CORE_SIDE and m not in SUPPLY]
    if unknown:
        raise ValueError('no chip LVS source rule for pad masters '+', '.join(unknown))
    blocks = {}
    for master in masters:
        for name, (ports, block) in subckts((Path(pads)/(master+'.cdl')).read_text(encoding='utf-8')).items():
            if name in blocks and blocks[name] != block:
                raise ValueError(f'pad netlists define {name} differently')
            blocks[name] = block
    core_text = Path(core_spice).read_text(encoding='utf-8')
    header = re.search(r'^\.SUBCKT\s+'+re.escape(core_top)+r'\s+([^\n]*)$', core_text, re.M | re.I)
    if not header:
        raise ValueError('core schematic has no .SUBCKT '+core_top)
    core_pins = header[1].split()
    signals = [row['net'] for row in rows if row['master'] in CORE_SIDE]
    if len(set(signals)) != len(signals):
        raise ValueError('a signal net has two pads')
    missing = sorted(set(signals) - set(core_pins))
    if missing or not {'VDD', 'VSS'} <= set(core_pins):
        raise ValueError(f'core pins missing for {missing or "VDD/VSS"}')
    lines = ['* Chip LVS source built by scripts/asic/chip_lvs.py from the chip plan',
             '* GPIO pads: golden/gpio-lvs-20261128/cdl (kit auCdl, unedited)', '']
    lines += [blocks[name].rstrip('\n') for name in sorted(blocks)]
    lines += ['', '.include "'+Path(core_spice).name+'"', '']
    ports = ['VDD', 'VSS'] + signals
    lines.append('.SUBCKT '+plan.get('top', 'ternary8_sop28')+' '+' '.join(ports))
    for row in rows:
        master, net = row['master'], row['net']
        pins = subckts((Path(pads)/(master+'.cdl')).read_text(encoding='utf-8'))[master][0]
        if master in SUPPLY:
            if net not in ('VDD', 'VSS') or set(pins) != {'VDD', 'VSS'}:
                raise ValueError(f'pad {row["number"]}: {master} on {net}')
            connect = {'VDD': 'VDD', 'VSS': 'VSS'}
        else:
            if set(pins) != {'PAD', 'VDD', 'VSS', CORE_SIDE[master]}:
                raise ValueError(f'pad {row["number"]}: unexpected {master} pins {pins}')
            connect = {'PAD': net, 'VDD': 'VDD', 'VSS': 'VSS', CORE_SIDE[master]: core_net(net)}
        lines.append(f"XPAD{row['number']:02d} {' '.join(connect[p] for p in pins)} {master}")
    nets = [p if p in ('VDD', 'VSS') else core_net(p) for p in core_pins]
    if len(set(n.casefold() for n in nets)) != len(nets):
        raise ValueError('core pins map to the same source net')
    lines.append('XCORE '+' '.join(nets)+' '+core_top)
    lines += ['.ENDS', '']
    return '\n'.join(lines)


def compare(gds, top, source, out, timeout=900):
    """Extract gds/top flat into out, reduce both sides (flattened), run Netgen. Returns the check dict."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if any((out/name).exists() for name in ('layout.spice', 'lvs.log', 'netgen-complete.txt')):
        raise ValueError('chip LVS folder already holds results; choose a new one')
    env = dict(os.environ, SSC_GDS=str(Path(gds).resolve()), SSC_TOP=top, SSC_SPICE=str(out/'layout.spice'),
               QT_QPA_PLATFORM='offscreen')
    env.pop('SSC_TOPS', None)
    env.pop('SSC_JOIN_NETS', None)
    with (out/'extract.log').open('w') as log:
        code = subprocess.run(['klayout', '-b', '-r', str(HERE/'extract.py')], env=env, stdout=log,
                              stderr=subprocess.STDOUT, timeout=timeout).returncode
    if code:
        return {'status': 'fail', 'detail': f'extraction exit {code}; see lvs-chip/extract.log'}
    layout = reduce_netlist(out/'layout.spice', out/'layout.reduced.spice', top)[top]
    schematic = reduce_netlist(source, out/'source.reduced.spice', top)[top]
    (out/'run.tcl').write_text(run_physical.NETGEN_SCRIPT)
    env = dict(os.environ, SSC_TOP=top, SSC_EXTRACTED=str(out/'layout.reduced.spice'),
               SSC_SCHEMATIC=str(out/'source.reduced.spice'), SSC_SETUP=str(SETUP))
    with (out/'netgen.log').open('w') as log:
        code = subprocess.run([run_physical.executable('netgen'), '-batch', 'source', str(out/'run.tcl')],
                              cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout).returncode
    console = (out/'netgen.log').read_text(errors='replace')
    report = (out/'lvs.log').read_text(errors='replace') if (out/'lvs.log').is_file() else ''
    cells = json.loads((out/'lvs.json').read_text()) if (out/'lvs.json').is_file() else []
    match = (code == 0 and (out/'netgen-complete.txt').is_file() and run_physical.lvs_verdict(report, cells, top)
             and not re.search(CONSOLE_ERROR, console, re.M))
    extracted = json.loads((out/'layout.json').read_text())
    return {'status': 'pass' if match else 'fail', 'report': 'lvs-chip/lvs.log',
            'devices': extracted['device_classes'], 'ports': len(extracted['pins']),
            'layout_reduced': layout, 'source_reduced': schematic,
            'soft_connections': extracted['soft_connections'],
            'detail': 'Netgen ' + ('일치' if match else '불일치 또는 오류')}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--gds', type=Path, required=True)
    parser.add_argument('--top', default='ternary8_sop28')
    parser.add_argument('--source', type=Path, help='a ready chip source netlist (e.g. the Calibre run\'s CDL)')
    parser.add_argument('--plan', type=Path, help='chip-plan.json, to build the source with --core')
    parser.add_argument('--core', type=Path, help='core schematic.spice (with its cells.spice beside it)')
    parser.add_argument('--core-top', default='v_ternary8_top')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if args.source:
        source = args.source
    else:
        if not args.plan or not args.core:
            parser.error('--source, or --plan with --core')
        out.mkdir(parents=True, exist_ok=False)
        for name in (args.core.name, 'cells.spice'):
            shutil.copyfile(args.core.parent/name, out/name)
        plan = dict(json.loads(args.plan.read_text()), top=args.top)
        source = out/'source.spice'
        source.write_text(build_source(plan, out/args.core.name, args.core_top), encoding='utf-8')
    result = compare(args.gds, args.top, source, out)
    (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['status'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
