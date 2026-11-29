# SPEC 0021 DRC 미이식 규칙 묶음 1 (금속·via·PAD)

- 상태: 구현·로컬 검증. `main`(SPEC 0020 antenna 포함) 위의 `feat/drc-port-batch1`.
- 작성일: 2026-11-28.
- 관련 규약: RFC 0001 HW01~HW06, RFC 0002 DOC01~DOC04·PR01·AUTO01.

## What

키트 Calibre DRC deck의 미이식 규칙 113개 중 금속·via·PAD 규칙 17개를 KLayout으로 옮긴다. 이미 받아 둔 Calibre 판정(fixture 228개, 2026-11-28 C1b 묶음)과 실제 형상 변형본 두 golden에서 모두 Calibre와 같아 17개 모두 `verified`다.

| 규칙 | deck 줄 | 내용 |
| --- | --- | --- |
| `8.MET1.S1`·`10.MET2.S1`·`12.MET3.S1` | 908·998·1089 | 좁은 금속(폭 < 10 µm)끼리 간격 0.8·1.0·1.0 |
| `8.MET1.S2`·`10.MET2.S2`·`12.MET3.S2` | 913·1003·1094 | 넓은 금속(폭 ≥ 10 µm)과 같은 층 금속 간격 1.0·1.2·1.2 |
| `9.VIA1.E1~E4`·`11.VIA2.E1~E4` | 952~967·1042~1057 | 아래·위 금속의 좁은/넓은 부분이 via를 0.6 둘러쌈 |
| `9.VIA1.S2`·`11.VIA2.S2` | 945·1035 | 3×3 이상 via 배열 안 간격 0.8 |
| `13.PAD.P` | 1114 | PAD 사이 틈(19.99 µm씩 키워 메워지는 틈)이 있으면 위반 |

| 결과 | 수 |
| --- | --- |
| verified DRC 규칙 | 96 → 113 (ANT 12개 포함 125) |
| 미이식 DRC 규칙 | 113 → 96 |
| fixture (`drc_cases.py`) | 553 → 781 |
| pending 정의 (`drc_cases_pending*.py`) | 755 → 527 (+ moved 330) |

나머지 96개의 순서와 묶음은 저장소 밖 계획 문서에 두었다. 이 SPEC은 묶음 1만 다룬다.

2026-11-28 묶음 3(active·poly·implant·contact 21개)을 같은 방식으로 옮겼다. 기록은 아래 "묶음 3" 절에 있다. 2026-11-29 묶음 2(well·tap·poly antenna 8개)도 같은 방식으로 옮겼다. 기록은 아래 "묶음 2" 절에 있다.

## Why

ETRI 담당자는 제출 칩 레이아웃을 개략적으로 확인하지만, MyChip 제출 GDS의 DRC를 다시 돌리지는 않는다(2026-11-28 운영기관 회신). 제출본 DRC는 전부 팀 책임이다. 학교 서버의 Calibre는 언젠가 못 쓰게 되므로, 그 전에 KLayout 판정이 Calibre와 같다는 근거를 규칙마다 쌓아야 한다.

금속·via·PAD는 우리 흐름이 PR마다 새로 그리는 층이다(배선, 전원망, 칩 조립). 넓은 전원선은 `WITH WIDTH >= 10` 구분에 바로 걸린다. 지금까지 routing 검사(`drc_routing.py`)는 넓은 금속을 근사로만 나눴고, 확장 검사(`drc_audit.py`)에는 이 규칙들이 없었다. 그래서 칩 위험이 가장 큰 묶음을 먼저 옮긴다.

## How

### deck 의미 (fixture가 덮는 범위)

아래 해석은 C1b fixture 228개(사각형·T·U·L자 꼬리·홈·꼭짓점 맞닿음)와 변형본 두 golden에서 Calibre와 같다는 뜻이다. 그 밖의 형상에서도 deck과 같다는 근거는 아직 없다(아래 "Calibre로 확인하지 않은 형상").

- **`MET1UP10 = WITH WIDTH MET1 >= 10`.** WITH WIDTH는 다각형 전체가 아니라 부분을 고른다. 20 µm 판에 붙은 2 µm 꼬리는 좁은 쪽(`UN10`)이다(C1b `0014`·`0030`·`0128`에서 Calibre 확인). 넓은 부분은 열림(opening: 반 폭만큼 줄였다가 다시 키움)으로 구한다. 줄이는 양은 5 µm보다 1 dbu 작게 해서, 폭 10.00 µm는 넓은 쪽, 9.99 µm는 좁은 쪽이 된다(C1b width-10.00·9.99 fixture). `UN10`은 금속에서 `UP10`을 뺀 나머지다.
- **S1**: `UN10`의 1층 간격(기존 `space`).
- **S2**: `EXT MET1UP10 MET1 < v`. `UP10`의 모든 변에는 같은 자리에 `MET1` 변이 있다. KLayout의 기본 차폐(shielding)는 이 겹친 변 때문에 틈 건너편 변을 가려 모든 S2 fixture에서 0건이었다. Calibre EXT는 deck이 `EXCLUDE SHIELDED`를 쓰지 않으면 차폐 없이 잰다(구현자 판단, S2 위반 fixture 27개를 Calibre가 모두 낸 것으로 확인). 그래서 새 kind `separation_unshielded`로 차폐 없이 잰다. 기존 verified 규칙의 `separation`은 바꾸지 않았다. 두 층 EXT는 `MET1` 안에 들어간 `UP10` 변(넓은 판과 좁은 꼬리 사이의 경계)을 재지 않는다(C10 `0021`). 그래서 넓은 쪽 변이 통째로 금속 안에 있는 쌍은 버린다.
- **E1~E4**: 기존 `enclosure`(OVERLAP 포함)를 `UN10`·`UP10`에 쓴다. via가 넓은/좁은 경계에 걸치면 두 규칙 모두 위반이다(`0128` 등, Calibre 같음).
- **S2(via)**: `ARRAY_VIA1 = SIZE (SIZE VIA1 BY 0.8) BY 2.4 UNDEROVER`, `ARRAY1 = VIA1 AND ARRAY_VIA1`의 1층 간격. 키운 묶음이 정확히 4.8 µm이면 사라진다(`3x3-s0.40-degenerate`, Calibre 0).
- **13.PAD.P**: `PAD INTERACT ((SIZE PAD BY 19.99 OVERUNDER) NOT PAD)`. 새 kind `interacting`.

### 리뷰가 남긴 형상의 Calibre 판정 (2026-11-29, C10)

2026-11-28 리뷰는 아래 형상을 "Calibre로 확인하지 않은 형상"으로 남겼다. C10 묶음(`golden/drc-fixtures-20261128g/`, 묶음 1 규칙 31개)이 답을 주었다.

| 형상 | Calibre | KLayout |
| --- | --- | --- |
| 두 20 µm 판이 대각선으로 5×5 µm만 겹친 좁은 목(`0012`~`0015`) | 목 전체가 넓은 쪽. 목의 VIA1은 E1·E2 0건, 목 옆 0.9 µm 선은 S2 위반 | 같음(정사각형 열림이 맞음) |
| 45° 넓은 선·평행사변형, 예각 끝(`0016`~`0020`) | 단독 0건, 이웃 h 1.27만 S2 위반. ACUTE 경고와 함께 판정 | 같음(fixture 시험은 보고 모드, 흐름은 ACUTE에서 입력 오류) |
| 좁은 쪽 꼬리 안의 구멍, 넓은/좁은 경계에서 0.1 µm(`0021`) | 0건. 두 층 `EXT`는 MET1 안에 들어간 `UP10` 변(넓은/좁은 경계)을 재지 않는다 | **처음 1건(더 잡음)**. `separation_unshielded`가 넓은 쪽 변이 통째로 금속 안에 있는 쌍을 버리도록 고쳐 0건 |
| 넓은/좁은 경계에 변만 닿은 via(`0022`~`0027`) | 꼬리 쪽이면 E1만, 판 쪽이면 E2만. 0.6 µm 떨어지면 둘 다 없음 | 같음 |
| 넓은 판 꼭짓점 맞닿음, 팔각 PAD, via 배열 간격(`0005`~`0010`, `0028`~`0030`) | 가설대로 | 같음 |

놓친 쪽(Calibre 위반, KLayout 0)은 없었다. 같은 C10 GDS에 verified 규칙을 모두 돌린 대상 밖 발동도 모두 Calibre와 같다.

### 판정할 수 없는 입력은 실패 (fail closed)

- `drc_geometry.check`는 0.01 µm grid 한 칸이 2 dbu보다 작으면(dbu > 0.005 µm) `ValueError`를 낸다. 정수 dbu 크기 조절로는 10.00과 9.99를 가를 수 없기 때문이다. 이 오류는 모든 규칙의 판정을 막는다(`drc_audit.py`는 실패로 끝난다). 0.001 µm(흐름·키트)와 0.0005 µm는 그대로다.
- **datatype 0이 아닌 도형.** deck의 `LAYER MET1i 32`는 모든 datatype을 읽는다. 확장 검사는 datatype 0만 읽으므로, top 아래 deck 층 번호의 다른 datatype에 다각형이 있으면 `ValueError`다(antenna와 같은 처리, SPEC 0020 리뷰). 텍스트 라벨은 도형이 아니므로 세지 않는다. 확장 검사 전체(기존 verified 96개 포함)에 걸린다. 키트 GPIO·PAD GDS, 변형본 두 묶음 1,495개, 칩 GDS 4개에는 해당 도형이 없어 기존 판정은 바뀌지 않는다(2026-11-28 확인).
- **빈 입력.** deck이 정의한 층 번호 전체(datatype 0)에 다각형이 하나도 없으면 `ValueError`다(모든 도형이 deck 밖 층 번호에 있는 GDS). 0건을 깨끗한 배치로 읽지 않는다. 이 층 번호에는 CHIPBOUNDARY(0)·NODRC(58)·LVSD(60) 같은 표시층도 들어 있으므로, 표시층에만 도형이 있는 GDS는 오류가 아니라 판정을 받는다(모든 규칙 0건, 같은 GDS에서 Calibre도 0건으로 본다). 표시층을 빼면 층 0만 쓰는 `OFFGRID_CHIPBOUNDARY` fixture가 입력 오류가 되므로 빼지 않았다. 공정층이 하나도 없는 칩을 막는 검사는 필요하면 `drc_audit.py` 쪽에 따로 둔다.
- 맞닿기만 한 연결은 이 묶음과 관계없다. 이 묶음의 규칙은 넷 연결을 쓰지 않는다.

