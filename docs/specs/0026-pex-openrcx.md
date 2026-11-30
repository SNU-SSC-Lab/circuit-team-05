# SPEC 0026 키트 공정 단면으로 만든 OpenRCX 규칙과 Calibre xRC 대조

- 상태: PR #28로 기본 MIPT 규칙·흐름 구현. 2026-11-30 오프라인 보정 후보 대조와 기준 변환기 추가. 기본 규칙은 유지하며 PEX R·C 정확도는 불일치다.
- 작성일: 2026-11-29.
- 관련 규약: RFC 0001 HW01~HW06, RFC 0002 DOC01~DOC04·PR01·AUTO01.
- 번호: 같은 날 DRC·핀맵·GPIO LVS 작업이 따로 진행되어 0024·0025를 비워 두었다.

## What

흐름의 배선 저항·용량(RC)을 키트 공정 단면에서 만든다. 지금까지 `estimated.spef`는 R·C가 모두 0이었고(미검증 `wire-rc-zero`), OpenRCX 규칙은 없었다(미검증 `pex`).

| 결과 | 내용 |
| --- | --- |
| OpenRCX 규칙 | `verification/asic/rcx/rcx_{typical,bestRC,worstRC}.rules`. 키트 `Calibre/PEX/MIPT/<corner>.mipt`의 층 두께·유전율·면저항에서 2-D 전기장 계산(`scripts/asic/rcx_rules.py`)으로 OpenRCX bench 단면을 풀고, OpenRCX `bench_read_spef`·`write_rules`로 규칙을 만든다. Calibre 값으로 계수를 맞추지 않았다 |
| 전역 배선 추정 RC | `verification/asic/rcx/layer_rc.tcl`(typical). `estimate_parasitics`가 쓰는 층별·via RC. `estimated.spef`에 0이 아닌 RC가 나온다 |
| 흐름 | `core_flow.tcl` 배선 뒤 단계에 `asic-pex`를 더한다. OpenRCX로 `extracted.spef`를 쓰고 그 SPEF로 STA를 한 번 더 한다. `asic-pex`는 `unsupported`에서 실제 판정(pass/fail)이 된다 |
| Calibre 대조 | 아래 "결과". 대응표는 두 행: `pex-sta`(끝점 slack 영향) 일치, `pex`(R·C 값) 결과 전 기준 대비 불일치. 허용 오차는 판정에 쓰지 않는다(SPEC 0019) |
| 미검증 목록 | `wire-rc-zero` 닫음. `pex`는 "R·C 값이 결과 전 기준과 맞지 않음"으로 다시 적음(`allows_checks` 없음) |

## Why

PR마다 도는 `asic-gate`의 타이밍(`asic-estimated-sta`)은 배선 RC 0인 분석이었다. 핀 용량만 보고 slack을 냈다. Calibre xRC 기준 자료(2026-11-28, `golden/pex-reference-20261128/`)를 받았으므로, 오픈소스 쪽 RC 모델을 만들고 같은 입력에서 Calibre와 맞대 볼 수 있다.

초기에는 Quantus가 키트 기술 파일에 셀 수준 자료가 없어 돌지 않았으므로, 키트 MIPT(Calibre xRC가 쓰는 공정 단면, 평문)를 직접 풀어 기본 규칙을 만들었다. 이 기본 규칙은 Calibre 결과로 계수를 맞추지 않았다. 2026-11-30에는 순수 금속 top port를 붙인 표준 bench를 Calibre로 추출해 상용 기준 SPEF → `write_rules` 경로도 실행했다(C19). 이 보정 후보는 아래의 추가 대조에서 기준 미달이라 기본 규칙을 대체하지 않았다.

## How

### 1. 공정 단면 (키트 MIPT 그대로)

`rcx_rules.py`는 MIPT의 블록을 파일 순서대로 쌓는다. 유전체는 앞 유전체 위에 놓이고, `measured_from X` + `thickness_type = relative`이면 윗면이 X 윗면 + 두께다. 도체는 직전 유전체 윗면에 놓인다. conformal 유전체(`ref_layer`, `swthk`, `topthk`)는 기준 도체를 옆으로 `swthk`, 위로 `topthk`만큼 감싼다. 기판(z ≤ 0)이 접지다.

typical에서 나온 도체 높이는 키트 Assura ICT(`Assura/QRC/typical/*.ict`)의 `height`와 같다.

| 층 | 아래면–윗면 (µm) | 면저항 (Ω/□) | 근거 줄(MIPT typical) |
| --- | --- | --- | --- |
| MET1 | 0.90–1.50 | 0.08 | ILD3 `measured_from FOX_B2` 0.75 (FOX_B2 윗면 0.15), MET1 `thickness 0.6`·`r_sheet 0.08` |
| MET2 | 2.00–2.68 | 0.08 | IMD1_3 `measured_from ILD3` 1.1, MET2 `thickness 0.68` |
| MET3 | 3.10–3.98 | 0.05 | IMD2_3 `measured_from IMD1_3` 1.1, MET3 `thickness 0.88` |
| 유전체 | ε 4.0, MET3 위 PASS1 ε 4.0(위 0.3·옆 0.15), PASS2 ε 7.0(위 0.6·옆 0.3), 공기 | | |

bestRC·worstRC는 같은 방식으로 각 MIPT에서 읽는다(두께·ε·면저항이 corner마다 다르다).

