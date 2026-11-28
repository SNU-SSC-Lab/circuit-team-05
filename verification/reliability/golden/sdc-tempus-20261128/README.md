# Tempus가 흐름의 새 SDC를 읽는지 (2026-11-28)

흐름 `constraints.sdc` 2행을 OpenSTA 전용 `delete_from_list`에서 표준 `get_ports` 나열로 바꾼 뒤(SPEC 0019), 그 파일을 Tempus가 읽은 기록이다. 미검증 항목 `sdc-portability`를 닫는 근거다. 값은 모두 Tempus 출력에서 옮겼고, 판정에 쓴 보고서는 `reports/`에 있다(로그의 서버 경로는 `<work>`, 호스트는 `<host>`로 바꿔 받았다).

## 입력

`../sta-20261128/`과 같은 `final.v`(`1ffd0df6…`)·키트 Liberty·Calibre SPEF 3 corner(이름만 맞춘 것). SDC는 두 개다.

| SDC | 2행 | sha256 |
| --- | --- | --- |
| 흐름의 새 `constraints.sdc` | `set data_in [get_ports {IN[0] IN[1] IN[2] IN[3] IN_VALID RST_N}]` | `af969d44482a78069a29432973a8d4a4b7c1545126e14a213953cd4d19667bb9` |
| 대조군 `constraints_tempus.sdc`(`sta-20261128`의 사본) | `set data_in [remove_from_collection [all_inputs] [get_ports CLK]]` | `2a041646012af645320c72cb10771496e520cf9e63efff97c31623fe0b7c6bd9` |

Tempus `v23.14-s089_1`, 같은 날 같은 서버에서 SPEF 없음·typical·bestRC·worstRC × 두 SDC = 8회, 모두 종료 0. 스크립트는 K3와 같은 순서에 `check_timing -verbose`, `write_sdc`, 입력 포트별 경로를 더한 것이다.

## 판정

| 조건 | 결과 |
| --- | --- |
| SDC 경고·오류 | 새 SDC 4회 모두 `read_sdc` 줄만 있다(`reports/new_*_sdc_messages.txt`). 옛 SDC에서 나온 `CTE-25`, `TCLNL-312`가 없다 |
| 제약 | 새 SDC의 `write_sdc`에서 `set_input_delay 50 -clock CLK`과 `set_driving_cell -lib_cell BUFX2 -pin Y`가 `IN[0]`~`IN[3]`, `IN_VALID`, `RST_N` 6개 포트에 걸린다. 대조군과의 차이는 VDD·VSS 줄뿐이다(`all_inputs`가 `final.v`의 inout 전원 핀도 고른다) |
| 끝점 slack | 4개 조건 × setup/hold에서 끝점 72개의 {끝점, slack}이 새 SDC와 대조군에서 같다(차 0, `reports/*_paths.csv`) |

최악 slack(ns, 새 SDC = 대조군): SPEF 없음 49.400 / 1.907, typical 48.444 / 1.895, bestRC 48.572 / 1.902, worstRC 48.308 / 1.888. `../sta-20261128/`의 Tempus 값과 같다.

`check_timing`에서 데이터 입력 6개는 입력 지연·구동 없음으로 나오지 않는다. 새 SDC 쪽에는 VDD·VSS(no_input_delay, no_drive)와 CLK(no_drive)만 나온다. 모든 실행에 `IMPESI-4001`(single 모드가 `-siAware` 옵션을 받지 않음, 진행)과 `SPEF-1152`(SPEF의 VDD/VSS 연결 일부 없음)가 같이 나오며 K3와 같다.

## 이 결과로 말할 수 있는 것

- 흐름이 만드는 SDC를 Tempus와 OpenSTA가 같은 제약으로 읽는다. OpenSTA 쪽 전후 동일은 SPEC 0019 "2026-11-28 합성 대조·SDC 문법·칩 타이밍 범위" 절에 있다.
- 흐름 SDC를 그대로 상용 STA에 넣을 수 있으므로, 앞으로 Tempus 대조에 사본이 필요 없다.

## 보고서 (`reports/`)

- `new_<조건>_written.sdc`, `copy_typical_written.sdc`: Tempus `write_sdc`
- `new_<조건>_sdc_messages.txt`: Tempus 로그의 SDC 관련 줄
- `<new|copy>_<조건>_<setup|hold>_paths.csv`: 끝점마다 최악 경로 slack
- `new_typical_check_timing.rpt`, `copy_typical_check_timing.rpt`: `check_timing -verbose`

서버 이름·주소·계정·경로와 원본 로그 전체는 공개 저장소에 넣지 않는다(SPEC 0019). 서버 작업 폴더는 실행 뒤 지웠다.