### 기존 방식을 그대로 따름 (SPEC 0020)

- fixture 228개를 `drc_cases_pending_c1b.py`에서 `drc_cases.py` 끝(`0553`~`0780`)으로 옮겼다. 코드는 그대로이고 이름만 `drc_cases.py` 규칙(밑줄·import 금지)에 맞췄다. `math.floor(s / math.sqrt(2) * 100)`은 같은 실수가 나오는 `int(s / 2 ** .5 * 100)`으로 바꿨다. 228개의 `case_sha256`은 Calibre가 읽은 정의와 순서까지 같다. Calibre 판정이 가설과 다른 fixture는 없었다(고친 정의 0).
- golden은 고치지 않는다. pending golden(`drc-unported-20261128/golden.json`)에서 17개 규칙의 항목 228개를 순서·내용 그대로 새 폴더 `golden/drc-fixtures-20261128c/golden.json`으로 옮겼다(`meta.moved_from_sha256`). 17개 규칙을 `MOVED_RULES`에 넣었고 `drc-rules.json`에서 verified이므로 `check-pending`은 이 228개를 `moved`로 센다.
- `drc-rules.json`: 17개 규칙 `implementation: geometry_port`, `golden_compared: true`, `fixture_definitions` 갱신.

### 변경 전

```mermaid
flowchart TD
    PEND["drc_cases_pending_c1b.py 금속·via·PAD 228개"] --> CP["check-pending: golden과 1:1만"]
    PG["golden/drc-unported-20261128 (pending)"] --> CP
    GDS["코어·칩 GDS"] --> AUD["drc_audit.py 96개 규칙"]
    CASES["drc_cases.py 553개"] --> SELF["drc_selftest → reliability.py check (verified 108)"]
    MUT["변형본 golden 2개"] --> CM["check-mutations (DRC verified 96)"]
```

### 변경 후

```mermaid
flowchart TD
    CASES["drc_cases.py 781개 · 228개 옮김"] --> SELF["drc_selftest → reliability.py check (verified 125)"]
    NG["golden/drc-fixtures-20261128c · 추가(항목 그대로 복사)"] --> SELF
    PG["golden/drc-unported-20261128 (그대로)"] --> CP["check-pending: 527 정의 + 330 moved"]
    GDS["코어·칩 GDS"] --> AUD["drc_audit.py 113개 규칙"]
    MUT["변형본 golden 2개"] --> CM["check-mutations (DRC verified 113)"]
```

```diff
  # scripts/asic/drc_geometry.py
+ if grid < 2:
+     raise ValueError('GDS dbu cannot represent the WITH WIDTH threshold: ...')
+ half = scale(10/2)-1
+ for metal in ('MET1', 'MET2', 'MET3'):
+     wide = reg[metal].sized(-half).sized(half) & reg[metal]
+     reg[metal+'UP10'], reg[metal+'UN10'] = wide, reg[metal]-wide
+ for cut in ('VIA1', 'VIA2'):
+     reg[cut+'_ARRAY'] = reg[cut] & reg[cut].sized(scale(.8)).sized(-scale(2.4)).sized(scale(2.4))
+ reg['PAD_PITCH_FILL'] = reg['PAD'].sized(scale(19.99)).sized(-scale(19.99))-reg['PAD']
+ elif kind == 'separation_unshielded':
+     errors = [regions[0].separation_check(regions[1], scale(value), False, pya.Region.Euclidian,
+                                           None, None, None, False)]   # shielded=False
+ elif kind == 'interacting':
+     errors = [regions[0].interacting(regions[1])]

  # scripts/asic/drc_ports.py
+ add('8.MET1.S1', 'space', 'MET1UN10', .8)            # 10.MET2.S1, 12.MET3.S1 같음
+ add('8.MET1.S2', 'separation_unshielded', 'MET1UP10 MET1', 1)
+ add('9.VIA1.E1', 'enclosure', 'VIA1 MET1UN10', .6)   # E2~E4, 11.VIA2.E1~E4 같음
+ add('9.VIA1.S2', 'space', 'VIA1_ARRAY', .8)          # 11.VIA2.S2 같음
+ add('13.PAD.P', 'interacting', 'PAD PAD_PITCH_FILL')
```

흐름의 단계와 순서는 그대로다. `drc_audit.py`(asic-gate의 코어·칩 감사)가 `PORTS` 전체를 실행하므로 새 규칙 17개가 자동으로 들어간다.

### 파일

| 파일 | 내용 |
| --- | --- |
| `scripts/asic/drc_geometry.py` | WITH WIDTH·via 배열·PAD 채움 유도층, kind `separation_unshielded`·`interacting`, dbu·datatype·빈 입력 거부 |
| `scripts/asic/drc_ports.py` | 17개 규칙 |
| `scripts/asic/drc_cases.py`, `drc_cases_pending.py` | fixture 228개 이동, `MOVED_RULES` |
| `verification/asic/drc-rules.json` | 17개 규칙 상태 |
| `verification/reliability/**` | `golden/drc-fixtures-20261128c/`, 대응표 DRC 행, 미검증 `drc-unported-rules`, CHECKPOINT 제출 조건 |
| `tests/asic/**` | 수 갱신, 새 golden 시험, 입력 오류 시험(dbu·datatype·텍스트·빈 입력) |

### 합격 조건과 검증

1. fixture 228개 모두 KLayout 판정 = Calibre 판정. 제외 0.
2. 변형본 두 golden(`check-mutations --kit`)에서 verified DRC 규칙 113개 모두 불일치 0.
3. 칩 GDS 네 개(오픈소스 흐름 코어·SOP28 칩, v2 칩 두 판)에서 KLayout 113개 규칙 0건. Calibre도 같은 GDS에서 0건이다(v2 seal ring 판의 Calibre 1건은 미이식 `1.PWL.bad1`).
4. `check-pending` 통과(527 정의 + 330 moved + 2 제외 = 857).
5. golden·규칙 상태·대응표를 바꾸므로 `baseline-guard`가 실패한다(기준점 PR, 도재겸 우회 머지).

### 2026-11-28 실행 결과 (로컬, KLayout 0.28.16)

| 명령 | 결과 |
| --- | --- |
| 프로토타입: pending 755개 전부에 115개 규칙(옮긴 뒤 PORTS) 실행 | 대상 규칙과 대상 밖 규칙 발동이 Calibre와 모두 같음(불일치 0, Calibre 거부 2개 제외) |
| 첫 시도 | S2 세 규칙만 27개 fixture 불일치(KLayout 0건). 원인은 차폐. `separation_unshielded`로 고친 뒤 0 |
| C10 31개(2026-11-29) | 처음 30개 일치, `0021`만 KLayout이 더 잡음. MET1 안의 `UP10` 변이 만든 쌍을 버린 뒤 31개 모두 일치(`0011` dbu 0.01은 Calibre·KLayout 모두 거부). 묶음 1의 C1b 228개도 그대로 일치 |

흐름·CI 명령의 실행 결과는 PR 본문에 적는다.

흐름 변경: 없음

## 묶음 3 — active·poly·implant·contact 규칙 (2026-11-28)

같은 방식으로 묶음 3을 옮겼다. 위 What~How는 묶음 1 기록이고, 이 절이 묶음 3 기록이다.

### What

계획한 23개 중 21개를 옮겼다. 이미 받아 둔 Calibre 판정(C1a fixture 142개)과 추가로 받은 판정(C10 fixture 33개), 변형본 두 golden에서 모두 Calibre와 같아 21개 모두 `verified`다.

| 규칙 | deck 줄 | 내용 | 구현 |
| --- | --- | --- | --- |
| `2.ACT.W2` | 540 | 트랜지스터 ACT(게이트 제외) 변 길이 > 100 금지 | 새 kind `edge_length_over` on `PN_ACT_NOT_GATE` |
| `2.ACT.E1` | 558 | 게이트의 source·drain 쪽 변에서 ACT 연장 0.85 | 새 kind `edge_enclosure` on `NGATE_W`·`PGATE_W`(edge 층) ↔ `ACT` |
| `2.ACT.bad1` | 605 | ACT는 NSD·PSD로 덮여야 함 | 기존 `uncovered` `ACT` − `PNACT` |
| `2.ACT.bad2`·`2.ACT.bad3` | 612·617 | NMOS ∧ NWELL, PMOS ∧ PWELL(기판 포함) 금지 | 기존 `overlap` |
| `3.PL1.W2` | 635 | 게이트 길이 100 초과 금지 | 새 kind `gate_length_over` |
| `3.PL1.S1` | 647 | field POLY1끼리 간격 0.6(간격 영역이 ACT와 닿지 않을 때) | 새 kind `space_region_not_interacting`(꼭짓점 맞닿음 포함) |
| `3.PL1.S2` | 653 | 게이트끼리 간격 0.6 | 기존 `space` on `NGATE`·`PGATE` |
| `3.PL1.S3`·`3.PL1.S4` | 659·664 | POLY1–ACT, 트랜지스터 POLY1–그 ACT 간격 0.5 | 새 kind `separation_outside` |
| `3.PL1.O` | 671 | POLY1 끝 연장 0.5 | 새 kind `endcap` |
| `5.NSD.E`·`6.PSD.E` | 751·784 | implant의 ACT 연장 0.5 | 새 kind `edge_band_overlap` |
| `5.NSD.bad1`·`6.PSD.bad1` | 763·796 | implant 안에 ACT(또는 cap·저항 POLY2) 필요 | 새 kind `not_interacting_strict` |
| `7.CONT.S3` | 825 | contact와 게이트 간격 0.75(NGATE·PGATE 따로) | `separation_outside` |
| `7.CONT.S4`·`S6`·`S7`·`S8` | 832~852 | contact와 field POLY1·POLY2·저항 POLY2·POLY1 간격 | `separation_outside` |
| `7.CONT.E4` | 874 | contact의 POLY2(저항 제외) 둘러싸기 0.5 | 기존 `enclosure`(OVERLAP 포함) |

