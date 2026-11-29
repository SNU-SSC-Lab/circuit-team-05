# OpenRCX ↔ Calibre xRC 대조 (2026-11-29)

키트 MIPT 공정 단면으로 만든 OpenRCX 규칙(`verification/asic/rcx/`, SPEC 0026)을 Calibre xRC 기준 자료(`../pex-reference-20261128/`)와 같은 입력에서 맞대 본 기록이다. 대응표(`../../table.json`)의 `pex-sta`(끝점 slack 영향)·`pex`(R·C 값)·`pnr-sta` 칸 근거다.

- Calibre 값은 상용 출력(`pex-reference-20261128`의 DSPF·SPEF)에서, OpenRCX·OpenSTA 값은 같은 날 로컬 실행에서 옮겼다. `summary.json`이 요약, `patterns.csv`·`core.csv`가 넷별 총 C·R(3 corner)이다.
- OpenRCX 규칙은 Calibre 값으로 계수를 맞추지 않았다. 다만 via 넓이 환산 방식(corner별 `min_width`)과 bench 표 범위(폭 ×8·×25, MET1 간격 0.8)는 Calibre 결과를 보고 정했다. 그래서 via 사슬 6개는 독립 검증이 아니라 보정에 쓴 자료다. 나머지 패턴은 보정에 쓰지 않았고 나누지 않았다.
- 수치는 기록만 한다. 허용 오차는 팀이 정할 때까지 게이트에 쓰지 않는다(SPEC 0019). 제안은 SPEC 0026에 있다.
- OpenRCX가 쓴 SPEF(패턴·코어·추정, 3 corner)는 저장소에 넣지 않았다. sha256은 `summary.json`의 `meta.openrcx_spef_sha256`에 있다.

## 같은 입력

| 입력 | sha256 |
| --- | --- |
| 패턴 DEF `c5_patterns.def`(Calibre에 준 GDS와 같은 금속 도형) | `41f5eb72bfff9643dd5775912c2cfb5ac6e0530f6ab32aa04e1389db04046533` |
| 코어 DEF `final.def`(Calibre에 준 코어 GDS `fa6ab910…`과 같은 배치배선) | `77e823d01476c16ded7c20964c0367f3227a6fe8038146c1653570c6cf40991d` |
| netlist·제약·Liberty | `sta-20261128`과 같음(`final.v` `1ffd0df6…`, `constraints.sdc` `6fd6c5c4…`, TT Liberty `0c84f0d9…`) |
| Calibre 코어 SPEF | `sta-20261128`이 쓴 이름만 고친 파일(typical `d2907b81…`, bestRC `70fa24c6…`, worstRC `c25375c6…`) |
| OpenRCX 규칙 | `verification/asic/rcx/manifest.json`(typical `c0757fc3…`) |

실행: OpenROAD `26Q2-1164-g08f67ee5ec`의 `extract_parasitics -ext_model_file rcx_<corner>.rules -lef_res`(층 면저항·via 저항은 MIPT 값으로 `setResistance`), OpenSTA `3.1.0`(지연 계산기 `dmp_ceff_elmore`, `sta-20261128`의 OpenSTA 스크립트 그대로). 비교는 `scripts/asic/pex_compare.py`. 오차 = (OpenRCX − Calibre) / Calibre.

## 코어 (같은 DEF, 넷 468개)

| corner | 총 C 중앙(절댓값) / 최악 | 총 C 합 Calibre → OpenRCX | 넷 사이 결합 C 합 | 최대 단자 쌍 R 중앙 / 최악 |
| --- | --- | --- | --- | --- |
| typical | 12.4 % / +57.4 % | 10232 → 11412 fF (+11.5 %) | 3310 → 1468 fF | 5.3 % / +30.7 % |
| bestRC | 10.9 % / +52.8 % | 8985 → 9874 fF (+9.9 %) | 2994 → 1381 fF | 6.1 % / +27.8 % |
| worstRC | 14.3 % / +62.8 % | 11564 → 13127 fF (+13.5 %) | 3555 → 1533 fF | 5.3 % / +30.3 % |
| typical, 전역 배선 추정(`estimated.spef` 방식) | 25.3 % / +325.7 % | 10232 → 10635 fF (+3.9 %) | - | 66.3 % / +316.9 % |