via 저항은 MIPT의 via1 2 Ω, via2 1.5 Ω(typical)이 그 corner 최소 cut(`min_width` typical 0.6, bestRC 0.66, worstRC 0.54 µm) 값이다. LEF cut은 0.8 × 0.8 µm라서 같은 비저항으로 넓이만큼 나눠(× (min_width/0.8)²) typical 1.125 Ω, 0.844 Ω을 쓴다. 처음에는 세 corner 모두 0.6으로 나눠 worstRC via 사슬 R이 +28 %였다. 이 Calibre 결과를 보고 corner별 `min_width` 환산으로 바꿨고, 바꾼 뒤 +6 %다. 두 해석 모두 MIPT 값에서 나오지만 둘 중 하나를 Calibre 결과로 골랐다. 그래서 via 사슬 6개는 독립 확인이 아니라 **보정에 쓴 자료**다. MIPT `resistance`의 정의(최소 cut 하나의 저항인지)를 Calibre xRC 문서로 확인하지는 못했다.

### 2. 2-D 전기장 계산

`rcx_rules.py`의 `solve`는 단면을 직사각형 격자로 나눈 유한체적 라플라스 풀이다. 모든 도체·유전체 경계가 격자선이고, 가장자리 0.01 µm에서 1.2배씩 넓어진다. 기판은 0 V, 나머지 벽은 전속 0. 도체 하나에 1 V를 걸어 각 도체의 전하로 Maxwell 용량 행렬을 얻는다(fF/µm).

| 확인 | 결과 |
| --- | --- |
| 격자 | 가장자리 간격 0.04 → 0.02 → 0.01 µm에서 MET1 단일선 0.1351 → 0.1348 → 0.1346 fF/µm (0.3 %) |
| Sakurai–Tamaru 식 | MET1 폭 1.0 단일선 0.1359 fF/µm, 계산 0.1346 (−1.0 %) |
| 넓은 판 | 폭 100 µm에서 단위 넓이 용량이 평행판 + 양 끝 fringe |

### 3. OpenRCX 규칙 (OpenRCX 표준 보정 흐름, 기준 추출기만 바꿈)

```
bench_wires -len 100 -all -w_list "1 1.25 2 4 8 25"      # bench.lef: MET1 폭·간격 0.8, MET2 간격 1.0 (DRC 최소)
rcx_rules.py bench-spef --mipt <corner>.mipt ...          # 단면마다 용량 행렬 → 기준 SPEF
bench_read_spef <corner>.spef ; write_rules -file rcx_<corner>.rules
```

- bench DEF는 같은 OpenROAD(26Q2-1164)로 만든다. bench 전용 LEF는 팀 `technology.lef`에서 MET1 기본 폭·간격과 MET2 간격만 키트 DRC 최소(8.MET1.W·S1 0.8, 10.MET2.S1 1.0)로 바꾼 사본이다. 표가 가장 작은 합법 값부터 시작하게 하려는 것이다.
- bench의 문맥선(`cntxM*`, 아래·위 금속을 대신하는 직교선)은 같은 범위의 꽉 찬 접지 판으로 풀었다. `write_rules`는 어차피 문맥선과의 결합을 접지로 더한다.
- 폭 배수가 1보다 작으면(`-w_list 0.8`) 이 판의 bench 생성기가 대각 패턴 대상선을 길이 0.8 µm 토막으로 쓴다. 그래서 배수는 1 이상만 쓴다.
- 처음 시도(폭 배수 "1 1.25 2 4", 팀 LEF 간격)에서는 MET1 간격 0.8과 폭 21 µm 판이 표 밖이었다. 위 목록은 그 결과를 보고 표 범위를 넓힌 것이다(계수를 바꾼 것이 아니라 표가 덮는 폭·간격을 늘림).

### 4. OpenRCX 실행 방법

`extract_parasitics -ext_model_file rcx_<corner>.rules -lef_res`. `-lef_res`가 없으면 OpenRCX는 규칙의 저항 표를 층 기본 폭으로만 읽어, 폭이 다른 선의 R이 틀린다(MET1 폭 0.8 선이 1.0 선과 같은 R). `-lef_res`면 R = 면저항 × 길이 / 폭이고, 면저항은 흐름이 MIPT 값으로 `dbTechLayer setResistance`한다. 팀 `technology.lef`는 바꾸지 않는다.

### 5. 흐름 변경

배선(`asic-route`) 뒤의 타이밍 단계만 바뀐다. 이름은 `core_flow.tcl`의 단계(`stage`)와 `flow.py`의 검사 이름이다.

### 변경 전

```mermaid
flowchart LR
  R[asic-route<br/>final.def·final.v] --> E[asic-estimated-timing<br/>estimate_parasitics -global_routing<br/>층 RC 없음 → estimated.spef R·C 0]
  E --> S1[asic-estimated-sta<br/>setup·hold slack ≥ 0]
  P[asic-pex<br/>unsupported, 미검증 허용]
```

### 변경 후

```mermaid
flowchart LR
  R[asic-route<br/>final.def·final.v] --> E[asic-estimated-timing<br/>+ source layer_rc.tcl MIPT typical<br/>estimate_parasitics → estimated.spef]
  E --> S1[asic-estimated-sta<br/>slack ≥ 0, + estimated.spef C·R > 0]
  E --> X[+ asic-pex 단계<br/>setResistance 면저항·via<br/>extract_parasitics rcx_typical.rules -lef_res<br/>write_spef / read_spef extracted.spef]
  X --> S2[+ asic-pex 판정<br/>배선 있는 넷 C > 0, slack ≥ 0]
```

핵심 코드 차이(`scripts/asic/core_flow.tcl`):