| 결과 | 수 |
| --- | --- |
| verified DRC 규칙 | 124 → 145 (ANT 12개 포함 157, 묶음 4가 먼저 머지됨) |
| 미이식 DRC 규칙 | 85 → 64 |
| fixture (`drc_cases.py`) | 830 → 1,005 (C1a에서 옮긴 142 + C10 33) |
| pending 정의 (`drc_cases_pending*.py`) | 478 → 336 (+ moved 379 → 521) |

**옮기지 않은 2개.** `2.ACT.E4`(NMOS의 PWELL 둘러싸기 1.4)와 `2.ACT.E5`(P tap의 PWELL 둘러싸기 0.5)는 묶음 2로 넘겼다. 둘 다 기판을 포함한 PWELL(`PSUB = BULK NOT …`, `BULK = SIZE EXTENT BY 0.01`)의 바깥 경계까지 거리를 잰다. 그 경계가 셀 경계인지 도형 경계인지(`EXTENT`)를 Calibre로 정해야 하는 묶음 2 규칙(`1.PWL.bad1`·`2.ACT.T2`)과 같은 입력이다. fixture 10개는 pending에 그대로 있다(C10의 EXTENT fixture `0031`~`0036`도 묶음 2 몫이다). `2.ACT.bad3`(PMOS ∧ PWELL)도 같은 PWELL을 쓰지만 겹침만 보므로 `EXTENT`가 어디든 결과가 같다(모든 도형은 EXTENT 안에 있다). 그래서 옮겼다. 넷 연결이 필요한 규칙은 이 묶음에 없다.

### How

deck 식을 유도층(`drc_geometry.py`)과 규칙 표(`drc_ports.py`)로 옮겼다. 기존 verified 규칙의 kind와 유도층은 바꾸지 않았고, 새 유도층(`GATE`·`NGATE`·`PGATE`·`PNACT`·`POLY1_FIELD`·`POLY1_TR`·`TR_POLY1`·`ACT_ON_CONT`·`PPRES`·`POLY2_RES`·`CONT_ON_PL2_ONLY`·`CONT_NOT_PL1_PL2`·`POLY2_NOT_RES`·`NSD_HOLDER`·`PSD_HOLDER` 등)과 새 kind만 더했다.

- **edge 연산은 KLayout `Edges`로 옮겼다.**
  - `COINCIDENT EDGE`: `Edges & Edges`. KLayout의 edge AND는 방향과 관계없이 같은 선 위의 겹친 부분을 남긴다. deck의 `COIN EDGE`(안·밖 구분 없음)와 같다(C10 `0056`: 바깥에서 ACT 변에 맞닿은 poly 팔, Calibre 위반).
  - `INSIDE EDGE`: `Edges.inside_part(Region)`. 경계 위 변은 들지 않는다.
  - `EXPAND EDGE … INSIDE BY v`: `Edges.extended_in(v)`. 병합한 implant의 변마다 안쪽 사각형을 만든다. 오목 꼭짓점에 모서리 정사각형이 생기지 않는다. Calibre도 채우지 않는다(C10 `0053`~`0055`, 0건). deck에 `CORNER FILL`이 없어 생기는 deck 자체의 빈틈이다.
  - `LENGTH > v`: `Edges.with_length(v + 1 dbu, 없음)`. 45° 변은 유클리드 길이(C10 `0061`·`0062`, 99.999·100.0132, Calibre와 같음).
  - `ENC 엣지층 ACT`: `Edges.inside_check`. ACT 변 위에 놓인 게이트 변(poly 끝이 ACT 변과 같은 자리)은 재지 않는다(C1a `0134`). 거리 0인 쌍(ACT 변과 만나거나 같은 직선 위에서 끝점이 닿는 변)도 재지 않는다. ABUT이 없는 ENC는 맞닿은 변을 재지 않는다(C10 `0089`, `0094`, 둘 다 0건).
- **INTERACT는 꼭짓점 맞닿음을 빼고 본다.** Calibre `INTERACT`는 넓이나 길이 있는 변을 공유할 때만 닿은 것으로 본다. 꼭짓점 하나만 닿은 경우는 떨어진 것이다(C10 `0065`~`0067`, `0096`, `0098`, 모두 Calibre 위반). 변이 맞닿은 경우는 닿은 것이다(C1a `0207`). KLayout `interacting`은 꼭짓점도 닿은 것으로 보므로, 이 묶음의 INTERACT 선택(`POLY1_TR`·`TR_POLY1`·`ACT_ON_CONT`·`POLY2_RES`·`PL2_ONLY`·`CONT_ON_PL2_ONLY`·`CONT_NOT_PL1_PL2`)과 `5.NSD.bad1`·`6.PSD.bad1`·`3.PL1.S1`의 `NOT INTERACT`는 `interacting_strict`(겹침 또는 길이 ≥ 1 dbu의 공유 변)를 쓴다. 기존 verified 규칙의 유도층(`NMOS`·`PMOS`·`POLY1_ON_ACT`·`NTAP`·`PTAP` 등)은 바꾸지 않았다(아래 한계).
- **두 층 간격(`separation_outside`).** 묶음 1과 같은 판단으로 차폐 없이 잰다(구현자 판단). 다만 다른 층 안에 통째로 들어간 변은 재지 않는다. `INSIDE ALSO`가 없는 Calibre EXT는 그 변을 재지 않는다(C10 `0063`: ACT A 안에서 끝난 poly 끝과 0.3 떨어진 ACT B, `0064`: contact 안에서 끝난 field poly, 둘 다 0건). `7.CONT.S3`은 deck대로 `NGATE`와 `PGATE`를 따로 잰다. 둘을 합치면 맞닿은 N/P 게이트의 안쪽 변이 사라진다(C10 `0088`, Calibre 1건, 리뷰 M-1).
- **SINGULAR 영역.** `3.PL1.S1`은 `EXT POLY1 < 0.6 ABUT < 90 SINGULAR REGION`의 영역을 ACT와 닿는지 본다. 두 POLY1이 꼭짓점 하나로 닿으면 변 쌍의 넓이가 0이고, `EdgePairs.polygons()`는 넓이 0 다각형을 버린다. 그래서 넓이 0 쌍은 따로 남겨, ACT와 겹치거나 변을 공유하지 않으면 위반으로 센다(C10 `0087`, Calibre 2건, 리뷰 I-1). 다른 간격 규칙은 변 쌍을 그대로 세므로 꼭짓점 맞닿음을 이미 잡는다(`3.PL1.S3` 꼭짓점 맞닿음 2건, KLayout으로 확인).
- **`3.PL1.W2`(`INT A <= 100 REGION`).** 하나의 단순한 해석으로는 모든 Calibre 판정과 맞지 않아, 두 종류 영역의 합을 B로 한다(구현자 판단). A는 `POLY1 INSIDE EDGE ACT`다.
  - A 변 쌍 전부의 투영 영역(두 변이 서로 투영되는 부분). 한쪽 변만 닿는 게이트 끝은 남는다(변형본 `0525-POB4-v3`, Calibre 4건). 다른 finger의 변과 이룬 쌍이 홈 파인 게이트의 띠를 덮는다(변형본 `0008-AND2X2-v2`, Calibre 0건).
  - POLY1 ∧ ACT 다각형 하나 안의 변 쌍(유클리드, 차폐)을 A 위 부분으로 잘라 만든 사각형. ㄱ자 게이트의 꺾인 모서리와 45° 게이트의 끝을 덮는다(C10 `0058`·`0092`·`0095` 0건, `0059`·`0060` 길이 99.999 없음·100.0132 위반).
  - 둘 중 하나만 쓰면 위 변형본이나 C10 중 하나와 달랐다. 처음 구현(순서 바꾸기 최적화)은 리뷰 I-2에서, 투영만 쓴 계산은 C10에서, 다각형 안 사각형만 쓴 계산은 변형본 `0008-AND2X2-v2`에서 Calibre와 달라 버렸다. 키트 변형본 1,211개 전체의 `3.PL1.W2` 판정은 합 모형에서 Calibre와 모두 같다. 키트 GPIO 0.1~0.2초, SOP28 칩 확장 검사 전체 30~45초다.
- **회전·반사.** fixture마다 회전+반사된 자식 셀 판이 하나 있다. 그와 별도로 C1a·C10 fixture 175개를 8가지 회전·반사 모두로 놓아 판정이 같은지 시험한다(`OrientationTests`, C1a 142개와 C10 33개 × 8 = 1,400회 모두 같음). Calibre 대조가 아니라 KLayout edge 연산의 방향 일관성 시험이다.
- fixture 142개를 `drc_cases_pending_c1a.py`에서 `drc_cases.py`(`0830`~`0971`, 묶음 4가 먼저 머지되어 번호가 밀림)로 옮겼다. 그 파일의 도우미와 21개 규칙 절만 순서대로 옮겼고, 도우미 이름(`R`·`snap`·`mos` 등)이 위의 것을 덮지 않도록 함수 하나(`c1a_front_end`) 안에 두었다. `math.floor(v*100+1e-6)/100`은 같은 실수가 나오는 `(v*100+1e-6)//1/100`으로, lambda는 함수 이름으로 바꿨다. 142개의 `case_sha256`은 Calibre가 읽은 정의와 순서까지 같다. 고친 정의는 0이다.
- golden은 고치지 않았다. pending golden에서 21개 규칙의 항목 142개를 순서·내용 그대로 `golden/drc-fixtures-20261128d/golden.json`으로 옮겼다. 21개 규칙은 `MOVED_RULES`(기존 집합 뒤에 따로 더함)와 `drc-rules.json`에서 verified다.
- C10 fixture 33개는 pending을 거치지 않고 `drc_cases.py`(`0972`~`1004`)에 정의를 그대로 적었다. Calibre 판정은 `golden/drc-fixtures-20261128f/`에 있다. 가설과 Calibre가 다른 7개는 `fail`을 Calibre 판정으로 고치고, Calibre가 읽은 정의의 해시를 `run_case_sha256`으로 남겼다.
- 판정할 수 없는 입력은 묶음 1의 처리(dbu·datatype·빈 입력)와 묶음 4의 전역 입력 플래그(SPEC 0023)를 그대로 따른다. C10 `0092`~`0094`(45° poly)는 ACUTE라 Calibre가 경고하고 판정했다. fixture 시험은 묶음 4처럼 `flags='report'`로 규칙을 판정하고, 칩 검사(`drc.py`·`drc_audit.py`)는 입력 오류로 멈춘다. 이 묶음은 넷 연결을 쓰지 않으므로 맞닿음 연결은 해당 없다.

