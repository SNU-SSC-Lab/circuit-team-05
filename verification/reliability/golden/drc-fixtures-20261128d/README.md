# DRC active·poly·implant·contact 규칙 fixture Calibre golden (2026-11-28, 묶음 3)

키트 DRC deck의 active·poly·implant·contact 규칙 21개마다 만든 fixture 142개를 Calibre로 한 번씩 검사한 결과다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. KLayout 구현은 `scripts/asic/drc_geometry.py`·`drc_ports.py`, fixture 정의는 `scripts/asic/drc_cases.py`의 끝부분(`0830`~`0971`, 묶음 4가 먼저 머지되어 번호가 밀림)이다. 이식 내용은 SPEC 0021(`docs/specs/0021-drc-port-batch1.md`, 묶음 3 절)에 있다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C1a 묶음의 Calibre 실행 결과다. 처음에는 미구현 규칙의 pending golden(`../drc-unported-20261128/golden.json`)에 있었다.
- 21개 규칙을 KLayout으로 옮기면서, 그 파일에서 21개 규칙의 항목 142개를 순서·내용 그대로 이 파일로 옮겼다. 원본 파일은 고치지 않았다(기존 golden 폴더는 고치지 않는다, `../../CHECKPOINT.md` 3절). 원본 파일 sha256(줄 끝 LF)은 `meta.moved_from_sha256` = `cd3c3c67a37b82dc131a2e80a747c28a3fd1c8dc0176d936f21d01a0c12e02c1`이다.
- 새 Calibre 실행은 없다. 도구(`v2023.4_17.10`), DRC deck(키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`), header, 실행 방식(GDS 하나마다 한 번)은 원본 README와 같다.
- `python scripts/asic/reliability.py check-pending`은 pending golden에 남은 이 142개를 `moved`로 센다. 21개 규칙이 `drc_cases_pending.py`의 `MOVED_RULES`에 있고 `drc-rules.json`에서 verified이며, pending 정의가 없고, 이 파일에 같은 `case_sha256`·규칙·Calibre 판정이 있어야 한다. 하나라도 어긋나면 실패다.
- C1a의 같은 계획 묶음에 있던 `2.ACT.E4`·`2.ACT.E5`(PWELL 둘러싸기, 기판 PWELL이 `EXTENT`까지)는 옮기지 않았다. 기판 범위(`EXTENT`) 확인이 필요한 묶음 2 규칙과 같은 입력을 쓰므로 묶음 2에서 옮긴다. 그 fixture 10개는 pending golden에 그대로 남는다.

## 항목

- 형식은 원본 그대로다: `group`(모두 C1a), `gds`(Calibre가 읽은 C1a GDS 이름), `rule`, `deck`(모두 DRC), `case_sha256`, `calibre`, `target_count`, `other_rules`, `refused_reason`. C1a에서 Calibre 경고가 있던 항목은 `runtime_warnings`도 그대로 있다.
- `case_sha256`는 `drc_cases.py` fixture 정의의 해시와 142개 모두 같다. 순서도 같다.
- Calibre 판정이 정의의 기대값과 다른 fixture는 없다(고친 정의 0, `run_case_sha256` 없음).
- Calibre 판정: 위반 70, 위반 없음 72, 입력 거부 0.
- fixture마다 도형 둘레 10 µm 밖에 CHIPBOUNDARY(0층) 사각형이 있다. 그래서 기판 PWELL(`BULK = SIZE EXTENT BY 0.01`)의 경계가 시험 도형에 닿지 않는다.

| 규칙 | fixture | 규칙 | fixture |
| --- | --- | --- | --- |
| `2.ACT.W2` | 8 | `5.NSD.E` | 7 |
| `2.ACT.E1` | 6 | `5.NSD.bad1` | 7 |
| `2.ACT.bad1` | 6 | `6.PSD.E` | 7 |
| `2.ACT.bad2` | 6 | `6.PSD.bad1` | 7 |
| `2.ACT.bad3` | 6 | `7.CONT.S3` | 6 |
| `3.PL1.W2` | 7 | `7.CONT.S4` | 9 |
| `3.PL1.S1` | 5 | `7.CONT.S6` | 6 |
| `3.PL1.S2` | 6 | `7.CONT.S7` | 6 |
| `3.PL1.S3` | 7 | `7.CONT.S8` | 7 |
| `3.PL1.S4` | 8 | `7.CONT.E4` | 7 |
| `3.PL1.O` | 8 | | |

## KLayout 대조 (2026-11-28, KLayout 0.28.16)

`reliability.py check`가 PR마다 하는 대조와 같다.

```
python scripts/asic/drc_selftest.py --out 폴더
python scripts/asic/reliability.py check --selftest 폴더/selftest.json --out 결과폴더
```

- 21개 규칙 모두 `match`, fixture 142개 중 142개가 대상 규칙 발동 여부에서 Calibre와 같다. 제외 0.
- 대상 밖 규칙 발동(`other_rules`)도 142개 모두 Calibre와 같았다(KLayout 구현 규칙 범위). 이 21개 규칙은 pending에 남은 다른 fixture 385개와 이미 옮긴 fixture 677개(`other_rules`가 있는 것)에서도 Calibre와 같게 발동했다. 판정에는 쓰지 않고 기록만 한다.
- fixture마다 회전·반사된 자식 셀 판(`child-rotated`, 90° 회전 + 반사)이 하나씩 있다. 이 21개 규칙은 edge 연산을 쓰므로, 같은 fixture를 8가지 회전·반사 모두로 놓아도 판정이 같은지 KLayout에서 따로 시험한다(`tests/asic/test_drc_geometry.py`의 `OrientationTests`, 1,136회). 이것은 Calibre 대조가 아니라 KLayout 쪽 일관성 시험이다.
- 마커 수는 다를 수 있다. 판정에는 쓰지 않는다.

### deck 해석을 정한 fixture

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0134-3.PL1.O-nmos-endcap-0-flush` | `3.PL1.O` 위반, `2.ACT.E1` 위반 없음 | `ENC NGATE_W ACT`는 ACT 변 위에 놓인 게이트 변(poly 끝이 ACT 변과 같은 자리)을 재지 않는다. KLayout도 그 부분을 빼고 잰다 |
| `0044-2.ACT.W2-nmos-W-2-long-drain-100.01` | 위반 | `LENGTH (PN_ACT NOT GATE) > 100`은 게이트 폭이 아니라 source·drain 조각의 모든 변을 잰다(deck 글자 그대로) |
| `0040`·`0039` `2.ACT.W2-nmos-W-100.01`·`-100.00` | 위반 / 위반 없음 | `LENGTH > 100`은 100.00을 넣지 않는다 |
| `0100-3.PL1.W2-nmos-L-100.00` | 위반 없음 | `INT A <= 100 REGION`은 게이트 길이 100.00을 덮는다(등호 포함) |
| `0109-3.PL1.S1-gap-0.59-over-act-is-S2` | 위반 없음 | 간격 영역이 ACT와 닿으면 `NOT INTERACT A ACT`가 뺀다 |
| `0129`·`0130` `3.PL1.S4-field-poly-bar-near-transistor-act`·`gate-pad-near-tap-act` | 위반 없음 | 트랜지스터가 아닌 poly·ACT는 `POLY1_TR`·`TR_POLY1`에 들지 않는다 |
| `0135-3.PL1.O-nmos-poly-ends-inside-act` | `3.PL1.O` 위반 없음, `2.ACT.E1` 위반 | poly가 ACT 안에서 끝나면 field 조각도 겹친 변도 없어 `3.PL1.O`는 아무것도 내지 않는다. 그 poly 끝 변은 POLY1 변 위의 게이트 변이라 `NGATE_W`에 들고, ACT 변까지 0.5라 `2.ACT.E1`이 낸다. KLayout도 같다 |
| `0153`·`0160` `5.NSD.E`·`6.PSD.E` `butted-nsd-psd-on-one-act` | 위반 | 한 ACT 위에서 NSD·PSD가 맞닿으면 implant 변 안쪽 0.5 띠가 ACT와 겹친다(`EXPAND EDGE … INSIDE`) |
| `0207-7.CONT.S8-poly2-touches-poly1-elsewhere` | 위반 없음 | 맞닿기만 한 POLY2도 `POLY2 INTERACT POLY1`이라 `PL2_ONLY`에서 빠진다 |
| `0200-7.CONT.S7-no-lvsd-not-a-resistor` | 위반 없음 | LVSD가 없으면 `POLY2_RES`가 아니다 |

## 변형본·칩 대조

- 변형본 golden 두 개(`../drc-mutations-20261128/`, `../drc-mutations-20261128b/`)에도 이 21개 규칙의 Calibre 결과가 들어 있다(deck 전체 실행). `check-mutations`에서 134개 규칙 모두 한쪽만 위반 0이다(수는 SPEC 0021 묶음 3 절과 대응표 `drc-mutations` 행).
- 변형본에서 Calibre가 이 21개 규칙을 낸 것은 1차 267회, 2차 938회다(KLayout도 모두 냄). `2.ACT.W2`·`7.CONT.S6`·`7.CONT.S7`·`7.CONT.S8`은 두 golden에서 한 번도 발동하지 않았다. 이 4개 규칙의 실제 형상 근거는 "둘 다 위반 없음"뿐이고, 위반 쪽 근거는 fixture뿐이다.
- 1차 변형본 `0525-POB4-v3`(GPIO POB4 셀의 ACT를 0.2 µm 키움)에서 Calibre는 `3.PL1.W2`를 4건 냈다. 한쪽 poly 변만 닿는 게이트 끝이다. 이 결과로 `INT A <= 100 REGION`의 영역을 두 변이 서로 투영되는 부분만으로 정했다.
- 칩 GDS 네 개(`../chip-openflow-20261128/`, `../chip-v2-20261128/`와 같은 sha256)에서 KLayout 구현 규칙 134개는 모두 0건이다. 같은 GDS의 Calibre DRC는 0·0·0건, v2 seal ring 판만 1건(`1.PWL.bad1`, 아직 KLayout에 없음)이다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