```diff
@@ -79,8 +79,21 @@ write_verilog -remove_cells {FILLX4 FILLX3 FILLX2 FILLX1} final.v
 write_db final.odb
 stage asic-estimated-timing
 set_propagated_clock [all_clocks]
+# Layer and via RC from the kit MIPT (typical), SPEC 0026. Read after routing, so placement and CTS do not change.
+source layer_rc.tcl
 estimate_parasitics -global_routing -spef_file estimated.spef
 report_checks -path_delay min_max -format full_clock_expanded
 report_worst_slack -max -digits 3
 report_worst_slack -min -digits 3
+stage asic-pex
+# OpenRCX with rules built from the kit MIPT (verification/asic/rcx, SPEC 0026). -lef_res: wire R = sheet R x L / W
+# from the layer resistance set here (the rules' own R table ignores the wire width).
+set tech [ord::get_db_tech]
+foreach {layer ohm} $layer_ohm { [$tech findLayer $layer] setResistance $ohm }
+define_process_corner -ext_model_index 0 typical
+extract_parasitics -ext_model_file rcx_typical.rules -lef_res
+write_spef extracted.spef
+read_spef extracted.spef
+report_worst_slack -max -digits 3
+report_worst_slack -min -digits 3
 stage complete
```

- RC 설정은 배선이 끝난 뒤에 읽는다. 배치·CTS·배선과 GDS는 바뀌지 않는다. 배치 단계의 `set_wire_rc`(보정 전 값)는 이 PR에서 배치·CTS를 바꾸지 않으려고 그대로 두었다(아래 "한계").
- `asic-estimated-sta`: setup·hold 최악 slack ≥ 0에 더해 `estimated.spef`의 총 C와 저항 합이 0보다 크고, 저항이 있는(배선 있는) 넷이 모두 C > 0이어야 pass다(`wire-rc-zero`가 다시 생기면 실패).
- `asic-pex`: 아래를 모두 만족하면 pass(2026-11-29 리뷰 I1·I2·M3로 강화).
  - 키트 `Calibre/PEX/MIPT/typical.mipt`의 sha256이 `manifest.json`과 같다(다른 키트면 실패).
  - `final.def`에 non-default rule·TAPERRULE이 없고, 신호 넷의 RECT가 그 층 기본 폭보다 넓지 않고, 전원(special) 선이 2 µm(Calibre 대조 코어의 가장 넓은 전원선)보다 넓지 않다(규칙이 맞는지 보이지 못한 구조는 실패, fail-closed). 전원이 아닌 넓은 비신호 금속은 검사하지 않는다.
  - `extracted.spef`에 넷·C가 있고 저항 합 > 0, 저항이 있는 넷이 모두 C > 0.
  - `read_spef` 뒤 `report_parasitic_annotation`의 기생값 없는 driver 0개, 일부만 있는 driver 0개(일부만 추출된 SPEF는 실패).
  - 그 SPEF의 setup·hold 최악 slack ≥ 0.
  규칙 파일 sha256을 결과에 남긴다. Calibre와의 오차는 판정에 쓰지 않는다.

### 파일

| 파일 | 내용 |
| --- | --- |
| `scripts/asic/rcx_rules.py` | MIPT 읽기, 2-D 풀이, bench 기준 SPEF, `layer-rc`(오프라인, numpy·scipy 필요) |
| `scripts/asic/pex_compare.py` | DSPF·SPEF 읽기, 패턴·코어·slack 대조(오프라인, numpy 필요) |
| `verification/asic/rcx/` | 규칙 3개, `layer_rc.tcl`, `manifest.json`(입력 sha256·명령·값) |
| `scripts/asic/core_flow.tcl`, `scripts/asic/flow.py` | 위 흐름 변경, `stage_log`·`spef_rc`·`pex_sta` |
| `tests/asic/test_pex.py` | 흐름 판정(리뷰 반례 포함), `pex_scope`, 키트 MIPT 해시, 규칙 파일·`layer_rc.tcl`과 manifest 일치, 풀이 시험(Sakurai–Tamaru·격자 수렴) |
| `requirements-ci.txt` | numpy·scipy 고정(풀이 시험을 CI에서 돌리려고) |
| `verification/reliability/**` | `golden/pex-openrcx-20261129/`(대조 기록), 대응표 `pex`·`pnr-sta` 행, 미검증 `pex`·`wire-rc-zero` |
| 문서 | 이 SPEC, `docs/verification/rtl-to-gds-guide.md`·`drc-lvs-handoff.md`의 RC 설명 |

## 결과

전체 수치와 넷별 값은 `verification/reliability/golden/pex-openrcx-20261129/`(README·`summary.json`·CSV)에 있다. 요약(오차 = (OpenRCX − Calibre) / Calibre, "중앙"은 절댓값의 중앙값):

| 대상 | typical | bestRC | worstRC |
| --- | --- | --- | --- |
| 코어 넷 468개 총 C 중앙 / 최악 | 12.4 % / +57.4 % | 10.9 % / +52.8 % | 14.3 % / +62.8 % |
| 코어 총 C 합 | +11.5 % | +9.9 % | +13.5 % |
| 코어 최대 단자 쌍 R 중앙 / 최악 | 5.3 % / +30.7 % | 6.1 % / +27.8 % | 5.3 % / +30.3 % |
| 끝점 72개 slack 차 최대 setup / hold (ns) | 0.166 / 0.113 | 0.116 / 0.090 | 0.192 / 0.147 |
| 최악 slack setup Calibre → OpenRCX (ns) | 48.316 → 48.162 | 48.423 → 48.354 | 48.150 → 47.982 |
| 패턴 넷 368개 총 C 중앙 / 최악 | 11.2 % / +381.4 % | 11.3 % / +363.3 % | 11.1 % / +401.3 % |
| 패턴 넷 272개 R 중앙 / 최악 | 5.8 % / +20.4 % | 6.1 % / +20.4 % | 5.8 % / +20.4 % |
| 패턴 단위 길이 총 C, 단일·평행·세 선(본선 DEF) 중앙 / 최악 | 0.4~5.4 % / 최대 7.3 % | 0.7~6.8 % / 최대 7.4 % | 0.4~4.2 % / 최대 10.6 % |
| 패턴 단위 길이 R | 0.0 % | 0.0 % | 0.0 % |