### Calibre로 확인하지 않은 형상 (묶음 3)

위 해석은 C1a fixture 142개, C10 fixture 33개, 변형본 두 golden에서 Calibre와 같다는 뜻이다. 다음은 아직 fixture가 없다.

| 형상 | KLayout 지금 판정 | Calibre와 다를 수 있는 점 |
| --- | --- | --- |
| 기존 유도층의 꼭짓점 INTERACT: `NMOS`·`PMOS`(`2.ACT.bad2`·`bad3`), `POLY1_ON_ACT`(`3.PL1.O`), `PN_TR`, `POLY1_ON_CONT`(`7.CONT.S7`, 묶음 1 유도층), 그리고 묶음 1 규칙만 쓰는 `POLY2_ON_CONT`·`NTAP`·`PTAP`(`NTAP`·`PTAP`는 `NOT INTERACT`라 놓침 쪽일 수 있음, 재리뷰 m-2) | KLayout `interacting`(꼭짓점도 닿음)을 그대로 쓴다. 기존 verified 규칙의 판정을 바꾸지 않으려고 고치지 않았다 | Calibre는 꼭짓점만 닿으면 떨어진 것으로 본다(C10). POLY1이 ACT에 꼭짓점만 닿는 형상에서 KLayout이 트랜지스터로 보고 더 잡을 수 있다. POLY1에 꼭짓점만 닿은 contact도 `7.CONT.S7`에서 POLY2 저항까지 잰다(더 잡는 쪽) |
| 45° 변과 수직 변이 마주 보고 수직 변 일부가 ACT 변 위인 게이트(리뷰 I-2 반례) | 두 영역 어느 것도 덮지 않는 모서리 (20.41,26.51)-(31.07,32.21)이 남아 위반 | 꺾인 변 쌍의 영역 모양. 회귀 시험 값은 KLayout 모형의 값이다 |
| 두 영역의 합 모형 자체 (`3.PL1.W2`) | 투영 영역 ∪ 다각형 안 사각형 | Calibre `INT … REGION`의 실제 영역은 모른다. 지금 근거(C1a fixture 7개·C10 5개·변형본 1,211개)와 모두 맞는 가장 단순한 모형일 뿐이다. 홈 파인 45° 게이트처럼 두 영역이 갈리는 형상이 더 나오면 다시 정해야 한다 |
| 일부만 ACT 변 위에 놓인 게이트 변, ACT 모서리에서 꺾인 게이트 (`2.ACT.E1`, 계획 B3-1) | ACT 변 위 부분과 거리 0인 쌍을 빼고 잰다 | C10 `0050`·`0051`·`0089`~`0091`에서는 같다. 꺾인 게이트는 아직 없다 |
| 다른 층 안에 일부만 들어간 변 (두 층 간격) | 변 쌍으로 잡힌 조각을 본다. 그 조각이 통째로 다른 층 안이면 재지 않는다(원래 변이 일부만 들어갔어도). 조각이 다른 층 변을 넘으면 잰다. 예: ACT A 왼쪽 변을 넘어 들어간 field poly 윗변과 그 위 0.4의 ACT B는 B가 A 안쪽 부분에만 마주 보면 `3.PL1.S3` 0, A 변을 넘어 마주 보면 1(재리뷰 m-1) | Calibre가 변을 안·밖 조각으로 나눠 재면 지금 코드가 맞다. 나누지 않고 원래 변으로 재면 앞의 경우를 KLayout이 놓친다 |
| 두 층의 꼭짓점 맞닿음 (`3.PL1.S3` 등 SINGULAR) | 위반(변 쌍을 셈) | Calibre도 내는지(한 층 SINGULAR는 C10 `0087`에서 같음) |

### 합격 조건과 검증 (묶음 3)

1. fixture 175개(C1a 142 + C10 33) 모두 KLayout 판정 = Calibre 판정. 제외 0.
2. 변형본 두 golden(`check-mutations --kit`)에서 verified DRC 규칙 145개 모두 불일치 0.
3. 칩 GDS(v2 두 판, 28-pad 코어·칩, 17-pad 코어·칩)에서 KLayout 145개 규칙 0건(Calibre는 v2 seal ring 판만 미이식 `1.PWL.bad1` 1건).
4. `check-pending` 통과(336 정의 + 521 moved = 857, 정의 중 2개는 Calibre 거부 제외).
5. 기준점 PR이라 `baseline-guard`가 실패한다(SPEC 0019의 기준점 PR 우회 머지 대상).

### 실행 결과 (묶음 3, 2026-11-28~29, 로컬, KLayout 0.28.16)

| 명령 | 결과 |
| --- | --- |
| 첫 대조에서 고친 것 | `2.ACT.W2` `with_length` 세 번째 인자(위반 fixture 4개가 0건이던 것), `2.ACT.E1` ACT 변 위 게이트 변 제외(C1a `0134`), `3.PL1.W2` 변형본 `0525-POB4-v3`(Calibre만 4건) |
| 리뷰 뒤 고친 것 | `3.PL1.S1` 꼭짓점 맞닿음 유지(I-1), `3.PL1.W2` 최적화 제거(I-2), `7.CONT.S3` NGATE·PGATE 따로(M-1). 회귀 시험 `Batch3ReviewTests` |
| C10 대조(묶음 3 대상 33개) | 처음 21개 일치 → 고친 뒤 33개 모두 일치. 고친 것은 꼭짓점 INTERACT(`0065`~`0067`·`0096`·`0098`), 다른 층 안의 변(`0063`·`0064`), ENC 거리 0 쌍(`0051`·`0089`·`0094`), SINGULAR(`0087`), 따로 재기(`0088`), 꺾인·45° 게이트(`0058`·`0092`·`0095`). 대상 밖 발동도 C10 DRC fixture 104개에서 Calibre와 같음 |
| 기존 fixture 영향 | C10 대조로 바꾼 의미가 기존 fixture를 바꾸지 않음: 이미 옮긴 fixture 901개에서 21개 규칙의 발동이 Calibre `other_rules`와 모두 같음(golden 없음 103개는 ANT 등) |
| 8가지 회전·반사 (`OrientationTests`) | 175 × 8 = 1,400회 모두 fixture의 Calibre 판정과 같음 |
| `reliability.py check` (새 clone `2405749`) | verified 157개(DRC 145 + ANT 12) 모두 match, fixture 1,003 일치 · 2 제외 |
| `check-pending` | 857 = 336 정의 + 521 moved, 정의 중 2개 제외, 통과 |
| `check-mutations --kit --core-gds --jobs 3` (새 clone `2405749`, 한 번) | 1차 609 × 145 = 88,305 판정(둘 다 909 · 둘 다 없음 87,396 · 한쪽만 0), 2차 키트 셀 602 × 145 = 87,290(952 · 86,338 · 0), 코어 창 포함 798 × 145 = 115,710(3,105 · 112,605 · 0). 779초 |
| 변형본에서 21개 규칙의 발동 | 1차 267회·2차 938회, 모두 Calibre와 같음. `2.ACT.W2`·`7.CONT.S6`·`S7`·`S8`은 두 golden 어디서도 Calibre가 내지 않아 위반 쪽 근거는 fixture뿐 |
| 칩 GDS | v2 `521a5010…`·v2 seal ring `be472028…`·28-pad 코어 `fa6ab910…`·SOP28 `967bcad6…`, gate가 만든 17-pad 코어·SOP28 칩 `181d5a48…` 모두 145개 규칙 0건 |
| `run_asic.py --target chip --gate` (새 clone `2405749`) | 종료 0, 167초. unsupported는 허용 5개뿐. antenna 코어·칩 0 |
| 실행 시간(같은 기계, CPU 공유) | 확장 검사 코어 5초, SOP28 칩 22~26초 |

흐름 변경: 없음

## 묶음 2 — well·tap·poly antenna 규칙 (2026-11-29)

같은 방식으로 묶음 2를 옮겼다. 위 What~How는 묶음 1, 앞 절은 묶음 3 기록이고, 이 절이 묶음 2 기록이다.

### What

17-pad 칩에서 "위반 가능"(SPEC 0025)으로 남은 미이식 규칙 10개 중 8개를 옮겼다. 이미 받아 둔 Calibre 판정(C1a fixture 56개, C10 fixture 11개)과 모두 같아 8개 모두 `verified`다.

| 규칙 | deck 줄 | 내용 | 구현 |
| --- | --- | --- | --- |
| `1.NWL.S.1` | 491 | 같은 전위 NWELL 간격 1.25 | 새 kind `nwell_space_same_net`: 넷마다 NWELL 묶음의 간격 + 한 다각형 안 홈(notch) |
| `1.NWL.S.2` | 496 | 다른 전위 NWELL 간격 4, NWELL 저항(`RESNW`) 간격 4 | 새 kind `nwell_space_other_net`: 넷이 다른 NWELL끼리 간격 + `RESNW` 1층 간격 |
| `1.NWL.bad2` | 513 | NWELL 안 P+ tap 금지(BJT·DIODE 제외) | 기존 `overlap` NWELL ∧ (poly와 닿지 않은 PACT − BJT − DIODE) |
| `1.PWL.bad1` | 518 | PWELL(기판 포함) 조각마다 contact 있는 P+ tap | 새 kind `not_interacting_apart` |
| `1.PWL.bad2` | 525 | PWELL 안 N+ tap 금지 | 기존 `overlap` (PWELL − BJT − DIODE) ∧ (poly와 닿지 않은 NACT) |
| `2.ACT.E4` | 574 | NMOS의 PWELL 둘러싸기 1.4 | 새 kind `enclosure_overlapping`(OVERLAP 포함, PWELL과 겹치는 `NMOS_DECK`만) ↔ `PWELL` |
| `2.ACT.E5` | 579 | P tap의 PWELL 둘러싸기 0.5 | 같은 kind, `PTAP_DECK` ↔ `PWELL` |
| `3.PL1.ANT` | 679 | 게이트 넷의 PAREA/PGATE, NAREA/NGATE 넓이 비 > 200 | 새 kind `net_area_ratio` |