- OpenRCX는 총 C를 넷마다 약 10~14 % 크게, 넷 사이 결합 C는 절반 이하로 낸다. 아래 패턴의 교차 결합 0과 같은 방향이다. 교차 결합 0의 원인은 확인하지 못했다(결합 문턱 0.001 fF로도 같음).
- R은 넷의 단자 쌍(셀 핀·포트) 가운데 Calibre R이 가장 큰 쌍의 두 단자 저항이다.
- 마지막 줄은 흐름이 PR마다 만드는 `estimated.spef`와 같은 방식(같은 DEF의 배선을 지우고 전역 배선 + `layer_rc.tcl`)이다. 넷별로는 거칠지만 총 C 합은 +3.9 %다. 이전 흐름은 이 값이 모두 0이었다.

## 코어 타이밍 (끝점 72개, Calibre SPEF ↔ OpenRCX SPEF)

| corner | setup 최악 Calibre / OpenRCX (ns) | setup 차 최대 / 평균 | hold 최악 Calibre / OpenRCX | hold 차 최대 / 평균 |
| --- | --- | --- | --- | --- |
| typical | 48.3162 / 48.1617 | 0.166 / 0.094 | 1.6104 / 1.6134 | 0.113 / 0.016 |
| bestRC | 48.4225 / 48.3542 | 0.116 / 0.069 | 1.6158 / 1.6163 | 0.090 / 0.013 |
| worstRC | 48.1502 / 47.9815 | 0.192 / 0.121 | 1.6042 / 1.6076 | 0.147 / 0.022 |
| typical, 전역 배선 추정 | 48.3162 / 48.3369 | 0.147 / 0.082 | 1.6104 / 1.6483 | 0.064 / 0.022 |

- 두 SPEF 모두 OpenSTA로 계산했다(같은 계산기라 차이는 RC에서만 온다). 최악 hold 끝점(`_819_/D`)은 네 경우 모두 Calibre SPEF 결과와 같다. 최악 setup 끝점은 typical·worstRC·추정에서 같고(`_769_/D`), bestRC만 다르다(Calibre `_822_/D` 48.4225 ns, OpenRCX `_769_/D`; Calibre에서 `_769_/D`는 48.4587 ns로 5번째).
- 참고: 같은 Calibre SPEF에서 OpenSTA ↔ Tempus 차는 setup 최대 0.253 ns, hold 최대 0.353 ns였다(`sta-20261128`).

## 패턴 (같은 DEF, 넷 368개; POLY1 6개는 GDS에만 있음)

넷별 총값(주어진 DEF 그대로):

| corner | 총 C 중앙(절댓값) / 최악 | R 중앙 / 최악 (단자 2개 넷 272개) |
| --- | --- | --- |
| typical | 11.2 % / +381.4 % | 5.8 % / +20.4 % |
| bestRC | 11.3 % / +363.3 % | 6.1 % / +20.4 % |
| worstRC | 11.1 % / +401.3 % | 5.8 % / +20.4 % |

typical, 종류별·층별(총 C 중앙 / 최악, R 중앙 / 최악):

| 종류 | 넷 | 총 C | R |
| --- | --- | --- | --- |
| 단일선 single | 20 | 8.5 % / −28.6 % | 3.7 % / +7.6 % |
| 평행 두 선 pair | 156 | 9.6 % / −44.5 % | 7.0 % / +20.4 % |
| 세 선 triple | 36 | 24.9 % / −90.8 % | 4.0 % / +7.8 % |
| 교차 crossing | 78 | 8.6 % / +30.3 % | 1.5 % / +3.1 % |
| 판 위 단일선 over_plane | 36 | 37.6 % / +381.4 % | 5.6 % / +7.6 % |
| 판 위 평행 두 선 pair_over_plane | 36 | 36.8 % / +192.1 % | 4.1 % / +4.1 % |
| via 사슬 via_chain | 6 | 63.7 % / +138.3 % | 7.2 % / +9.3 % |

| 층 | 넷 | 총 C | R |
| --- | --- | --- | --- |
| MET1 | 110 | 5.3 % / +53.2 % | 5.8 % / +20.4 % |
| MET2 | 120 | 23.7 % / +381.4 % | 4.4 % / +12.9 % |
| MET3 | 132 | 17.7 % / +192.1 % | 5.9 % / +10.3 % |
| VIA1 사슬 | 3 | 56.8 % / +70.5 % | 7.0 % / +9.3 % |
| VIA2 사슬 | 3 | 104.1 % / +138.3 % | 7.4 % / +8.4 % |