- 최악 hold 끝점(`_819_/D`)은 모든 corner에서, 최악 setup 끝점(`_769_/D`)은 typical·worstRC에서 Calibre SPEF 결과와 같다. bestRC setup은 Calibre `_822_/D`(48.4225 ns), OpenRCX `_769_/D`다(Calibre에서 `_769_/D`는 36 ps 위, 5번째).
- 같은 층 결합 C는 단위 길이에서 OpenRCX가 8~14 % 크다. Calibre 교차 결합은 0.13~0.34 fF/교차다. 교차 1개당 결합은 OpenRCX에서 0이다. `-coupling_threshold`를 기본 0.1 fF에서 0.001 fF로 낮춰도 0이었다(2026-11-29 리뷰와 재실행). 그래서 원인은 결합 문턱이 아니다. 원인은 확인하지 못했다(OpenRCX 26Q2-1164 규칙 모델이 다른 층 교차를 결합이 아니라 접지로 계산하는 것으로 추정). 코어 결합 C 합이 Calibre의 절반 이하(−56 %)인 것도 이 결과와 같은 방향이다.
- 넓은 판과 겹친 선(판 위 패턴)과 층마다 폭이 다른 넷(패턴 DEF의 non-default rule)에서는 OpenRCX가 크게 틀린다(golden README "주어진 DEF의 OpenRCX 문제").
- 흐름의 전역 배선 추정(같은 코어 DEF, typical): 총 C 합 +3.9 %, 넷별 중앙 25.3 %, 끝점 slack 차 setup 최대 0.147 ns, hold 0.064 ns.

흐름(PR마다, main 16c6f59의 코어, 로컬 `run_asic --gate`):

| 검사 | main (배선 RC 0) | 이 브랜치 |
| --- | --- | --- |
| `asic-estimated-sta` setup / hold (ns) | 49.257 / 1.482 | 48.165 / 1.507 |
| `asic-pex` setup / hold (ns) | `unsupported` | 48.329 / 1.501 |
| 실행 시간 | 153 s | 162 s |

배치배선(`final.def`)과 칩 GDS는 main과 같다. 종료 코드는 둘 다 0이고, `unsupported`로 남은 것은 `asic-drc`·`asic-chip-lvs`·`asic-chip-timing`·`asic-pinmap`이다.

### 합격 조건과 검증

1. `estimated.spef`의 총 C·저항이 0보다 크다(흐름 `asic-estimated-sta`).
2. `extracted.spef`의 배선 있는 넷이 모두 C > 0이고 그 SPEF의 setup·hold slack ≥ 0(흐름 `asic-pex`).
3. 같은 패턴·코어 DEF에서 OpenRCX와 Calibre의 넷별 R·C, 같은 netlist·Liberty·SDC의 끝점 slack을 3 corner 모두 기록(golden `pex-openrcx-20261129`).
4. 규칙 파일과 `layer_rc.tcl`이 `manifest.json`과 같고, `layer_rc.tcl` 값이 manifest의 MIPT 값에서 나온다(`tests/asic/test_pex.py`).
5. 대응표·미검증 목록을 바꾸므로 `baseline-guard`가 실패한다(기준점 PR, 도재겸 우회 머지).

## 판정 기준 (팀 결정 전, 게이트에 쓰지 않음)

### 결과 전에 정한 기준과 비교

결과를 보기 전에 적은 기준은 C5 계획(`pex-reference-20261128` 준비 단계, PLAN 4절)의 처음 제안 하나다: typical 단위 길이 접지 C·총 C ±5 %, 결합 C(0.5 fF 이상) ±10 %, R ±3 %. 이 기준으로 보면 **R만 맞고 C는 불일치다**. 대응표 `pex` 행(PEX R·C 값)의 "불일치"는 이 비교다.

| 항목 | 사전 기준 | typical | bestRC | worstRC | 판정 |
| --- | --- | --- | --- | --- | --- |
| 단위 길이 R | ±3 % | 0.0 % | 0.0 % | 0.0 % | 맞음 |
| 단위 길이 총 C(단일·평행·세 선) 최악 | ±5 % | +7.3 % | +7.4 % | +10.6 % | 넘음 |
| 단위 길이 같은 층 결합 C 최악 | ±10 % | +23.1 % | +22.4 % | +24.5 % | 넘음 |
| 교차 결합 | ±10 % | −100 % | −100 % | −100 % | 넘음 |
| 코어 넷 사이 결합 C 합(참고, 사전 기준 없음) | - | −56 % | −54 % | −57 % | - |

패턴 368개 넷은 모두 non-default rule이 붙은 넷이다(끝의 via 탑 폭이 본선과 다름). 넷별 총값은 그 영향을 받았고, 단위 길이 값은 본선만 남긴 DEF로 뽑았다.

### 관측 뒤에 만든 제안

아래는 **결과를 본 뒤에** 팀이 허용 오차를 정할 때 출발점으로 쓰도록 적은 제안이다. 관측값 바로 위에 놓였으므로 이 제안으로 "일치"를 주장하지 않는다. 지금 게이트에는 넣지 않는다(SPEC 0019).

