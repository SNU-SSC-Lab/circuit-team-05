# Conformal LEC: RTL ↔ Genus·Yosys netlist (2026-11-28)

`../synth-20261128/`의 합성 대조(오픈소스 형식 검증)에 상용 판정을 더한 기록이다. 같은 RTL(5팀 main `ac5d641`)과 세 netlist를 Cadence Conformal LEC `24.10-s500`(`-XL`)로 대조했다. 판정은 모두 Conformal 보고서에서 옮겼고 보고서는 `reports/`에 있다. Genus netlist는 저장소에 넣지 않는다(해시만). 기준점 1건이다. PR마다 도는 판정은 흐름 검사 `asic-synth-equiv`(오픈소스)다.

## 결과

| 대조 | revised netlist | dofile | 결과 | PO | DFF | Non-eq | Abort | 미매핑 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RTL ↔ Genus | Genus 23.14-s090_1, 325셀, `6fef0f3e…` | `lec_env` | **PASS**, EQ 70 | 6/6 | 64/64 | 0 | 0 | golden 3 |
| RTL ↔ Yosys 0.33 (CI와 같은 판) | 437셀, `dc328929…` | `lec_fsm` | **PASS**, EQ 72 | 6/6 | 66/66 | 0 | 0 | golden 3 |
| RTL ↔ Yosys 0.68+40 (로컬) | 452셀, `29e667e2…` | `lec_fsm_nets` | **PASS**, EQ 72 | 6/6 | 66/66 | 0 | 0 | golden 3 |

- 미매핑 3개는 세 대조 모두 golden의 `/u_tx/result_shift_reg[15:13]`이고 Conformal 분류는 unreachable이다. RTL에서 항상 0인 비트라 두 합성 도구가 지웠다(오픈소스 대조와 같은 결론).
- Yosys 대조의 DFF가 66개인 것은 FSM 부호 입력으로 golden 상태 레지스터가 2비트에서 one-hot 4비트로 바뀌었기 때문이다.

## dofile과 경과 (바꾼 것 모두)

1. 요청서의 `lec.do` 원본은 레거시 dofile이 `$env(L1_IN)`을 풀지 못해 5행에서 중단됐다(세 대조 모두 판정 없음).
2. `lec_env`: `$env(L1_X)`만 `$L1_X`로 바꾼 사본(`reports/lec_env.diff`). Genus는 이것으로 통과했다. Yosys 두 netlist는 실패했다(flop 인스턴스 이름이 일련번호라 이름 매핑이 안 되고, 상태 부호도 다르다. `reports/yosys033_plain_verification.rpt`).
3. `lec_fsm`: `read fsm encoding … -golden`으로 one-hot 부호표(`reports/fsm_onehot.enc`, `00→0001`, `10→0010`, `01→0100`, `11→1000`)를 줬다(`reports/lec_fsm.diff`). Yosys 0.33은 통과했다. **Yosys 0.68은 통과하지 않았다**: FAIL:NONEQ, EQ 46 · Non-eq 26(`u_acc/Q_reg` 12, `u_tx/result_shift_reg` 12, `u_controller/state_reg` 2; `reports/yosys068_fsm_*.rpt`). 기능 기반 매핑이 레지스터 짝을 잘못 지은 것이다(예: golden `state_reg[3]` ↔ revised에서 Q가 `acc[0]`인 flop). 요청서의 둘째 실행만으로는 0.68이 통과가 아니었다.
4. `lec_fsm_nets`: 3에 `set mapping method -nets`(key point를 net 이름으로 매핑)를 더했다(`reports/lec_fsm_nets.diff`). Yosys 0.68도 72/72로 통과했고 0.33도 같았다.

## 이 결과로 말할 수 있는 것과 없는 것

- 같은 RTL에서 Genus와 CI판 Yosys(0.33)가 만든 netlist는 상용 LEC에서도 RTL과 같다. 로컬 0.68 netlist도 net 이름 매핑을 쓰면 같다. 오픈소스 판정(`../synth-20261128/`)과 결론이 일치한다.
- Yosys 대조는 사람이 준 FSM 부호표를 전제로 한다. Conformal은 표 자체를 증명하지 않는다. 표가 틀리면 상태 레지스터와 그 뒤 레지스터가 Non-equivalent로 나오므로, 통과는 표가 맞다는 간접 근거다.
- RTL이 바뀐 뒤의 netlist에 대한 상용 판정은 아니다. 제출 직전 기준점에서 다시 받는다(`../../CHECKPOINT.md`).

## 보고서 (`reports/`)

`genus_*`, `yosys033_fsm_*`, `yosys068_fsm_nets_*`의 `verification.rpt`·`statistics.rpt`·`unmapped.rpt`, 실패 기록 `yosys068_fsm_verification.rpt`·`yosys068_fsm_nonequivalent.rpt`·`yosys033_plain_verification.rpt`, 부호표 `fsm_onehot.enc`, dofile 변경 `lec_*.diff`.

공통 경고: RTL1.2, RTL1.5b, RTL14.1, RTL9.17(출력 없는 키트 셀 4개, blackbox). 서버 이름·주소·계정·경로와 원본 로그 전체는 공개 저장소에 넣지 않는다(SPEC 0019). 서버 작업 폴더는 Genus netlist를 포함해 실행 뒤 지웠다.