| 결과 | 수 |
| --- | --- |
| verified DRC 규칙 | 145 → 153 (ANT 12개 포함 165) |
| 미이식 DRC 규칙 | 64 → 56 |
| fixture (`drc_cases.py`) | 1,070 → 1,137 (C1a에서 옮긴 56 + C10에서 옮긴 11) |
| pending 정의 (`drc_cases_pending*.py`) | 370 → 303 (+ moved 521 → 588) |
| 17-pad 칩·코어의 위반 가능 미이식 규칙(SPEC 0025) | 10 → 2 (`2.ACT.T1`·`T2`) |

**옮기지 않은 2개.** `2.ACT.T1`·`2.ACT.T2`(MOS source·drain에서 같은 well의 tap까지 60 µm)는 미이식으로 남긴다. deck은 `SIZE TAP BY 2.0/29.0/29.0 INSIDE OF WELL STEP 0.3 TRUNCATE 0.3 BEVEL 4`로 tap을 well 안에서만 0.3 µm씩 키운다. KLayout에는 같은 연산이 없어 "0.3 µm씩 키우고 well로 자르기"를 되풀이해야 한다. 그런데 한 단계를 어떤 모양으로 키우는지(`TRUNCATE`·`BEVEL`의 뜻)를 지금 Calibre 판정이 가르지 못한다.

- 2026-11-28 fixture 26개(C1a 18·C10 8, 꺾인 well 6개 포함)는 팔각(모서리를 0.3에서 자름)·16각·원 세 모양 모두에서 Calibre와 같다. 정사각형만 C10 `0046`(대각선 L∞ 45 µm, Calibre 위반)에서 틀린다.
- 세 모양은 축·대각선이 아닌 방향에서 다르다. 22.5° 방향에서 팔각은 64.94 µm까지 덮고, 16각·원은 60 µm까지만 덮는다(최대 약 8%). 팔각을 고르면 Calibre가 원일 때 위반을 놓친다.
- 그래서 가르는 도형 묶음 C15(22.5°·11.25°·45° 거리 문턱, 꺾인 well 문턱)를 저장소 밖에 준비했다. 서버에서 돌리지 않았다.
- 참고(Calibre 근거 아님): 팔각 모형으로 17-pad 칩·코어(C13)는 0건이고, 60 µm를 39 µm로 줄여도 0건이다. 모양 차이(8% 이내)가 이 칩의 판정을 바꾸지는 않는다. 팔각 모형은 칩에서 약 10~13초가 더 든다.

### How

deck 식을 유도층(`drc_geometry.py`)과 규칙 표(`drc_ports.py`)로 옮겼다. 기존 verified 규칙의 kind와 유도층은 바꾸지 않았다. 바꾼 공통 부분은 기판 범위(`EXTENT`) 하나다(아래).

- **`2.ACT.E4`·`E5`는 PWELL과 겹치는 안쪽 도형만 잰다(`enclosure_overlapping`).** deck `Enc_check NMOS PWELL`·`Enc_check PTAP PWELL`의 Calibre `ENC`는 PWELL 밖에 통째로 있는 도형을 재지 않는다. 기존 `enclosure` kind(KLayout `enclosing_check`)는 그런 도형의 변도 그 너머 PWELL 변과 짝짓는다. 1차 변형본 `0054-CLKBUFX4-v3`(POLY1을 0.8 µm 올림)에서 N+ tap 줄이 NMOS가 되어 NWELL 안에 통째로 들었고, NWELL이 도형 범위의 세 변까지 닿아 기판 PWELL이 그 둘레에 0.01 µm 띠로 남았다. 기존 kind는 NMOS 왼쪽 변과 띠의 바깥 변을 짝지어 `2.ACT.E4` 1건(0.52 < 1.4)을 냈고, Calibre는 `2.ACT.bad2`만 내고 `E4`는 0건이었다. 그래서 두 규칙만 새 kind로 옮겼다. 일부만 PWELL에 걸친 도형은 그대로 OVERLAP으로 위반이다(C1a `0056`). 기존 `enclosure`를 쓰는 verified 규칙(CONT·VIA 등)은 바꾸지 않았다. 회귀 시험은 `Batch2Tests.test_nmos_wholly_outside_pwell_is_not_measured`(이 변형본을 줄인 도형)다.

- **기판 범위(`BULK = SIZE EXTENT BY 0.01`).** 지금까지는 `top.bbox()`(모든 층과 텍스트 라벨)로 근사했다. Calibre `EXTENT`는 Calibre가 읽는 층(`DRAWN_LAYERS`, deck 층 중 FVTN을 뺀 것)의 다각형 범위다. 선언하지 않은 63층(C10 `0033`)과 선언만 하고 쓰지 않는 42층(`0034`)의 먼 상자는 넣지 않는다(둘 다 Calibre `2.ACT.E4` 위반, 예전 근사는 0건). CHIPBOUNDARY(0층) 틀은 넣는다(`0032`·`0036`). 텍스트 라벨은 넣지 않는데, 이것은 Calibre 근거가 없는 가정이다. C10 근거는 63·42층 다각형과 CHIPBOUNDARY뿐이고, "먼 텍스트는 범위를 넓히지 않는다"는 KLayout 시험(`extent-far-label`)만 있다. 틀렸다면 KLayout 기판이 Calibre보다 작아져 `2.ACT.E4`·`E5`를 더 내는 쪽이다(놓침은 격자 밖 텍스트가 `OFFGRID_PWELL`을 내는 경우뿐). 다음 기준점 묶음에 "읽는 층의 먼 텍스트", "계층 셀만 먼 곳에 있음"을 넣는다. 읽는 층에 다각형이 하나도 없으면 Calibre는 원점의 1×1 µm 상자를 쓴다(첫 golden `0168-OFFGRID_FVTN-…`: FVTN 상자 하나뿐인 GDS에서 `1.PWL.bad1` 마커가 −0.01..1.01). KLayout도 그대로 따른다.
  - 기존 verified 규칙 중 기판 PWELL을 쓰는 것은 `2.ACT.bad3`(겹침만 봄)와 `OFFGRID_PWELL`이다. Calibre golden이 있는 DRC fixture 1,009개에서 판정이 바뀐 것은 없다.
- **INTERACT는 묶음 3처럼 꼭짓점 맞닿음을 빼고 본다**(`interacting_strict`, C10 근거). 그래서 deck의 `NMOS`·`PTAP`·`NTAP`·`PAREA`·`NAREA`·`SD_ACT`를 이 묶음에서 새로 만든다(`NMOS_DECK`·`PTAP_DECK`·`NTAP_DECK` 등). 기존 verified 규칙의 `NMOS`·`PTAP`·`NTAP`(KLayout `interacting`)는 그대로다.
- **`1.PWL.bad1`은 PWELL 조각마다 판정한다.** KLayout 병합은 꼭짓점 하나로 닿은 두 조각을 한 다각형으로, Calibre는 두 다각형으로 본다(C10 `0116`, MET1). 그런 조각이 있으면 어느 조각에 tap이 있는지가 달라질 수 있다. 근거가 없으므로 입력 오류로 둔다(`not_interacting_apart`).
- **NWELL 전위(`1.NWL.S.1`·`S.2`).** deck의 `CONNECT`(425~437행)로 넷을 만들고, `SCONNECT NTAP NWELL BY CONT`로 NWELL에 tap의 넷을 준다.
  - 넷 연결은 antenna 이식(SPEC 0020)의 코드를 그대로 쓴다. `drc_antenna.py`의 맞닿음 검사를 `touch_links()`로 떼어 냈고(antenna 동작은 같음), `_Nets`로 넷을 만든다. 겹치면 잇고, MET1에 맞닿기만 한 CONT는 잇지 않는다(C10 `0109`~`0112`, 이 묶음의 `0047`~`0049`). 그 밖의 `BY` 쌍(CONT–NTAP·NISD·PAREA 등, VIA–금속)의 맞닿음과 `CONNECT a b`의 꼭짓점 맞닿음은 근거가 없어 입력 오류다.
  - `CONNECT ESD_GATE ESD_ACT`는 두 층끼리만 잇고 금속·tap과는 잇지 않으므로 NWELL 전위와 게이트 넷에 영향이 없다. 넣지 않았다.
  - NWELL 다각형의 넷 = 그 안에서 CONT가 겹친 NTAP의 넷. tap이 없는 NWELL은 저마다 다른 넷이다(C1a `0005`·`0012`). 한 NWELL이 넷이 다른 contact tap을 둘 이상 가지면 `SCONNECT`가 어느 넷을 주는지 근거가 없어 입력 오류다. 꼭짓점으로만 닿은 NWELL 조각도 입력 오류다.
  - `S.1`은 같은 넷 NWELL끼리(다각형 사이)와 한 다각형의 홈을, `S.2`는 넷이 다른 NWELL끼리를 잰다. 두 층 EXT처럼 차폐하지 않는다.
  - 서로 다른 NWELL 다각형이 4 µm 안에 하나도 없으면 넷을 만들지 않는다(`S.1`은 홈만, `S.2`는 `RESNW`만 남음).
- **`3.PL1.ANT`(`NET AREA RATIO PAREA PGATE > 200`, NAREA/NGATE도 같음).** 같은 넷에서 PAREA 넓이 합 / PGATE 넓이 합을 배정밀도로 계산해 `>`로 비교한다(ratio 200.00 Calibre 없음, 200.01 위반). PAREA와 NAREA는 다른 층이라 같은 poly여도 따로 잰다. MET1로 이은 두 번째 게이트는 넷의 게이트 넓이에 더해진다(C1a `0146`, Calibre 없음).
  - 게이트는 자기 poly 다각형 하나에만 이어지므로 넷의 비는 그 넷 poly 다각형들의 비 중 가장 큰 것을 넘지 못한다. poly 다각형 하나의 비가 199를 넘는 것이 없으면 넷을 만들지 않는다. 칩과 코어는 이 경우라 넷 추출 없이 끝난다.