| 항목 | 관측 뒤 제안 | typical | bestRC | worstRC |
| --- | --- | --- | --- | --- |
| 끝점 slack 차(같은 STA, SPEF만 다름) | setup·hold 각각 0.25 ns 이하 | 0.166 / 0.113 ns | 0.116 / 0.090 ns | 0.192 / 0.147 ns |
| 코어 총 C 합 | ±15 % | +11.5 % | +9.9 % | +13.5 % |
| 패턴 단위 길이 R | ±3 % | 0.0 % | 0.0 % | 0.0 % |
| 패턴 단위 길이 총 C(단일·평행·세 선) | ±10 % | 최대 7.3 % | 최대 7.4 % | **최대 10.6 %(제안도 넘음, triple/MET3)** |
| 패턴 단위 길이 같은 층 결합 C | ±25 % | 최대 +23.1 % | 최대 +22.4 % | 최대 +24.5 % |
| 판 위·교차 결합 | 기준 없음(미검증 `pex`) | 판 위 최대 +381 %, 교차 0 | 같음 | 같음 |

0.25 ns는 같은 Calibre SPEF에서 OpenSTA ↔ Tempus 차(setup 0.253 ns, `sta-20261128`)와 같은 크기다. 비율 제안은 위 사전 기준보다 넓고, worstRC 단위 길이 총 C는 이 넓은 제안(±10 %)도 넘는다.

## 한계

- **판 위 선과 교차 결합.** OpenRCX(26Q2-1164)는 넓은 판과 겹친 선의 결합을 판 폭 전체로 계산해 판 위 총 C가 최대 +381 %다. 교차 1개당 결합은 OpenRCX에서 0이다. `-coupling_threshold`를 기본 0.1 fF에서 0.001 fF로 낮춰도 0이었다(2026-11-29 리뷰와 재실행). 그래서 원인은 결합 문턱이 아니다. 원인은 확인하지 못했다(OpenRCX 26Q2-1164 규칙 모델이 다른 층 교차를 결합이 아니라 접지로 계산하는 것으로 추정). 코어 결합 C 합이 Calibre의 절반 이하인 것도 같은 방향이다. 미검증 `pex`에 남긴다.
- **층마다 폭이 다른 넷.** non-default rule(또는 TAPERRULE)이 붙고 MET2·MET3 본선과 다른 폭의 via 탑이 섞인 넷에서 OpenRCX 총 C가 폭·간격과 무관해진다. 흐름 코어에는 non-default rule이 없다(CTS `-apply_ndr none`). 앞으로 NDR이나 넓은 신호선, 2 µm보다 넓은 전원선이 생기면 `asic-pex`가 실패한다(fail-closed, `pex_scope`). 전원이 아닌 넓은 비신호 금속은 보지 않는다. 미검증 `pex`에 남긴다.
- **typical만 판정.** 흐름은 typical 규칙과 TT Liberty만 쓴다. bestRC·worstRC 규칙과 대조 수치는 있지만 PR 판정에는 쓰지 않는다.
- **배치 단계 RC.** 배치·CTS 단계의 `set_wire_rc -signal -resistance 0.08 -capacitance 0.0002`(`core_flow.tcl`)는 바꾸지 않았다. 이 PR에서 배치·CTS를 바꾸지 않으려는 결정이다. 이 값은 kΩ/µm 단위라 80 Ω/µm로, MIPT MET1(0.08 Ω/□, 폭 1 µm → 0.08 Ω/µm)보다 약 1000배 크다. 이 값이 배치·CTS에 계속 쓰인다. 다음 작업에서 `set_wire_rc -layer`로 바꾸는 것을 제안한다. 또한 게이트의 slack은 Calibre로 직접 대조한 코어(11-28 코어, `final.def` `77e823d0…`)가 아니라 main 16c6f59 코어(`final.def` `7d4972d4…`)의 값이다.
- **조립 배선.** GPIO와 코어 사이 조립 배선(KLayout에서 추가)은 추출하지 않는다. 칩 단위 타이밍은 미검증 `pnr-sta-vs-innovus-tempus`다.
- **2-D 해석.** 규칙은 긴 평행선의 단면(2-D)으로 만든다. 끝·모서리·교차의 3-D 효과는 OpenRCX가 자체 모델로 더한다. bench 문맥선(직교선)은 꽉 찬 판으로 바꿔 풀었다(구현 판단).
- **흐름 재현성.** 규칙 생성(`rcx_rules.py`)은 오프라인 도구라 CI에서 다시 만들지 않는다. CI는 커밋된 규칙 파일이 manifest와 같은지 본다. 2026-11-29 `requirements-ci.txt`에 numpy·scipy를 고정해 넣어, 풀이 시험(Sakurai–Tamaru, 격자 수렴 < 0.5 %)이 CI에서도 돈다. 리뷰에서 보관한 `mkrules.tcl`로 `write_rules`를 다시 돌리면 OpenROAD가 `bench_read_spef` 뒤에 Signal 11로 죽었다는 보고가 있었다. 같은 날 `bench.lef`·`typical.spef`가 있는 폴더에서 `SPEF=typical.spef RULES=rcx_typical.rules openroad -no_init -exit mkrules.tcl`로 다시 돌려 종료 0, 규칙 파일 sha256 `c0757fc3…`(저장소 파일과 같음)을 얻었다. 재검토에서 원인도 확인됐다: `SPEF`·`RULES`를 `/mnt/c` 절대 경로로 주면 Signal 11로 죽고, 작업 폴더 상대 경로로 주면 종료 0에 같은 해시가 나온다.

## 2026-11-29 리뷰 반영

독립 리뷰(수정 필요, Critical 1·Important 4)를 받고 다음을 고쳤다.

