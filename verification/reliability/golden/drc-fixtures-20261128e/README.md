# DRC SKEW·POLY2 저항 규칙 fixture Calibre golden (2026-11-28, 묶음 4)

키트 DRC deck의 `SKEW`(DRAWN SKEW)와 POLY2 저항 규칙 10개(`14.PL2PR.*`)마다 만든 fixture 49개를 Calibre로 한 번씩 검사한 결과다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. KLayout 구현은 `scripts/asic/drc_geometry.py`·`drc_ports.py`, fixture 정의는 `scripts/asic/drc_cases.py`의 끝부분(`0781`~`0829`)이다. 이식 내용은 SPEC 0023(`docs/specs/0023-drc-port-batch4.md`)에 있다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C1a·C1c 묶음의 Calibre 실행 결과다. 처음에는 미구현 규칙의 pending golden(`../drc-unported-20261128/golden.json`)에 있었다.
- 11개 규칙을 KLayout으로 옮기면서, 그 파일에서 11개 규칙의 항목 49개를 순서·내용 그대로 이 파일로 옮겼다. 원본 파일은 고치지 않았다(기존 golden 폴더는 고치지 않는다, `../../CHECKPOINT.md` 3절). 원본 파일 sha256(줄 끝 LF)은 `meta.moved_from_sha256` = `cd3c3c67a37b82dc131a2e80a747c28a3fd1c8dc0176d936f21d01a0c12e02c1`이다.
- 새 Calibre 실행은 없다. 도구(`v2023.4_17.10`), DRC deck(키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`), header, 실행 방식(GDS 하나마다 한 번)은 원본 README와 같다.
- `python scripts/asic/reliability.py check-pending`은 pending golden에 남은 이 49개를 `moved`로 센다. 11개 규칙이 `drc_cases_pending.py`의 `MOVED_RULES`에 있고 `drc-rules.json`에서 verified이며, pending 정의가 없고, 이 파일에 같은 `case_sha256`·규칙·Calibre 판정이 있어야 한다. 하나라도 어긋나면 실패다.
- 같은 C1a 묶음의 ACUTE 3개·NONSIMPLE 4개 fixture는 옮기지 않았다. 규칙이 아니라 deck 전역 입력 플래그의 fixture라 pending에 남고, `tests/asic/test_drc_geometry.py`의 `GlobalFlagTests`가 KLayout 입력 검사와 Calibre 결과를 대조한다(SPEC 0023).

## 항목

- 형식은 원본 그대로다: `group`(C1a 6개, C1c 43개), `gds`(Calibre가 읽은 GDS 이름), `rule`, `deck`(모두 DRC), `case_sha256`, `calibre`, `target_count`, `other_rules`, `refused_reason`. C1a 항목 중 Calibre가 RUNTIME WARNINGS를 낸 것은 `runtime_warnings`(경고 원문)가 함께 있다.
- `case_sha256`는 `drc_cases.py` fixture 정의의 해시와 49개 모두 같다. 순서도 같다.
- Calibre 판정이 정의의 기대값과 다른 fixture는 없다(고친 정의 0, `run_case_sha256` 없음).
- Calibre 판정: 위반 28, 위반 없음 21, 입력 거부 0.

| 규칙 | fixture | 규칙 | fixture |
| --- | --- | --- | --- |
| `SKEW` | 6 | `14.PL2PR.E1` | 4 |
| `14.PL2PR.W` | 5 | `14.PL2PR.E2` | 4 |
| `14.PL2PR.L` | 5 | `14.PL2PR.bad1` | 6 |
| `14.PL2PR.S1` | 4 | `14.PL2PR.bad2` | 4 |
| `14.PL2PR.S2` | 4 | `14.PL2PR.bad3` | 3 |
| | | `14.PL2PR.bad4` | 4 |

## KLayout 대조 (2026-11-28, KLayout 0.28.16)

`reliability.py check`가 PR마다 하는 대조와 같다.

```
python scripts/asic/drc_selftest.py --out 폴더
python scripts/asic/reliability.py check --selftest 폴더/selftest.json --out 결과폴더
```

- 11개 규칙 모두 `match`, fixture 49개 중 49개가 대상 규칙 발동 여부에서 Calibre와 같다. 제외 0.
- 대상 밖 규칙 발동(`other_rules`)도 49개 모두 Calibre와 같았다(KLayout 구현 규칙 범위). 예: 폭 1.5 µm 저항에서 `14.PL2PR.E2` 발동, PHRI가 저항 끝을 덜 덮을 때 `14.PL2PR.bad1`과 `14.PL2PR.E1` 함께 발동, LVSD 없는 RES 안 contact에서 `14.PL2PR.S2` 발동. 판정에는 쓰지 않고 기록만 한다.
- `SKEW` fixture 0218·0220·0221에는 예각 꼭짓점도 있다. Calibre는 ACUTE 경고를 내고 `SKEW`를 판정했다. KLayout 흐름(`drc.py`·`drc_audit.py`)은 예각이 있으면 입력 오류로 판정하지 않는다. fixture 시험(`drc_fixture_test.py`)만 입력 플래그를 기록하고 규칙을 판정해 Calibre와 비교한다(SPEC 0023).
- 마커 수는 다를 수 있다. 판정에는 쓰지 않는다.

### deck 해석을 정한 fixture

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0001-14.PL2PR.W-width-1.99`, `0000-…-width-2` | 위반 / 위반 없음 | `WITH WIDTH PPRES < 2`: 폭 2.00 µm는 통과(묶음 1의 열림과 같은 방식, 1 dbu 작게 줄였다 키움) |
| `0009-14.PL2PR.L-length-3-lvsd-flush-width` | 위반 없음 | LVSD가 POLY2와 폭이 같으면 LVSD에 겹치지 않는 PPRES 변(B)이 없어 E가 비고, 길이 3 µm도 잡지 않는다 |
| `0006-14.PL2PR.L-length-3.99`, `0005-…-length-4` | 위반 / 위반 없음 | 저항 길이는 LVSD와 겹친 두 끝 변 사이 INT |
| `0015`·`0016`·`0017` `14.PL2PR.S2` | 위반 | contact가 LVSD에 변으로 맞닿지 않거나(틈 0.01·0.5), 겹치면(−0.01) 위반 |
| `0030-14.PL2PR.bad1-hres-phri-misses-head` | 위반(`14.PL2PR.E1`도 1) | PHRI 변과 겹친 AA 변(둘러싸기 0)도 E1 위반 |
| `0031-14.PL2PR.bad1-no-lvsd-not-a-resistor` | 위반 없음 | LVSD가 없으면 저항이 아니다(PPRES·POLY2_RES 없음) |
| `0219-SKEW-near-45-off-by-one-grid` | 위반 | 45°에서 한 grid 어긋난 변도 SKEW(PDF의 0.01 허용은 deck에 없음) |
| `0221-SKEW-slope-edge-on-key-layer` | 위반 | DRAWN SKEW는 KEY(1) 같은 표시층도 본다 |

## 변형본·칩 대조

- 변형본 golden 두 개(`../drc-mutations-20261128/`, `../drc-mutations-20261128b/`)에도 이 11개 규칙의 Calibre 결과가 들어 있다(deck 전체 실행). `check-mutations --kit`의 대조 결과는 SPEC 0023과 대응표 `drc-mutations` 행에 있다.
- 칩 GDS 네 개(`../chip-openflow-20261128/`, `../chip-v2-20261128/`와 같은 sha256)에서 KLayout 구현 규칙 124개는 모두 0건이고 입력 플래그도 없다. SOP28 칩과 v2 칩 두 판의 GPIO 저항 7개가 PPRES로 잡힌다(`14.PL2PR.L` 끝 변 14개, `14.PL2PR.S1` contact 28개). 같은 GDS의 Calibre DRC는 0·0·0건, v2 seal ring 판만 1건(`1.PWL.bad1`, 아직 KLayout에 없음)이다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