- fixture 56개를 `drc_cases_pending_c1a.py`에서 `drc_cases.py`(`1070`~`1125`, 함수 `c1a_wells`)로 옮겼다. 그 파일의 도우미와 7개 규칙 절만 순서대로 옮겼다(`math.floor(v*100+1e-6)/100`은 같은 실수가 나오는 `(v*100+1e-6)//1/100`). C10 11개는 생성기 출력 dict를 그대로 적었다(`1126`~`1136`). 67개의 `case_sha256`은 Calibre가 읽은 정의와 순서까지 같다. 고친 정의는 0이다.
- golden은 고치지 않았다. pending golden 두 개에서 8개 규칙의 항목을 순서·내용 그대로 `golden/drc-fixtures-20261128h/`(C1a 56)와 `golden/drc-fixtures-20261128i/`(C10 11)로 옮겼다. 8개 규칙은 `MOVED_RULES`와 `drc-rules.json`에서 verified다.
- **변형본의 빈 최상위 셀.** 도형을 모두 지운 변형본 7개(1차 `0250-CONT-v5`·`0564`·`0565`·`0566`·`0568-VIA2`, 2차 `0348`·`0350-CONT`)에서 Calibre는 모두 `1.PWL.bad1` 하나만 낸다(읽는 층에 다각형이 없으면 EXTENT가 원점 1 µm 상자). KLayout은 빈 셀을 판정하지 않고 실패한다. `check-mutations`는 빈 셀에서 Calibre가 verified 규칙을 내면 불일치로 보는데, 이 규칙만 낸 경우는 제외로 둔다(`reliability.py`의 `EMPTY_LAYOUT_FIRES`). 이 예외가 없으면 7개 모두 불일치다. 다른 verified 규칙을 내면 여전히 불일치다. 다각형이 0개인 변형본에만 적용되며 칩 경로(`drc.py`·`drc_audit.py`)는 이 함수를 쓰지 않는다.
- 입력 검사는 묶음 1·4의 처리(dbu·datatype·빈 입력·전역 플래그)를 그대로 따른다.

### 판정할 수 없는 입력 (묶음 2, 입력 오류)

| 입력 | 규칙 | 이유 |
| --- | --- | --- |
| 꼭짓점 하나로만 닿은 NWELL 조각 | `1.NWL.S.1`·`S.2` | Calibre가 두 다각형·두 넷으로 보는지 근거 없음 |
| 꼭짓점 하나로만 닿은 PWELL 조각 | `1.PWL.bad1` | 조각마다 tap이 필요한지 근거 없음 |
| 넷이 다른 contact tap을 둘 이상 가진 NWELL | `1.NWL.S.1`·`S.2` | `SCONNECT`가 어느 넷을 주는지 근거 없음. 대표 사례는 양 끝 tap의 넷이 다른 NWELL 저항(`RESNW`)이다. deck이 예상한 정상 소자지만 4 µm 안에 다른 NWELL이 있으면 넷을 만들게 되어 입력 오류로 끝난다(혼자 있으면 판정함). 놓침은 아니고 한계다. C15 B4의 Calibre 판정이 오면 해제를 검토한다 |
| CONT가 NTAP·PTAP·NISD·PISD·PAREA·NAREA에, VIA가 금속에 맞닿기만 함 | `1.NWL.S.*`·`3.PL1.ANT`(넷을 만들 때만) | `CONNECT … BY` 맞닿음의 근거는 CONT–MET1뿐(SPEC 0020) |
| source·drain 조각이 게이트에 꼭짓점으로만 닿음 | 같음 | `NISD = … TOUCH NGATE`의 꼭짓점 처리 근거 없음 |

넷을 만들지 않는 경우(4 µm 안 NWELL 쌍 없음, 비 199 넘는 poly 없음)에는 아래 세 줄을 검사하지 않는다. 그 경우 판정이 넷에 기대지 않기 때문이다. 칩·코어 GDS 6개에는 위 입력이 없다.

### Calibre로 확인하지 않은 형상 (묶음 2)

위 해석은 C1a fixture 56개, C10 fixture 11개에서 Calibre와 같다는 뜻이다. 다음은 아직 fixture가 없다. C15 묶음에 넣었다.

| 형상 | KLayout 지금 판정 | Calibre와 다를 수 있는 점 |
| --- | --- | --- |
| 위 입력 오류 표 다섯 줄 | 입력 오류(게이트 실패) | 판정이 아니라 거부. 놓침 쪽은 아니다 |
| poly 하나가 PMOS·NMOS 게이트를 함께 지남 | PAREA/PGATE, NAREA/NGATE를 따로 잼 | deck 글자 그대로의 해석. fixture 없음 |
| 게이트 없는 poly가 게이트 poly에 꼭짓점으로만 닿음 | 다른 poly(넓이에 넣지 않음) | C10 `0116`(MET1)과 같은 처리. poly는 fixture 없음 |
| `2.ACT.E4`·`E5`의 PWELL이 NWELL·기판 경계 밖으로 나간 NMOS·tap | `enclosure_overlapping`의 OVERLAP으로 위반(C1a `0056` 같음) | NWELL 안에 통째로 든 NMOS는 `E4`가 재지 않고 `2.ACT.bad2`가 냄. 근거는 fixture가 아니라 1차 변형본 `0054-CLKBUFX4-v3` 하나(Calibre `bad2` 1, `E4` 0) |
| `1.NWL.S.2`의 `ABUT>0<90` | 두 NWELL은 닿지 않으므로(입력 오류) 해당 없음 | — |

### 합격 조건과 검증 (묶음 2)

1. fixture 67개(C1a 56 + C10 11) 모두 KLayout 판정 = Calibre 판정. 제외 0.
2. 8개 규칙의 대상 밖 발동이 Calibre golden이 있는 DRC fixture 전부와 pending fixture에서 Calibre와 같다(기록).
3. 칩 GDS(17-pad·28-pad 코어·칩, v2 두 판)에서 KLayout 153개 규칙 결과가 Calibre DRC와 같다(v2 seal ring 판만 `1.PWL.bad1` 1건, 양쪽 같음).
4. `check-pending` 통과(303 정의 + 588 moved = 891, 정의 중 4개는 Calibre 거부 제외).
5. 변형본 두 golden(`check-mutations --kit`, 2차는 `--core-gds`로 코어 창까지)에서 verified DRC 규칙 153개 모두 불일치 0. 리뷰 전에는 돌리지 않았고, 리뷰 대조에서 `2.ACT.E4` 1건(1차 `0054-CLKBUFX4-v3`)이 KLayout만 위반이라 고친 뒤 끝까지 돌렸다(아래).
6. 기준점 PR이라 `baseline-guard`가 실패한다(SPEC 0019의 기준점 PR 우회 머지 대상).

### 미검증 가정 — E4·E5 후속 대조 (PR #32 재검토 I1)

`enclosure_overlapping`은 PWELL과 면적으로 겹치는 NMOS·P tap만 둘러싸기 검사에 넣는다. 근거는 위 변형본 `0054-CLKBUFX4-v3`와 C1a `0056`이며, 다음 형상까지 Calibre와 같다고 확인한 것은 아니다.

- PWELL에 변이나 꼭짓점만 닿은 NMOS·P tap.
- PWELL에 일부만 걸친 NMOS·P tap의 여러 방향과 경계 모양(C1a `0056` 이외).
- HNWELL·DNWELL·DWELL 안의 NMOS·P tap.

다음 Calibre 묶음 C16의 후보로 남긴다. 같은 묶음에서 T1·T2의 꺾인 well 모서리 뒤 거리 문턱, C15 `0021`의 꼭짓점 poly, antenna의 `BY` 쌍별 변·꼭짓점 맞닿음도 대조할 예정이다. 이 목록은 계획이며 입력 묶음 작성이나 상용 실행 완료를 뜻하지 않는다.

### 실행 결과 (묶음 2, 2026-11-29, 로컬, KLayout 0.28.16)

| 명령 | 결과 |
| --- | --- |
| 첫 대조(pending 67개, 대상 8개 규칙) | 67개 모두 대상 규칙 일치, 8개 규칙끼리의 대상 밖 발동도 일치 |
| pending 전체 370개 × 구현 규칙 153개 | 대상 밖 발동 모두 Calibre와 같음. 4개는 Calibre 입력 거부(자기 교차)이고 KLayout도 입력 오류 |
| 8개 규칙 × Calibre golden이 있는 DRC fixture 1,009개 | 처음 1개 다름: 첫 golden `0168`(FVTN 상자만)에서 Calibre만 `1.PWL.bad1`. 읽는 층이 비면 원점 1 µm 상자로 고친 뒤 0개 |
| 예전 기판 근사(`top bbox`)로 같은 대조 | C10 `0033`·`0034`에서 `2.ACT.E4`를 놓침. 나머지는 같음 |
| `drc_selftest` → `reliability.py check` | fixture 1,137개 통과, verified 165개(DRC 153 + ANT 12) 모두 match |
| `check-pending` | 891 = 303 정의 + 588 moved, 정의 중 4개 Calibre 거부 제외, 통과 |
| 8가지 회전·반사(`Batch2Tests`) | 67 × 8 = 536회 모두 fixture의 Calibre 판정과 같음 |
| 칩 GDS 6개, 153개 규칙 | 17-pad 코어 `5d464abf…`·칩 `b0f6a841…`(C13), 28-pad 코어 `fa6ab910…`·칩 `967bcad6…`, v2 `521a5010…`: 0건. v2 seal ring `be472028…`: `1.PWL.bad1` 1건(Calibre도 1건) |
| 칩 GDS 6개, 넷을 억지로 만든 실행 | 맞닿음·`SCONNECT` 입력 오류 없음, `1.NWL.S.*`·`3.PL1.ANT` 0건. 넷 추출이 필요한 칩이 오면 칩 감사가 20~30초 늘어난다 |
| `drc_audit.py` 시간(C13, 같은 기계에서 main과 번갈아 두 번) | 코어 main 10.6~11.3초 / 이 브랜치 10.8~11.6초, 칩 36.1~37.6초 / 36.5~37.2초. 위반 가능 미이식 10 → 2 |
| `2.ACT.T1`·`T2` 시험 구현(저장소 밖) | fixture 26개가 팔각·32각 원 모형 모두에서 Calibre와 같음, 정사각형은 `0046` 하나 다름. C13 칩·코어 0건(60 µm를 39 µm로 줄여도 0건), 칩에서 10~13초 |
| 새 clone `1ffcfa5`(main `6dad7a5` 머지 뒤): `tests/asic` | 428 OK(7 건너뜀) |
| 같은 clone: `run_asic.py --target chip --gate` | 종료 0, 상태 incomplete. unsupported는 허용된 3개(`asic-drc`: 코어·칩 위반 가능 2개 `2.ACT.T1`·`T2`, `asic-chip-timing`, `asic-pinmap`). 칩 GDS `b0f6a841…`(C13 Calibre 칩과 같은 파일). 그 코어·칩 `drc_audit.py` 오류 마커 0(7초·26초) |
| `baseline_guard.py --base origin/main` | 종료 1, 예상 위반 17건(규칙 8개 unported → verified, 기준 파일 추가 4·수정 4, `reliability.py` 수정) |
| `tests/policy`, `check-docs` | 통과 |