| 지적 | 고친 것 |
| --- | --- |
| C1 "일치"가 근거보다 강함 | 대응표 행을 둘로 나눔: `pex-sta`(PEX 끝점 slack 영향, 일치), `pex`(PEX R·C 값, 사전 기준 대비 불일치). 관측 뒤 제안은 "판정 기준" 절에 따로 표시 |
| I1 일부 추출·R 0 통과 | `report_parasitic_annotation` 기생값 없는 driver 0, 저항 합 > 0. `estimated.spef`도 배선 있는 넷 C > 0 |
| I2 NDR·넓은 판 통과 | `pex_scope`: NDR·TAPERRULE·기본 폭보다 넓은 신호 RECT가 있으면 `asic-pex` 실패. 재검토(R1-I1) 뒤 2 µm(Calibre 대조 코어의 가장 넓은 전원선)보다 넓은 전원(special) 선도 실패로 더함. 전원이 아닌 넓은 비신호 금속은 검사하지 않음 |
| I3 교차 결합 0의 원인 | "0.1 fF 문턱" 설명을 지움. 0.001 fF로도 0, 원인 미확인 |
| I4 via 해석 선택 | via 사슬은 보정에 쓴 자료로 분류 |
| M1~M6 | `set_wire_rc` 이유, 키트 MIPT 해시 검사, 문서 불일치, 대문자 이름 충돌 오류, 격자 수렴 시험·CI scipy |

## 2026-11-30 서버 없는 후속 작업

학교 서버 사용이 종료됐다. 새 상용 실행 없이 C5(개발·교차 결합 진단), C19(표준 bench 보정), C17(봉인한 독립 검증)을 사용한다. 기준을 완화하거나 OpenRCX 결과로 상용 정답지를 고치지 않는다.

### 구현 계획과 범위

- `pex_compare.py`: 좌표 없는 DSPF 내부 노드 `*|S (n:6)`에서 닫는 괄호를 노드 이름으로 읽는 오류를 수정한다. 실제 소자·R·C 값을 바꾸지 않는다. 기존 Calibre 자료를 새 parser로 다시 읽어 비교 변화가 있는지 기록한다.
- `rcx_reference.py`: C19의 순수 금속 DSPF를 표준 bench SPEF로 바꾸는 오프라인 도구를 추가한다. manifest의 net/양 끝 port 이름으로 대소문자를 복원하고 원래 R/C network를 보존한다. 누락·중복·미확인 node, 끊긴 저항 경로, 음수/비유한 값, header C 불일치는 실패다. 단위 환산 외 보정 계수는 넣지 않는다. 원본 해시와 변환 해시·net/port/소자 수를 남기고 LF로 쓴다.
- `verification/asic/rcx/`에 상용 기준 SPEF로 v1/v2 규칙을 재생성하는 Tcl 명령을 보관한다. 출력 경로의 dir/file을 나눠 `write_rules`에 전달한다. 기본 CI 규칙·실제 흐름은 교체하지 않는다.
- `verification/reliability/golden/pex-offline-20261130/`에 C19 상용 출처·입력/출력 해시, 개발 비교 요약, 미채택 이유를 보관한다. 큰 DSPF/SPEF·PDK·서버 식별 정보는 넣지 않는다. 기존 golden은 수정하지 않는다.
- `tests/asic/`에서 괄호만 있는 내부 노드, 결합/접지 구분, 분할 저항의 양 끝 R 보존, 잘못된 입력 거절을 검사한다. SPEC 0017에는 seal ring 미사용 결정과 과거 타이밍 근거의 범위를 기록한다.

흐름 변경: 없음. 시각화 생략 이유: 추가 도구는 이미 받은 기준 파일의 오프라인 변환·비교만 하며 RTL→GDS 실행 순서와 판정 조건을 바꾸지 않는다.

수정할 parser의 차이는 다음과 같다. 잘못된 `n:6)` 이름 대신 실제 저항·용량이 참조하는 `n:6`을 사용한다.

```diff
- node = line[line.index('(') + 1:].split()[0]
+ node = line[line.index('(') + 1:].split()[0].rstrip(')')
```

### 근거와 검증 순서

1. C5로 원인 진단과 개발 비교를 한다. C20은 로컬 최소 재현만 있고 상용 실행은 하지 못했으므로 Calibre 대조 근거로 쓰지 않는다.
2. C19의 typical/bestRC/worstRC 결과로 보정 후보를 만든다. 입력은 실제 OpenDB의 42,444 net/84,888 port 도형이며 source ODB·GDS·DSPF 해시를 기록한다. 추출 exit 0은 정확도 합격이 아니다.
3. C17은 후보 코드·규칙 해시와 적용 범위를 고정한 뒤에만 연다. 결과를 보고 다시 보정하면 독립 검증 자격을 잃는다. 새 holdout을 얻을 서버가 없으므로 개발에 쓰지 않는다. 개발 기준조차 충족하지 못한 후보 때문에 C17을 소모하지 않는다.
4. 기존 단위 R ±3%, 총/접지 C ±5%, 0.5 fF 이상 결합 C ±10%라는 사전 제안을 유지한다. 이 제안을 새 CI 판정 기준으로 도입하는 작업은 아니다. 못 맞춘 항목은 `pex` 미검증에 남긴다. 직교 결합이 계속 0이면 알려진 과소 추정으로 적는다.