단위 길이 값((L200 − L50) / 150, 양 끝 구조가 상쇄됨). 아래 "주어진 DEF의 OpenRCX 문제" 때문에 각 넷의 본선 한 줄만 남긴 DEF(`c5_main`, 금속 도형은 본선 그대로)로 뽑았다. 중앙(절댓값) / 최악:

| 종류/층 | typical 총 C | bestRC 총 C | worstRC 총 C | typical 같은 층 결합 C |
| --- | --- | --- | --- | --- |
| single/MET1 | 2.7 % / −2.9 % | 3.3 % / −3.6 % | 2.1 % / −2.3 % | - |
| single/MET2 | 3.7 % / −4.2 % | 4.6 % / −5.1 % | 2.9 % / −3.3 % | - |
| single/MET3 | 5.4 % / −6.0 % | 6.8 % / −7.4 % | 4.2 % / −4.7 % | - |
| pair/MET1 | 0.8 % / +3.3 % | 1.0 % / +3.3 % | 0.8 % / +3.2 % | 13.3 % / +23.1 % |
| pair/MET2 | 1.5 % / +4.8 % | 1.5 % / +4.7 % | 1.7 % / +4.8 % | 13.9 % / +22.5 % |
| pair/MET3 | 2.9 % / +6.9 % | 2.6 % / +5.3 % | 3.1 % / +8.1 % | 7.6 % / +21.4 % |
| triple/MET1 | 0.4 % / +4.6 % | 0.7 % / +4.9 % | 0.4 % / +4.2 % | 9.5 % / +13.9 % |
| triple/MET2 | 0.9 % / +7.1 % | 0.7 % / +7.3 % | 1.2 % / +6.8 % | 11.8 % / +17.5 % |
| triple/MET3 | 1.3 % / +7.3 % | 1.6 % / +4.4 % | 3.5 % / +10.6 % | 8.5 % / +10.6 % |
| over_plane/MET1(판 넷) | 8.8 % / +54.8 % | 9.2 % / +53.7 % | 8.5 % / +56.0 % | 29.9 % / +353.7 % |
| over_plane/MET2 | 48.9 % / +402.1 % | 48.6 % / +383.5 % | 49.1 % / +422.6 % | 38.6 % / +353.7 % |
| over_plane/MET3 | 35.3 % / +106.5 % | 34.4 % / +101.2 % | 36.1 % / +112.5 % | 23.1 % / −53.3 % |

- 단위 길이 R은 모든 corner·층·폭에서 Calibre와 같다(오차 0.0 %, 면저항 × 길이 / 폭). 넷별 R 차이(중앙 약 6 %)는 끝 구조에서 온다. Calibre 단자는 끝 NMOS gate 핀이고 OpenRCX 단자는 같은 pad 위 DEF 핀이다.
- via 하나 + 연결선 한 칸(VIA 사슬 N50 − N10, ÷ 40, **보정에 쓴 자료**): typical VIA1 1.245 → 1.325 Ω(+6.4 %), VIA2 0.941 → 1.006 Ω(+6.9 %), bestRC +7.8 %·+11.0 %, worstRC +6.6 %·+6.3 %. MIPT via 저항을 corner의 최소 cut에서 LEF cut(0.8 µm)으로 넓이 환산한 값이다.
- 교차 1개당 결합(N10 − N1, ÷ 9): Calibre 0.13~0.34 fF, OpenRCX 0. 교차 1개당 결합은 OpenRCX에서 0이다. `-coupling_threshold`를 기본 0.1 fF에서 0.001 fF로 낮춰도 0이었다(2026-11-29 리뷰와 재실행). 그래서 원인은 결합 문턱이 아니다. 원인은 확인하지 못했다(OpenRCX 26Q2-1164 규칙 모델이 다른 층 교차를 결합이 아니라 접지로 계산하는 것으로 추정). 교차 패턴 총 C는 중앙 8.6 %.
- POLY1 6개: Calibre도 POLY1 배선을 추출하지 않는다(키트 deck PEX MAP에 POLY1이 없음). 총 C 1.11 fF(양 끝 pad), R 0.02 Ω.

