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

2026-11-28 묶음 3(active·poly·implant·contact 21개)을 같은 방식으로 옮겼다. 기록은 아래 "묶음 3" 절에 있다.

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

## RFC 확인

RFC 0001의 연산·통신·오류·리셋 규칙과 정답 모델은 바꾸지 않는다. RTL을 바꾸지 않고 검사만 더한다.

RFC 0002 DOC01~DOC04에 따라 이 문서는 구현 계획과 결과 기록이며 제작 규약을 정하지 않는다. 113개 규칙 verified는 키트 DRC deck 범위에서 KLayout 판정이 Calibre와 같다는 근거일 뿐 제출 승인이 아니다. 96개 규칙과 전역 플래그는 아직 KLayout에 없다. 묶음 3·4(SPEC 0023) 뒤에는 145개 규칙이 verified이고 64개 규칙이 남는다(전역 입력 플래그는 SPEC 0023의 입력 검사). 묶음 3의 verified도 C1a·C10 fixture 형상과 변형본 범위의 근거이며, 위 "Calibre로 확인하지 않은 형상 (묶음 3)"은 그 밖이다. 사실(Calibre 결과)과 구현 판단(deck 해석)을 나눠 적었다. PR01·AUTO01에 따라 기능 브랜치에서 PR로 검토받고, 기준 파일 변경은 SPEC 0019대로 도재겸이 근거를 확인한 뒤 우회 머지한다. 에이전트는 머지하지 않는다.
