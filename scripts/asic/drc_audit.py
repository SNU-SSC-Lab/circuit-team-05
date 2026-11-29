"""Validate the whole source inventory and audit one GDS using geometry ports.

Unported rules are judged per GDS by the deck emptiness analysis (drc_vacuity.py, SPEC 0025): a rule whose
input layers are absent from this GDS cannot fire here (`impossible`); the others stay unverified
(`possible`). A rule empty only because the ESD DRC marker (52) is missing while ESD devices (ESDI 26, ESDD 59)
are drawn is `marker_absent`: Calibre does not check it either, and it stays open (esd-marker-absent).
status: fail = geometry violation or error; pass = no violation, every ported rule verified and every unported
rule impossible on this GDS; incomplete = otherwise."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

from drc_catalog import validate, markdown, sha, CATALOG
from drc_ports import PORTS
import drc_vacuity
from reliability import state_counts

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdk', type=Path, required=True)
    parser.add_argument('--gds', type=Path, required=True)
    parser.add_argument('--top', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = {'status': 'fail', 'qualified_process_drc': False, 'top': args.top}
    try:
        catalog = validate(args.pdk)
        analysis = drc_vacuity.validate(args.pdk)  # the committed analysis is the kit deck's
        inputs = [Path(__file__).with_name(name) for name in
                  ['drc.py', 'drc_geometry.py', 'drc_antenna.py', 'drc_ports.py', 'drc_catalog.py', 'drc_vacuity.py']]
        inputs += [CATALOG, drc_vacuity.ANALYSIS]
        result['implementation_hashes'] = {p.name: sha(p.read_bytes()) for p in inputs}
        result['source_hashes'] = {name: value['sha256'] for name,value in catalog['sources'].items()}
        (out/'rules.md').write_text(markdown(catalog), encoding='utf-8')
        before = sha(args.gds.read_bytes())
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', SSC_DRC_PROFILE='expanded',
                   SSC_GDS=str(args.gds.resolve()), SSC_TOP=args.top, SSC_DRC_OUT=str(out/'geometry.json'))
        result['klayout'] = subprocess.check_output(['klayout', '-v'], env=env, text=True, timeout=20).strip()
        with (out/'geometry.log').open('w') as log:
            run = subprocess.run(['klayout', '-b', '-r', str(Path(__file__).with_name('drc.py'))],
                                 env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180)
        geometry = json.loads((out/'geometry.json').read_text())
        if set(geometry['rules']) != set(PORTS) or geometry['top'] != args.top:
            raise ValueError('missing geometry check or wrong GDS top')
        census = drc_vacuity.census([{'gds': args.gds, 'top': args.top}], timeout=600)[0]
        (out/'layers.json').write_text(json.dumps(census, indent=1)+'\n')
        vacuity = drc_vacuity.verdicts(analysis, drc_vacuity.unported(catalog), drc_vacuity.present(census))
        if sha(args.gds.read_bytes()) != before:
            raise ValueError('GDS changed during the audit')
        if any(sha(p.read_bytes()) != result['implementation_hashes'][p.name] for p in inputs):
            raise ValueError('DRC implementation changed during the audit')
        states = state_counts(catalog, set(PORTS))
        covered = not vacuity['possible'] and not vacuity['marker_absent'] and states['ported'] == 0
        result.update(status='fail' if geometry['errors'] or run.returncode else 'pass' if covered else 'incomplete',
                      gds_sha256=before, errors=geometry['errors'], tool_exit_code=run.returncode,
                      active_source_rules=len(catalog['rules']), geometry_ports=len(PORTS),
                      unported=len(catalog['rules'])-len(PORTS),
                      # drc-rules.json states of the ported rules; this GDS itself is not compared with Calibre.
                      rule_states=states,
                      # SPEC 0025: unported rules that cannot fire here (absent layers) and those that can.
                      layers_present=sorted(drc_vacuity.present(census)),
                      unported_impossible=vacuity['impossible'], unported_marker_absent=vacuity['marker_absent'],
                      unported_possible=vacuity['possible'])
    except Exception as error:
        result['error'] = str(error)
    result['wall_seconds'] = round(time.monotonic()-started, 3)
    (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    text = '# NSPL 확장 기하 검사: '+args.top+'\n\n'
    if result['status'] == 'pass':
        text += ('**deck 규칙 전체 판정: 구현 규칙 오류 0, 미이식 규칙은 이 GDS에 입력 층이 없음 · '
                 '이 GDS의 Calibre 대조는 기준점에서만**\n\n')
    else:
        text += '**공정 전체 DRC 미완료 · 이 GDS의 Calibre 대조는 기준점에서만**\n\n'
    text += f'상태: {result["status"]} · 시간: {result["wall_seconds"]}초\n\n'
    text += f'활성 원본: {result.get("active_source_rules", "-")}개 · 구현 기하 검사: {len(PORTS)}개 · '
    text += f'오류 마커: {result.get("errors", "-")}개\n\n'
    if result.get('rule_states'):
        states = result['rule_states']
        text += (f'구현 규칙 상태(drc-rules.json): Calibre golden과 일치(verified) {states["verified"]}개 · '
                 f'구현만(ported) {states["ported"]}개\n\n')
    if 'unported_possible' in result:
        impossible, possible = result['unported_impossible'], result['unported_possible']
        marker = result['unported_marker_absent']
        text += (f'미이식 규칙 {result["unported"]}개: 이 GDS에서 위반 불가 {len(impossible)}개(소자 층 없음) · '
                 f'표시층 없음 {len(marker)}개(ESD 소자는 있으나 Calibre도 검사하지 않음, 열린 항목 '
                 f'`esd-marker-absent`) · 위반 가능 {len(possible)}개(미검증, `drc-unported-rules`)\n\n')
        if possible:
            text += '위반 가능(미검증): '+', '.join(possible)+'\n\n'
        if impossible or marker:
            text += '위반 불가·표시층 없음 근거(없는 층: 규칙):\n\n'
            text += ''.join(f'- {line}\n' for line in drc_vacuity.describe(
                {'impossible': impossible, 'marker_absent': marker}))+'\n'
    if result.get('error'):
        text += '실행 오류: '+result['error']+'\n'
    elif result['errors']:
        text += '| 규칙 | 마커 수 |\n| --- | --- |\n'
        text += '\n'.join(f'| {name} | {value["errors"]} |' for name,value in geometry['rules'].items() if value['errors'])+'\n'
    text += '\n정확한 범위·좌표는 geometry.json, 층별 도형 수는 layers.json, 미구현·원본 대조는 rules.md를 확인한다.\n'
    (out/'summary.md').write_text(text, encoding='utf-8')
    print(json.dumps(result), flush=True)
    return int(result['status'] == 'fail')

if __name__ == '__main__':
    raise SystemExit(main())