리뷰(C1) 뒤 다시 확인한 것(2026-11-29, WSL 새 clone, KLayout 0.28.16, `--jobs 2`):

| 명령 | 결과 |
| --- | --- |
| `2.ACT.E4`·`E5`를 `enclosure_overlapping`으로 옮김 | 변형본 `0054-CLKBUFX4-v3`: 예전 kind `E4` 1건 → 0건(Calibre `E4` 0, `2.ACT.bad2` 1). 줄인 도형의 회귀 시험 `Batch2Tests.test_nmos_wholly_outside_pwell_is_not_measured` |
| `tests.asic.test_drc_geometry` | 27개 OK(8방향 536회 포함) |
| `drc_selftest` → `reliability.py check` | fixture 1,137 pass, verified 165개 모두 match(1,133 일치·4 제외) |
| `check-pending` | 891 = 303 + 588 moved, 4 제외, pass |
| `check-mutations` 1차 golden | 통과. 609 GDS × 153 = 93,177 판정(둘 다 위반 1,272 · 둘 다 없음 91,905 · 한쪽만 0), 제외 86(Calibre 거부 81 + 빈 셀 5), 882초 |
| `check-mutations` 2차 golden(키트 셀만, CI와 같음) | 통과. 602 GDS × 153 = 92,106(1,197 · 90,909 · 0), 제외 2(빈 셀), 기준점 전용 196, 884초 |
| `check-mutations` 2차 golden `--core-gds`(코어 sha256 `fa6ab910…` 일치) | 통과. 798 GDS × 153 = 122,094(3,693 · 118,401 · 0), 제외 2, 1,044초 |
| 변형본에서 8개 규칙의 발동 | 1차 363회 · 2차 키트 셀 245회 · 코어 창 343회, 모두 Calibre와 같음. `1.NWL.S.1`은 어디서도, `1.NWL.S.2`는 코어 창 1회, `3.PL1.ANT`는 코어 창 6회만 Calibre가 냈다. 이 셋의 위반 쪽 근거는 대부분 fixture다 |
| 17-pad 칩 `drc_audit.py`(C13 `ternary8_sop28.gds`, `b0f6a841…`) | 오류 마커 0, 구현 153개, 위반 가능 미이식 2개(`2.ACT.T1`·`T2`) |

흐름 변경: 없음

## 묶음 2 마무리 — `2.ACT.T1`·`T2`와 C15 (2026-11-29)

묶음 2가 남긴 해석을 C15 fixture 22개(Calibre, 2026-11-29)로 정했다. A 15개는 `2.ACT.T1`·`T2`의 성장 모양, B 7개는 묶음 2가 입력 오류로 두던 입력이다. 이 절이 그 기록이다. 위 묶음 2 절의 "옮기지 않은 2개"와 "판정할 수 없는 입력" 표는 그때의 기록으로 둔다. 지금의 처리는 이 절에 있다.

### What

| 결과 | 수 |
| --- | --- |
| verified DRC 규칙 | 153 → 155 (ANT 12개 포함 167) |
| 미이식 DRC 규칙 | 56 → 54 |
| fixture (`drc_cases.py`) | 1,137 → 1,185 (C1a에서 옮긴 18 + C10에서 옮긴 8 + C15 22) |
| pending 정의 (`drc_cases_pending*.py`) | 303 → 277 (+ moved 588 → 614) |
| 17-pad·28-pad·v2 칩과 코어의 위반 가능 미이식 규칙(SPEC 0025) | 2 → 0 |

`asic-drc`는 그래도 unsupported로 남는다. 표시층 없음 16개(열린 항목 `esd-marker-absent`) 때문이다.

### 한 단계 성장 모양 (A)

deck은 `SIZE TAP BY 2.0/29.0/29.0 INSIDE OF WELL STEP 0.3 TRUNCATE 0.3 BEVEL 4`로 tap을 0.3 µm씩 키우고 단계마다 well로 자른다. 2.0·29.0은 0.3으로 나눠떨어지지 않아 198단계는 0.3 µm, 3단계는 0.2 µm다. 미리 세운 세 모형 중 어느 것도 C15 15개를 모두 맞히지 못했다. 팔각은 8개를 맞혔고, 16각은 9개 중 7개, 원은 15개 중 13개를 맞혔다. 대신 위반 마커(덮지 못한 PMOS·NMOS 조각)의 변이 한 단계 다각형을 보여 준다.

- 자유 공간 마커의 변 기울기는 409/2000(`0001`·`0004`, = 18/88)과 472/703(`0002`, 약 66/98)이다.
- `0002`의 마커 꼭짓점은 tap 모서리에서 정확히 200 × (282, 118) dbu에 있다.
- 그래서 한 단계(300 dbu)는 0.3 µm 사각형의 모서리를 네 면으로 깎은 20각형이다(`BEVEL 4`). 첫 사분면 꼭짓점은 (300, 30), (282, 118), (216, 216), (118, 282), (30, 300) dbu이다. 60 µm 뒤 덮는 거리는 축 60.00, 22.7° 61.14, 45° 61.10 µm다.

KLayout(`tap_reach`)은 이 다각형(`BEVEL_QUADRANT`, 0.2 µm 단계는 비례해 반올림)을 단계마다 Minkowski 합으로 더하고 well로 자른다.

- 2026-11-28 fixture 26개와 C15 15개, 합쳐 41개가 모두 Calibre와 같다.
- 자유 공간 마커(`0001`~`0004`·`0007`·`0008`)는 Calibre와 0.005 µm 안에서 같다.
- 꺾인 well 모서리 뒤에서는 Calibre가 더 멀리 덮는다(`0011` 약 0.5 µm, `0013` 0.04 µm). 마커 면의 기울기는 같다.
  - 모서리마다 mitre를 두는 변 밀기(90° 미만은 mitre, 그 이상은 bevel)도 시험했다. 기울기가 다른 면이 나와 맞지 않았다. 이 차이를 설명하는 구성은 찾지 못했다.
  - 그곳에서 KLayout은 Calibre가 내지 않는 위반을 낼 수 있다. 두 마커 모두 KLayout의 덮지 못한 조각이 Calibre 것을 품는다. 그래서 확인한 범위에서 KLayout은 Calibre가 내는 위반을 놓치지 않는다. 꺾인 모서리 뒤 판정은 C15 두 문턱(`0009`~`0014`)과 C10 U자·벽 4개만큼의 근거다.
- 정확한 성장은 느려서 두 빠른 경계가 엇갈리는 조각에만 쓴다. 이 다각형은 반지름 0.2998 µm 원을 품고 0.3057 µm 원 안에 든다.
  - 안쪽 경계는 KLayout 팔각 sizing(mode 1)을 단계의 0.70배로 한다. 원점에서 최대 0.99단계라 정확한 성장 안에 든다.
  - 바깥 경계는 1.03배로 한다. 1.019단계 원을 덮는다.
  - 안쪽이 덮은 조각은 덮였고, 바깥이 못 덮은 조각은 위반이다. 나머지만 그 조각을 가진 well 다각형 위에서 정확히 키운다.
  - 정확한 성장은 고리(새로 자란 띠)가 아니라 영역 전체를 키운다. 고리를 키우면 well로 자를 때 생긴 1 dbu 굴곡이 200단계 동안 쌓여 꼭짓점이 15,000개, fixture 하나가 200초가 된다. 단계마다 1 dbu 아래 굴곡은 편다(`smoothed(1)`).

**Codex 재검토에서 확인한 근사의 범위(2026-11-30).** 위 "정확한 성장"은 빠른 팔각 경계와 구분하는 이름이며, Calibre 연산과 모든 정수 좌표에서 같다는 뜻이 아니다. `smoothed(1)`도 엄밀한 포함 관계를 보장하지 않는다. 0.001 µm dbu의 사각·대각선·L자 well에서 중간 성장 영역이 4~6 dbu² 넓어진 경우를 확인했다. 다듬기를 전혀 하지 않고 201단계 Minkowski 합과 well 자르기만 한 독립 기준 계산에 대해 사각·대각선·L자·U자 well 네 형상의 최종 결과를 비교했을 때, 구현이 놓친 기준 위반 영역은 0이고 추가 위반 영역만 있었다. 이는 시험한 네 형상의 결과이며 일반적인 무누락 증명은 아니다.

0.005·0.0025·0.002·0.00125·0.001·0.0005 µm dbu에서 0.2·0.3 µm 한 단계를 사각·마름모·예각 삼각형·L자 48가지로 대조했다. 안쪽 sizing은 48가지 모두 20각형 합 안에 있었다. 바깥 sizing은 예각 삼각형 12가지에서 합을 모두 품지 못했다. 이 차이는 덮였다고 잘못 통과시키는 방향이 아니라 위반을 더 내는 방향이다. 실제 입력의 예각은 전역 입력 검사가 거부하지만, 파생 도형까지 포함한 일반적 외접 증명으로 쓰지 않는다. 다음 Calibre 묶음 후보에 정수 격자·다듬기 경계와 파생 도형의 예각을 포함한다. verified는 C1a·C10·C15와 완료된 변형본 대조의 근거 범위를 가리킨다.