현재 개발 관측: 같은 도구·DEF·저항·0.001 fF 결합 문턱으로 비교한 typical 단일·평행·세 선 106개에서, MIPT 규칙의 최대 단위 총 C 오차 7.34%가 C19 v1에서는 8.50%였다. 같은 층 결합 최대 오차는 23.11%에서 16.73%로 줄었으나 기준을 넘고, 직교 교차 결합은 두 구성 모두 0이다. v2는 큰 저항 오차가 있어 채택하지 않는다. 기본 폭 subset의 개선만으로 전체 범주를 통과시켰다고 하지 않는다. 수정 후 18개 비교를 다시 계산해 C5 기준값이 바뀐 net은 0개임을 확인했다. C19 세 코너의 모든 R/C와 단자 보존을 독립 재독해로 확인했고 재생성한 v1 규칙도 이전 개발 후보와 바이트 동일했다. 근거는 `verification/reliability/golden/pex-offline-20261130/`에 있다.

### 추가 실행 결과와 현재 판단

C5의 `X_MET1xMET2_N10_V`(ID 287)를 OpenRCX 실행 로그로 추적했다. 0.001 fF 문턱에서도 `OverUnder Total Open`과 `OverSubRC (No Neighbor)`를 거치며 fringe를 접지 C로 더하고 결합은 0으로 남았다. 같은 조건의 평행선 ID 59에서는 결합이 양수였다. 이 결과는 교차를 문맥 피복으로 처리하는 소스 경로와 일치한다. 단일 선택 net의 관측으로 모든 형상·버전의 한계를 증명한 것은 아니다.

서버 데이터로 표준 보정을 다시 해도 C5 개발 기준을 충족하지 못했다. 임의 계수를 더하지 않고 기본 규칙을 유지하며 `pex`는 불일치로 남긴다. 독립 검증을 소모할 후보가 아니므로 C17은 열지 않았다. K3/K4의 과거 코어 타이밍과 C13의 DRC·LVS 근거도 구분한다(SPEC 0017).

## 2.5D 교차 결합 후보와 보존 재분배 도구 (2026-11-30 후속)

### What·Why

기본 `core_flow.tcl`의 OpenRCX 규칙과 `pex` 불일치 판정은 유지한다. 기존 규칙의 교차 결합 0을 진단하기 위한 독립 보조 도구를 추가한다. `rcx_field.py`는 기존 MIPT 기반 유한체적 계산기를 옮기며, `rcx_crossing.py`는 두 방향 선–평면 결합에서 겹친 평행판 성분을 한 번 뺀다. `rcx_redistribute.py`는 이미 계산된 명시적 node-pair의 C를 SPEF에 전달하고 R·포트·각 net 총 C 보존을 별도 재독해로 검사한다. 이 전달 검사는 물리 정확도 시험을 대신하지 않는다.

교차 결합 후보식은 다음과 같다. 폭·높이는 µm, 선–평면 용량은 fF/µm다.

```text
Cc = Clower_to_upper_plane * upper_width
   + Cupper_to_lower_plane * lower_width
   - eps0 * lower_width * upper_width / integral_gap(dz / epsilon_r)
```

계수를 적합하지 않는다. `integral_gap`은 해당 corner MIPT 유전체에서 직접 구한다. 2D 계산에서는 상대층 판을 기판 ground에 합치지 않고 별도 도체로 두어 두 도체 사이의 비대각 용량을 읽는다. 이 식은 개발 중인 2.5D 근사이며 상용 추출기의 내부 구현을 증명한 식이 아니다.

### How·검증 계획

- 구현: `scripts/asic/rcx_field.py`, `rcx_crossing.py`, `rcx_redistribute.py`; 시험: `tests/asic/test_rcx_crossing.py`, `test_rcx_field.py`, `test_rcx_redistribute.py`.
- 순수 함수는 평행판 중복 제거·상호성·유전체 분할 불변·서로 다른 유전체의 직렬 적분·비유한 값/틈/겹침 거절을 시험한다. FV2D의 격자·경계 오차는 별도로 기록한다. 단일 계산의 확률 표준오차가 0인 것을 수치 오차 0으로 쓰지 않는다.
- 합성 stack으로 유전율에 따른 전체 행렬의 비례·대칭·양의 접지 C, 별도 평면 전극, cache 격리, 겹친 도체/mesh budget 거절, 입력 해시를 남기는 JSON 명령의 왕복·덮어쓰기 금지를 검사한다. 실행에는 `requirements-ci.txt`의 NumPy/SciPy가 필요하다.
- `verification/asic/rcx/crossing-development.json`에 개발 대조의 요약·원본 해시·미채택 후보를 보관한다. 기존 golden·실사용 rules와 대응표는 바꾸지 않는다. 원본 PDK·상용 DSPF·다른 조 자료는 포함하지 않는다.
- 재분배는 입력 SHA·단위·node 소유·중복 pair·해당 node의 누적 ground budget을 검사한다. 음수가 되면 멀리 있는 node의 C를 가져오거나 값을 자르지 않고 중단한다. 기존 파일을 덮어쓰지 않으며, 모든 R·단자·기존 결합·net 총 C 보존을 독립 SPEF 재독해로 확인한다.
- C5/C19는 개발 대조다. C17은 **코드·규칙 해시 및 지원 범위가 고정되고 개발 기준을 만족한 후보**에서만 독립 확인에 사용한다. 현재 같은 층 C/총 C가 기준을 넘는 후보는 C17을 소비하지 않는다.
- 기존 typical 단위 R ±3%, 접지/총 C ±5%, 결합 C(0.5 fF 이상) ±10% 제안을 유지한다. 결과 일부가 좋아져도 `pex` 전체를 합격으로 올리지 않는다. 기본 흐름·게이트·RTL·GDS·실사용 규칙은 바꾸지 않는다.

흐름 변경: 없음

시각화 생략 이유: 기존 RTL→GDS와 판정 순서는 유지하며, 별도 오프라인 계산·보존 검사 명령을 추가한다. 모델의 핵심 변경은 위 수식이고 SPEF 전달 전후는 다음과 같다.