### 주어진 DEF의 OpenRCX 문제 (OpenRCX 판 26Q2-1164)

- **층마다 폭이 다른 넷.** 패턴 DEF는 끝의 via 탑(MET1·MET2 2.0 µm)과 본선 폭이 달라 모든 넷에 non-default rule이 붙어 있다. MET2·MET3 본선이 있는 이런 넷에서 OpenRCX 총 C가 본선 폭·간격과 무관한 값이 된다(예: MET3 평행선 간격 1.0·1.5 µm가 같은 결합 C). 같은 두 넷에서 via 탑을 빼면 정상 값이 나온다. TAPERRULE로 다시 써도 같다. 코어 DEF에는 non-default rule이 없다.
- **넓은 판과 겹친 선.** 판(MET1 폭 21 µm) 위 선에서 OpenRCX는 판 쪽 계산에 판 폭 전체를 쓰고 결합을 선에 붙여, 판 위 단일선 총 C가 최대 +381 %(약 4.8배)다. 규칙 표가 폭 4배까지만 있던 처음 시도에서는 판 위 패턴 총 C 중앙이 반대로 −58 %였다(판의 넓이 용량을 표가 못 덮음).
- 위 두 가지는 미검증 `pex`에 남겼다.

## 흐름 반영 (PR마다, main 16c6f59의 코어)

같은 커밋 기준으로 main(RC 0)과 이 브랜치의 `run_asic --gate`를 로컬에서 돌렸다. 배치배선 결과(`final.def` sha256 `7d4972d4…`)와 칩 GDS는 같고, 코어 GDS는 날짜 필드만 다르다.

| 검사 | main (배선 RC 0) | 이 브랜치 |
| --- | --- | --- |
| `asic-estimated-sta` setup / hold (ns) | 49.257 / 1.482 | 48.165 / 1.507 (`estimated.spef` 총 C 12.49 pF, 저항 4416개) |
| `asic-pex` setup / hold (ns) | `unsupported` | 48.329 / 1.501 (`extracted.spef` 넷 468개 모두 C > 0, 저항 1459개) |
| 전체 실행 시간 | 153 s | 162 s (`asic-pnr` 8.8 → 9.6 s) |

## 이 결과로 말할 수 있는 것과 없는 것

- 결과 전에 정한 기준(C5 계획: 단위 길이 총 C ±5 %, 결합 ±10 %, R ±3 %)으로는 R만 맞고 C는 넘는다(단위 길이 총 C 최대 +7.3/+7.4/+10.6 %, 같은 층 결합 최대 +23 %, 교차 결합 −100 %, 코어 결합 합 −56 %). 대응표 `pex` 행은 불일치다.
- 같은 코어 DEF에서 OpenRCX 규칙(키트 MIPT에서 만듦)과 Calibre xRC의 SPEF로 계산한 끝점 slack은 setup 최대 0.19 ns, hold 최대 0.15 ns 안에서 같다(3 corner). 최악 끝점은 bestRC setup 하나만 다르다(차 36 ps 안의 순위 차).
- 넷별 총 C는 OpenRCX가 약 10~14 % 크고, 결합 C는 절반 이하다. 결합 C로 판단하는 검사(누화)는 이 규칙으로 하면 안 된다.
- 판 위 선, 층마다 폭이 다른 넷은 OpenRCX가 크게 틀린다. 흐름 코어에는 지금 없는 구조다. NDR·TAPERRULE·층 기본 폭보다 넓은 신호선, 그리고 2 µm보다 넓은 전원(special) 선이 생기면 `asic-pex`가 실패한다(2 µm는 Calibre와 대조한 코어의 가장 넓은 전원선, 지금 흐름도 2 µm). 전원이 아닌 넓은 비신호 금속(special net 밖의 판 등)은 검사하지 않는다(2026-11-29 리뷰·재검토 반영).
- PR마다 도는 판정은 typical 한 corner다. bestRC·worstRC 규칙은 저장소에 있지만 흐름 판정에는 쓰지 않는다.

서버 이름·주소·계정·경로와 원본 로그는 공개 저장소에 넣지 않는다(SPEC 0019).