### 묶음 2 입력 오류 중 판정으로 바꾼 것 (B)

| 입력 | 규칙 | Calibre (C15) | 지금 KLayout |
| --- | --- | --- | --- |
| 꼭짓점 하나로 닿은 NWELL 조각 | `1.NWL.S.1`·`S.2` | `0015`·`0016` 위반(간격 0) | 두 다각형으로 보고 간격 0으로 잰다. 넷이 같으면 `S.1`, 다르면 `S.2`. `ABUT>0<90`이 봐주지 않음 |
| 꼭짓점 하나로 닿은 PWELL 조각 | `1.PWL.bad1` | `0017` 위반(tap 없는 조각) | 조각마다 판정 |
| CONT가 NTAP에 변만 맞닿음 | `1.NWL.S.*` | `0019` 위반(잇지 않음) | 잇지 않는다. `touch_links`에 DRC deck의 근거 쌍 CONT–NTAP을 더함 |
| 넷이 다른 contact tap 둘을 가진 NWELL | `1.NWL.S.*` | `0018` 없음(아래쪽 tap의 넷 B와 이웃) | 아래 참고 |

`0018`을 설명하는 읽기는 둘이다. NWELL이 가장 낮은(같으면 가장 왼쪽) tap의 넷을 받는다는 읽기와 tap의 넷 모두에 있다는 읽기다. 근거가 하나라 그 NWELL과 4 µm 안 이웃의 쌍은 두 읽기가 같은 판정을 낼 때만 판정한다. 다음은 입력 오류로 남는다.

- 두 읽기가 다른 쌍. 예: 이웃이 위쪽 tap의 넷에 있음.
- 가장 낮은 tap과 가장 왼쪽 tap의 넷이 다름.
- 그런 NWELL 두 개가 4 µm 안에 있음.

`0018`을 돌려 아래쪽 tap이 바뀌면 입력 오류다. Calibre는 돌리지 않은 것만 판정했다.

`0020`(poly 하나가 PMOS·NMOS 게이트를 함께 지남, 비를 따로 잼)과 `0021`(게이트 없는 poly가 꼭짓점으로 닿으면 따로 봄)은 이미 KLayout 판정과 같아 바꾸지 않았다.

남은 입력 오류는 다음과 같다.

- CONT가 NTAP에 꼭짓점으로만 닿음.
- CONT가 PTAP·NISD·PISD·PAREA·NAREA에 맞닿음.
- VIA가 금속에 맞닿음.
- source·drain이 게이트에 꼭짓점으로만 닿음.
- 위 `0018` 밖의 SCONNECT 경우.

### How

- 구현은 `drc_geometry.py`에 있다. 유도층 `NTAP_A`·`PTAP_A`·`SD_PMOS`·`SD_NMOS`, kind `tap_distance`, `tap_reach`, `bevel_polygon`, `polygons_of`, 그리고 고친 `nwell_potentials`다. `drc_ports.py`에는 두 줄을 더했고, `drc_antenna.touch_links`는 근거 쌍을 인자로 받게 했다. ANT deck 동작은 같다.
- fixture는 생성기 출력 dict를 그대로 `drc_cases.py`에 적었다.
  - C1a 18개: `1137`~`1154`.
  - C10 8개: `1155`~`1162`.
  - C15 22개: `1163`~`1184`.
- golden은 고치지 않았다.
  - pending golden 두 개의 T1·T2 항목은 순서·내용 그대로 `golden/drc-fixtures-20261129a/`(C1a 18)와 `-20261129b/`(C10 8)로 옮겼다.
  - C15 결과는 새 폴더 `-20261129c/`에 넣었다. 가설(팔각)과 Calibre가 다른 A 7개는 `fail`을 Calibre 판정으로 고치고 `run_case_sha256`을 남겼다.
- 시험(`tests/asic/test_drc_geometry.py`)은 세 가지다.
  - `TapDistanceTests`: T1·T2 fixture 41개 × 8가지 회전·반사와 한 단계 다각형.
  - `Batch2Tests`: C15 B 7개를 더한 74 × 8과 남은 입력 오류 세 경우.
  - 회전 검사는 입력 오류를 행으로 남긴다.

### 실행 결과 (묶음 2 마무리, 2026-11-29, 로컬, KLayout 0.28.16)

| 명령 | 결과 |
| --- | --- |
| 모형 연구(저장소 밖): T1·T2 41개 | 처음 20각형(면 11.25°·33.75°, 꼭짓점 (283, 117))도 41개 모두 일치였지만 마커가 0.1~0.4 µm 어긋남. Calibre 꼭짓점 (282, 118)로 바꾼 뒤 자유 공간 0.005 µm 안. 변 밀기(mitre) 모형도 41개 일치, 모서리 뒤 마커는 맞지 않음 |
| C15 B 7개, 구현 규칙 모두 | 대상 규칙 7개 모두 Calibre와 같음. 대상 밖: `0021`에서 KLayout만 `3.PL1.O`·`3.PL1.W1`(꼭짓점으로 닿은 poly를 KLayout은 한 다각형으로 봄, 기록만) |
| `drc_selftest` → `reliability.py check` | fixture 1,185개 통과, verified 167개(DRC 155 + ANT 12) 모두 match(1,181 일치 + 4 제외) |
| `check-pending` | 891 = 277 정의 + 614 moved, 정의 중 4개 Calibre 거부 제외, 통과 |
| `TapDistanceTests`·`Batch2Tests` | 41 × 8, 74 × 8 모두 Calibre 판정(`0018` 돌린 것은 입력 오류), 입력 오류 세 경우 |
| 칩 GDS 6개, T1·T2 | 17-pad 코어 `5d464abf…`·칩 `b0f6a841…`, 28-pad 코어 `fa6ab910…`·칩 `967bcad6…`, v2 두 판: 모두 0(Calibre 0). v2 seal ring 판의 `1.PWL.bad1` 1건은 그대로(Calibre도 1) |
| `drc_audit.py` 시간(C13, 묶음 2 `63911bb`와 번갈아 두 번, 다른 작업으로 부하 약 3) | 코어 묶음 2 21.9·22.1초 / 이 브랜치 24.1·21.7초, 칩 78.0·80.7초 / 80.8·67.4초: 차이는 잡음 안. T1·T2만 따로 재면 칩에서 약 3초. 코어 결과 `incomplete` → `pass`(위반 가능 0, 표시층 없음 0), 칩은 `incomplete`(표시층 없음 16) |
| 새 clone `f35a906`: `tests/asic` | 434 중 1 실패(`test_working_tree_snapshot`: C15 golden 22개만큼 수가 늘어남). 시험의 수를 고친 뒤 `test_baseline_guard` 93 OK |
| 같은 clone: `drc_selftest` → `check`, `check-pending` | 위와 같음(1,185개, 167개 match / 277 + 614) |
| 같은 clone: `run_asic.py --target chip --gate` | 종료 0, 상태 incomplete. unsupported는 허용된 3개(`asic-drc`: 코어 미이식 54 = 위반 불가 54, 칩 = 위반 불가 38 + 표시층 없음 16, 위반 가능 0 / `asic-chip-timing` / `asic-pinmap`). 칩 GDS `b0f6a841…`. 그 코어 `drc_audit.py` `pass`(7.9초), 칩 `incomplete`(27.1초) |
| GitHub Actions PR #33, head `01fa4ae` (2026-11-29) | [실행 46274345671](https://github.com/SNU-SSC-Lab/circuit-team-05/actions/runs/46274345671): ASIC gate·fixture 1,185개(1,181 일치·4 제외), pending 277 + moved 614 통과. 변형본은 155개 규칙으로 두 golden 끝까지 통과: 1차 609개(94,395 판정), 2차 키트 602개(93,310 판정), 한쪽만 위반 0. 코어 창 196개는 재생성 안 함. 판정 코드·기존 golden·빈 셀 제외 예외 변경 없음 |
| `baseline_guard.py --base origin/main` | 종료 1, 예상 위반 25건(묶음 2의 17건 + `2.ACT.T1`·`T2` unported → verified + 새 golden 폴더 셋의 README·golden.json) |
| `tests/policy`(Windows), `check-docs`, `check-pr`(PR 본문 초안) | 통과(50 OK) |

흐름 변경: 없음

## RFC 확인

RFC 0001의 연산·통신·오류·리셋 규칙과 정답 모델은 바꾸지 않는다. RTL을 바꾸지 않고 검사만 더한다.

RFC 0002 DOC01~DOC04에 따라 이 문서는 구현 계획과 결과 기록이며 제작 규약을 정하지 않는다. 113개 규칙 verified는 키트 DRC deck 범위에서 KLayout 판정이 Calibre와 같다는 근거일 뿐 제출 승인이 아니다. 96개 규칙과 전역 플래그는 아직 KLayout에 없다. 묶음 3·4(SPEC 0023) 뒤에는 145개 규칙이 verified이고 64개 규칙이 남는다(전역 입력 플래그는 SPEC 0023의 입력 검사). 묶음 2 뒤에는 153개가 verified이고 56개가 남는다. 묶음 2의 verified도 C1a·C10 fixture 형상의 근거이며, "Calibre로 확인하지 않은 형상 (묶음 2)"는 그 밖이다. 묶음 2 마무리(C15) 뒤에는 155개가 verified이고 54개가 남는다. `2.ACT.T1`·`T2`의 verified는 C1a·C10·C15 fixture 41개의 판정과 자유 공간 마커의 근거이며, 꺾인 well 모서리 뒤의 덮는 거리는 Calibre보다 짧다(더 잡는 쪽). 묶음 3의 verified도 C1a·C10 fixture 형상과 변형본 범위의 근거이며, 위 "Calibre로 확인하지 않은 형상 (묶음 3)"은 그 밖이다. 사실(Calibre 결과)과 구현 판단(deck 해석)을 나눠 적었다. PR01·AUTO01에 따라 기능 브랜치에서 PR로 검토받고, 기준 파일 변경은 SPEC 0019대로 도재겸이 근거를 확인한 뒤 우회 머지한다. 에이전트는 머지하지 않는다.