```diff
 net A: node a -> ground Cga       net B: node b -> ground Cgb
+net A: node a -> ground Cga-Cc    net B: node b -> ground Cgb-Cc
+node a <---- coupling Cc ----> node b
 # R·포트·각 net 총 C는 보존. 이 변환은 Cc 추정의 정확도를 뜻하지 않는다.
```

### 현재 개발 관측

C5 6방향 교차의 3코너에서 계수 적합 없이 계산한 최대 상대 오차는 0.88% 미만이고, FSV의 수치 3σ를 더한 보수 상한은 1.74% 미만이었다. plane 반폭 100→200 µm 차이는 최대 0.16%였다. C19의 이웃 선을 보존한 6쌍에서도 최대 오차 0.96%였다. 이는 관측 뒤 고른 후보식의 개발 대조이며 독립 합격 판정이 아니다.

직접 2D 계산의 C5 55단면·106 net 전체는 여전히 미달이다(typical 최대 총 C 11.39%, 접지 C 7.79%, 같은 층 결합 C 18.09%). C19-only 회귀와 lookup 후보도 별도 개발 비교에서 미달해 채택하지 않았다. 따라서 교차 근사식의 개선을 전체 PEX·제출 검증의 완성으로 쓰지 않는다. 새 서버 실행과 C17 개봉은 하지 않았다.

저장소의 portable FV2D 구현을 실제 MIPT 세 코너, 기본 최소 폭의 3층 쌍·양 방향과 다시 대조했다. 격자 0.02 µm·plane 반폭 100 µm·상부 경계 40 µm에서 최대 오차 0.585%였다. 이전 FSV 후보 수치와 이 구현의 수치는 구분한다. C5 typical 66개 교차를 실제 node 좌표에 분배한 별도 연구에서는 264개 node-pair와 368 net의 보존 검사를 통과했다. 이는 양 끝 node를 쓰는 집중 근사이며 자동 geometry-to-node 추출 기능은 이번 코드에 포함하지 않는다.

C19 같은 층 216그룹의 중앙·양 바깥 master 총 648행 중 통계 수렴은 634행이다. 미수렴 14행과 수치 불확실성을 보존했다. C19만으로 선택·해시 고정한 잔차 모델을 C5에 한 번 평가했으나, 최대 ground/결합/총 C 오차가 11.63%/51.29%/16.55%로 오히려 커져 미채택했다. C19 유한 길이·끝단이 포함된 값과 C5의 길이 차분으로 끝단을 없앤 값은 동일한 보정 목표가 아니고, 다섯 선과 한두세 선의 배치도 다르다. 이 진단을 근거로 C5에 다시 계수를 맞추지 않았다.

### 보조 도구 실행

아래는 사용 형식이다. `typical.mipt`는 로컬 키트 파일이며 저장소에 복사하지 않는다. 입력 폭은 µm다. 요청은 명시적으로 고립된 직교 교차여야 하며, 실제 routed design에서 주변 차폐가 없는지 자동 판단하지 않는다.

```json
{
  "scope": "isolated_orthogonal_crossing",
  "scenes": [
    {"id": "M1_M2", "lower_layer": "MET1", "upper_layer": "MET2", "lower_width": 0.8, "upper_width": 1.0}
  ],
  "numerical": {"hmin": 0.02, "plane_halfwidth": 100, "margin": 15, "air_top": 40}
}
```

```sh
python scripts/asic/rcx_crossing.py typical.mipt request.json crossing.json
python scripts/asic/rcx_redistribute.py source.spef explicit-node-plan.json candidate.spef
```

재분배 plan의 schema는 `rcx-explicit-crossing/v1`이다. `source_spef_sha256`, 원본 `c_unit` 객체(`multiplier`, `unit`), `pairs`를 요구한다. 각 pair는 `net_a`, `net_b`, `node_a`, `node_b`, `capacitance_fF`를 갖는다. node는 원본 SPEF에 이미 존재하고 해당 net에 속해야 한다. 기하 좌표를 SPEF node에 대응하는 작업은 이 명령에 포함하지 않는다. 기존 ground C를 node별로 차감해 결합 C로 전달하므로, 보존 검사를 통과해도 원래 총 C 정확도가 좋아졌다는 뜻은 아니다.

출력은 물리 정확도 미평가·기본 흐름 미변경을 명시한다. 수치 수렴 확인에는 격자 간격과 경계 크기를 바꾼 별도 계산이 필요하다. `candidate.spef.audit.json`은 R·단자·기존 결합·각 net 총 C 보존과 입력/출력 해시를 남긴다. 기존 출력이 있으면 중단한다.

## RFC 확인

RFC 0001의 연산·통신·오류·리셋 규칙과 정답 모델은 바꾸지 않는다. RTL과 배치·배선 결과(GDS)를 바꾸지 않고, 배선 뒤 RC 계산과 검사만 더한다.

RFC 0002 DOC01~DOC04에 따라 이 문서는 구현 계획과 결과 기록이며 제작 규약을 정하지 않는다. OpenRCX 규칙은 키트 MIPT에서 만든 것이고 Calibre 대조 수치는 기록일 뿐, 제출 승인이나 허용 오차 결정이 아니다. 사실(Calibre·OpenRCX 출력 수치)과 구현 판단(MIPT 해석, via 넓이 환산, bench 문맥선을 판으로 푼 것)을 나눠 적었다. PR01·AUTO01에 따라 기능 브랜치에서 PR로 검토받고, 대응표·미검증 목록 변경은 SPEC 0019대로 도재겸이 근거를 확인한 뒤 우회 머지한다. 에이전트는 머지하지 않는다.
