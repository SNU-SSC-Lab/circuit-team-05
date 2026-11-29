# SPEC 0020 키트 ANT deck antenna 검사 이식

- 상태: 구현·로컬 검증. `feat/merge-gate`(SPEC 0019) 위의 `feat/antenna-check`.
- 작성일: 2026-11-28.
- 관련 규약: RFC 0001 HW01~HW06, RFC 0002 DOC01~DOC04·PR01·AUTO01.

## What

키트의 별도 Calibre ANT deck(`Calibre/ANT/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal`, sha256 `80dc257e6778121ab9a61a444d0e82c79999dc785d8e6aa5a6a2a5318c7b94b5`)의 검사 12개(RULECHECK)를 KLayout으로 옮긴다(`scripts/asic/drc_antenna.py`). 이미 받아 둔 Calibre 판정(fixture 102개)과 맞춰 보고, 흐름의 필수 검사로 넣는다.

| 결과 | 내용 |
| --- | --- |
| antenna 검사 | `ANT_01`·`ANT_02_1~3`·`ANT_03_1~3`·`ANT_04`·`ANT_05_1~2`·`ANT_06_01~02`. deck 문장 그대로 넷마다 계산 |
| Calibre 대조 | fixture 102개 모두 대상 검사 발동 여부 일치. 칩 GDS 4개(오픈소스 흐름 코어·SOP28 칩, v2 칩 두 판) KLayout 0 ↔ Calibre ANT 0 |
| 흐름 | 필수 검사 `asic-antenna`(코어)·`asic-chip-antenna`(칩). 미검증 목록의 `antenna` 항목을 닫아 미확인 허용이 없다 |
| 대응표 | `antenna` 행 근거 없음 → 일치 |

DRC deck 안의 `3.PL1.ANT`(미구현 113개 중 하나)는 이 작업 범위가 아니다.

## Why

SPEC 0019의 대응표에서 antenna는 "근거 없음"이었다. Calibre 판정(2026-11-28 C1b 묶음)은 있었지만 KLayout 쪽 검사가 없어 흐름은 antenna를 `asic-drc` 미확인에 묻어 두었다. 게이트 공정(antenna 비율이 크면 제작 중 게이트 산화막이 손상됨)을 PR마다 실제로 확인하고, 그 판정이 Calibre와 같다는 근거를 남기려는 것이다.

## How

### deck 의미 그대로 계산

KLayout의 `antenna_check`는 쓰지 않는다. deck은 검사마다 연결(CONNECT) 순서가 달라 같은 함수로 표현할 수 없다.

- **보호 다이오드 넓이는 그 줄 위의 CONNECT만 쓴다**(`DRC INCREMENTAL CONNECT YES`, 69번째 줄). `ANT_02_x`·`ANT_03_1`·`ANT_05_x`는 POLY가 연결되기 전에 `ACTIVE_DIODE* = NET AREA ALL_SD >= 0.202`를 정한다. `ANT_03_2`·`ANT_03_3`·`ANT_06_0x`는 POLY가 연결된 뒤에 정한다.
- 비율의 넷은 그 블록의 CONNECT 전부다. `*_WO_DIODE`(다이오드 넓이 0인 넷)·`*_WITH_DIODE`(0보다 큰 넷)로 잴 층을 고른다.
- `ANT_02_x`·`ANT_03_x`는 맨 위 층 하나의 둘레만 잰다(층별 검사, 누적 아님). `ANT_03_3`은 deck 그대로 M6 식(다이오드 넓이 × 8000 + 30000)을 쓴다.
- `ANT_05_x`의 `!AREA(diode)`, 모든 식의 `!!AREA(GATE)`(게이트 넓이 0이면 0)를 그대로 둔다.
- 넓이·둘레는 정수 dbu로 재서 정밀도(1/dbu, deck `PRECISION 1000`)로 나눈다. 식은 deck의 연산 순서 그대로 배정밀도로 계산하고 `>`로 비교한다. 이 방식에서만 `ANT_06` 등호 경계(Calibre 위반 124)가 위반이 되고, 나머지 10개 검사의 등호 경계는 위반이 아니다. 곱셈(`× 1e-6`)으로 바꾸면 `ANT_06` 경계가 Calibre와 달라진다.

| 검사 | deck 줄(헤더·식) | 넷 연결 | 식 |
| --- | --- | --- | --- |
| `ANT_01` | 73·76 | GATE-POLY | `0.25 P(POLY) / Ag > 200` |
| `ANT_02_1` | 88·91 | M1(+ALL_SD·POLY by CONT), GATE | M1, 다이오드 없음: `0.525 P / Ag > 400` |
| `ANT_02_2` | 104·107 | M2-M1 by VIA1 + 위 | M2, 다이오드 없음: `0.525 P / Ag > 400` |
| `ANT_02_3` | 121·124 | M3-M2 by VIA2 + 위 | M3, 다이오드 없음: `0.870 P / Ag > 400` |
| `ANT_03_1` | 136·141 | `ANT_02_1`과 같음 | M1, 다이오드 있음: `0.525 P - Ag(400 Ad + 2200) > 0` |
| `ANT_03_2` | 154·159 | `ANT_02_2`과 같음(다이오드는 POLY 연결 뒤) | M2: 같은 식 |
| `ANT_03_3` | 174·179 | `ANT_02_3`과 같음(다이오드는 POLY 연결 뒤) | M3: `0.870 P - Ag(8000 Ad + 30000) > 0` |
| `ANT_04` | 187·190 | CONT_ANTENNA-POLY by CONT, GATE-POLY | `A(CONT AND POLY) / Ag > 10` |
| `ANT_05_1` | 203·206 | VIA1-M1 + M1 넷 | 다이오드 없음: `A(VIA1) / Ag > 20` |
| `ANT_05_2` | 220·223 | VIA2-M2 + M2 넷 | 다이오드 없음: `A(VIA2) / Ag > 20` |
| `ANT_06_01` | 236·247 | `ANT_05_1`과 같음(다이오드는 POLY 연결 뒤) | `A(VIA1) - Ag(83.33 Ad + 75) > 0` |
| `ANT_06_02` | 261·272 | `ANT_05_2`과 같음(다이오드는 POLY 연결 뒤) | `A(VIA2) - Ag(83.33 Ad + 75) > 0` |

유도 층은 deck 61~67번째 줄 그대로다(`POLY = POLY1 OR POLY2`, `GATE = ACTIVE_ALL AND POLY`, `ALL_SD = ACTIVE_ALL NOT POLY`, `ACTIVE_ALL`은 CAP·BJT·DIODE 표시층을 뺀 N+/P+ ACT). 계층은 평평하게 펴서 넷을 만든다(`LayoutToNetlist`, 한 셀). 위반 수는 위반한 넷의 수다(Calibre는 결과 다각형 수를 세므로 수는 다르다. 판정에는 발동 여부만 쓴다).

### 맞닿은 도형의 연결 (2026-11-29, C10)

처음에는 맞닿기만 한 연결을 모두 입력 오류로 두었다(Calibre 근거 없음). 2026-11-28 C10 묶음이 Calibre 판정을 주었다(`golden/ant-fixtures-20261128b/`). 넷은 그 결과대로 만든다.

| 경우 | Calibre (C10) | 이 구현 |
| --- | --- | --- |
| 같은 층 두 도형이 겹치거나 변을 공유 | (한 다각형으로 합침) | 한 도체 |
| 같은 층 두 도형이 꼭짓점만 닿음 | 따로(`0116` 위반) | 따로 |
| `CONNECT MET1 x BY CONT`에서 CONT가 MET1에 변·꼭짓점만 닿음 | 잇지 않음(`0109`·`0111`·`0112` 위반) | 잇지 않음 |
| 그 밖의 `BY` 쌍(VIA1–MET1·MET2, VIA2–MET2·MET3, CONT–POLY·ALL_SD·CONT_ANTENNA)에서 변·꼭짓점만 닿음 | 근거 없음 | 입력 오류 |
| `CONNECT a b`(BY 없음: GATE-POLY, VIA1-MET1, VIA2-MET2)에서 변만 닿음 | 이음(`0114` 위반 11) | 이음 |
| `CONNECT a b`에서 꼭짓점만 닿음 | 근거 없음 | 입력 오류 |

- 표의 "이음"(`0114`)은 그 검사 하나만 돌릴 때다. 흐름은 12개 검사를 함께 돌리고, VIA1–MET1은 `ANT_02_2` 등에서 `BY` 쌍이다. 그래서 흐름에서는 `0114` 같은 VIA1 변 맞닿음이 판정되지 않고 입력 오류로 끝난다.
- KLayout 넷 추출(`LayoutToNetlist`)은 맞닿은 도형을 모두 잇고, 큰 다각형을 조각으로 나눈다. 그래서 두 곳만 다르게 잇는다. 나머지 층 쌍은 C10 전처럼 직접 잇는다.
- CONT–MET1: CONT가 MET1에 닿기만 한 곳이 있으면 직접 잇지 않고, 두 층 겹침을 1 dbu 줄인 연결 도형으로만 잇는다. 그래서 그런 CONT는 따로 남는다. 그런 곳이 없으면(지금 칩) 직접 잇는다.
- 한 층 안: 꼭짓점만 닿은 도형이 없는 층(대부분)은 그린 그대로 자기 자신과 잇는다. 그런 도형이 있는 층은 1 dbu 줄인 core 층을 자기 자신과 잇고, 원래 도형을 core에 잇는다. 꼭짓점만 닿은 두 도형의 core는 서로 닿지 않는다. 추출기가 나눈 조각도 core로 다시 이어진다.
- `BY` 맞닿음의 근거는 CONT–MET1 세 개뿐이다. 다른 `BY` 쌍은 근거가 없으므로 맞닿음이 있으면 입력 오류다(2026-11-29 리뷰 I-1). 맞닿기만 한 cut은 둘러싸기 규칙(`9.VIA1.*`, `7.CONT.E*`)에도 걸린다. 다음 Calibre 묶음에서 쌍마다 fixture를 받으면 풀 수 있다.

### 판정할 수 없는 입력은 실패 (fail closed)

다음 경우 `drc_antenna.py`는 검사를 판정하지 않고 오류(`AntennaInputError`)를 낸다. 리포트에는 `error`만 남고, 흐름은 `asic-antenna`·`asic-chip-antenna`를 실패로 둔다.

- **CONT–MET1 밖 `BY` 쌍의 맞닿음.** 검사하는 규칙의 `BY` 쌍(VIA1–MET1·MET2, VIA2–MET2·MET3, CONT–POLY·ALL_SD·CONT_ANTENNA)에서 겹치지 않고 변·꼭짓점만 닿은 곳이 있으면 오류다. 맞닿은 cut이 같은 층의 다른 도형과 겹친 경우도 찾는다.
- **BY 없는 CONNECT의 꼭짓점 맞닿음.** `GATE`-`POLY`, `VIA1`-`MET1`, `VIA2`-`MET2`가 꼭짓점으로만 닿은 곳이 있으면 오류다. 잇는지 정한 Calibre 결과가 없다.
- **너비 2 dbu보다 얇은 CONT–MET1 겹침(연결 도형을 쓸 때).** 1 dbu 줄인 연결 도형이 사라져 deck처럼 이을 수 없다.
- **core를 쓰는 층의 얇은 부분.** 꼭짓점만 닿은 도형이 있는 층에서, 너비 2 dbu 이하인 부분 때문에 한 도형의 core가 둘 이상으로 나뉘거나 사라지면 오류다. 이 층이 재는 층이든 아니든 같다(2026-11-29 리뷰 I-2). 추출기가 나눈 조각이 core에 닿지 않아도 오류다. 꼭짓점 맞닿음이 없는 층은 그린 그대로 이으므로 얇은 목도 잇는다(deck과 같음). 얇은 목은 DRC 폭 규칙(`8.MET1.W` 등)에도 걸린다.
- **datatype 0이 아닌 도형.** deck의 `LAYER MET1 32`는 모든 datatype을 읽는다. 이 구현은 datatype 0만 읽으므로 deck 층 번호에 다른 datatype 도형이 있으면 오류다.
- **deck 정밀도와 다른 dbu.** deck은 `PRECISION 1000`이다. Calibre는 다른 dbu의 GDS를 거부하므로(golden 0169·0170) 이 구현도 거부한다.

흐름은 리포트를 `drc_antenna.report_problems`로 다시 확인한다. 오류가 있거나, deck 해시가 다르거나, 실행한 검사가 12개가 아니거나, 게이트가 있는 넷이 하나도 없으면(층 번호가 틀린 GDS) 종료 코드와 관계없이 실패다.

### 기존 방식을 그대로 따름

- fixture 102개는 `drc_cases_pending_c1b.py`에서 `drc_cases.py`로 옮겼다. 코드는 그대로이고 이름만 `drc_cases.py` 규칙(밑줄 없음)에 맞췄다. 102개의 `case_sha256`은 Calibre가 읽은 정의와 같다. `ANT_06` 등호 경계 2개는 Calibre 판정(`fail=True`)으로 고친 정의다.
- golden은 고치지 않는다. pending golden(`drc-unported-20261128/golden.json`)에서 ANT 항목 102개를 그대로 새 폴더 `golden/ant-fixtures-20261128/golden.json`으로 옮겼다. `check-pending`은 pending golden에 남은 항목 중 다음을 모두 만족하는 것만 `moved`로 센다: 규칙이 `MOVED_RULES`에 있고, `drc-rules.json`에서 verified이며(그래서 `check`가 그 규칙의 fixture golden 항목을 모두 `drc_cases.py`와 대조하고 하나라도 사라지면 실패한다), pending 정의가 없고, fixture golden에 같은 해시·규칙·Calibre 판정이 있다. 하나라도 어긋나면 실패다. 미구현 규칙의 항목을 새 폴더에 복사하고 정의를 지우는 변경은 실패한다(2026-11-28 리뷰 반례, 시험 있음).
- `drc-rules.json`에 `sources.calibre_ant`와 `antenna_rules`(12개, `implementation: antenna_port`, `golden_compared: true`)를 더했다. 상태 체계(unported → ported → verified)와 guard·`reliability.py check`의 실패 조건(golden fixture 사라짐, golden 없는 fixture, 제외만 남음, verified 0개)이 그대로 ANT 검사에도 걸린다. 변형본 대조(`check-mutations`)는 DRC deck 결과만 있으므로 ANT 검사를 넣지 않는다.
- `drc_catalog.py`는 키트 ANT deck의 해시와 12개 검사의 줄·본문 해시를 `antenna_rules`와, 구현(`drc_antenna.RULES`)의 줄 번호와 맞춘다. ANT deck은 `ANT_02_3`·`ANT_03_3` 머리줄이 들여쓰기되어 있어 이 deck만 들여쓴 머리줄을 읽는다.
- `baseline_guard.py`는 `antenna_rules`도 규칙 상태로 읽고, 처음부터 verified로 들어오는 새 규칙을 위반으로 알린다.

### 변경 전

```mermaid
flowchart TD
    GDS["코어·칩 GDS"] --> DRC["asic-drc-subset · drc_audit 96개"]
    DRC --> UNS["asic-drc unsupported (antenna 포함)"]
    UNS --> ALLOW["unverified.json antenna → allows_checks asic-drc"]
    PEND["drc_cases_pending_c1b.py ANT 102개"] --> CP["check-pending: golden과 1:1만"]
    GOLD["golden/drc-unported-20261128 (pending)"] --> CP
    TABLE["대응표 antenna: 근거 없음"]
```

### 변경 후

```mermaid
flowchart TD
    GDS["코어·칩 GDS"] --> DRC["asic-drc-subset · drc_audit 96개"]
    GDS --> ANT["asic-antenna · asic-chip-antenna · 추가<br>drc_antenna.py 12개 검사, 미확인 허용 없음"]
    CASES["drc_cases.py ANT 102개 · 옮김"] --> SELF["drc_selftest → reliability.py check"]
    AG["golden/ant-fixtures-20261128 · 추가(항목 그대로 옮김)"] --> SELF
    PGOLD["golden/drc-unported-20261128 (그대로)"] --> CP["check-pending: 755 정의 + 102 moved"]
    RULES["drc-rules.json antenna_rules · 추가"] --> SELF
    TABLE["대응표 antenna: 일치 · unverified antenna 삭제"]
```

```diff
  # scripts/asic/flow.py
  CORE_CHECKS = {..., 'asic-drc-subset',
+                'asic-antenna',
                 ...}
  CHIP_CHECKS = {'asic-chip-gds', 'asic-chip-connectivity',
+                'asic-chip-antenna',
                 'asic-chip-lvs', ...}
+ antenna('asic-antenna', out/(top+'.gds'), top, 'antenna.json')          # SSC_DRC_PROFILE=antenna drc.py
+ antenna('asic-chip-antenna', out/'ternary8_sop28.gds', 'ternary8_sop28', 'chip-antenna.json')

  # scripts/asic/reliability.py
- def verified_rules(catalog):
+ def verified_rules(catalog, antenna=True):   # check: DRC + ANT, check-mutations: antenna=False

  # 단독 실행
+ SSC_DRC_PROFILE=antenna SSC_GDS=GDS SSC_TOP=셀 SSC_DRC_OUT=결과.json klayout -b -r scripts/asic/drc.py
```

### 파일

| 파일 | 내용 |
| --- | --- |
| `scripts/asic/drc_antenna.py` | 12개 검사(deck 줄 번호, 연결, 식). `evaluate`·`user_units`는 KLayout 없이 시험 가능 |
| `scripts/asic/drc.py` | profile `antenna` |
| `scripts/asic/drc_cases.py`, `drc_cases_pending.py` | ANT fixture 102개 이동, `MOVED_RULES` |
| `scripts/asic/drc_fixture_test.py` | ANT fixture는 `drc_antenna.check`로 판정 |
| `scripts/asic/reliability.py` | `catalog_rules`, `verified_rules(antenna=)`, `check-pending`의 `moved` |
| `scripts/asic/drc_catalog.py`, `verification/asic/drc-rules.json` | ANT deck 해시·12개 검사 대조, 대조표에 ANT 절 |
| `scripts/asic/baseline_guard.py` | `antenna_rules` 상태, 새 verified 규칙 위반 |
| `scripts/asic/flow.py` | `asic-antenna`, `asic-chip-antenna` |
| `verification/reliability/**` | `golden/ant-fixtures-20261128/`, 대응표 `antenna` 행, 미검증 `antenna` 삭제 |
| `tests/asic/test_antenna.py` 외 | 등호 경계 통과·위반, 다이오드 선택, 계층 넷(형제 셀·회전·반사 인스턴스·게이트 둘), 흐름 필수 여부 |

### 합격 조건과 검증

1. fixture 102개 모두 KLayout 판정 = Calibre 판정. Calibre 입력 거부는 없다(제외 0).
2. 흐름의 코어·칩 GDS에서 antenna 0건. 같은 GDS의 Calibre ANT도 0건(기준점 기록).
3. `unverified.json`에 `antenna`가 없고, `--gate`가 `asic-antenna`·`asic-chip-antenna`의 `unsupported`를 허용하지 않는다.
4. `reliability.py check`가 ANT 12개 검사를 verified 규칙으로 대조한다. 기존 시험과 새 단위 시험이 통과한다.
5. 이 PR은 golden·미검증 목록·규칙 상태·검사 코드를 바꾸므로 `baseline-guard`가 실패한다(기준점 PR, 도재겸 우회 머지).

### 2026-11-28 실행 결과 (로컬)

| 명령 | 결과 |
| --- | --- |
| 프로토타입(C1b 정의 그대로 GDS) | 102개 대상 검사 일치, 대상 밖 검사 발동도 102개 모두 Calibre와 같음 |
| 칩 GDS 4개 | 모두 0건(sha256은 `golden/ant-fixtures-20261128/README.md`). 맞닿음·datatype 오류 없음. 코어 약 7초, 칩 약 50초(맞닿음 검사 포함) |
| C10 fixture 23개(2026-11-29) | 처음 18개 일치. `0116` 놓침 1개와 맞닿음 입력 오류 4개를 위 연결 방식으로 고친 뒤 22개 일치, `0129`(dbu 0.0005)는 Calibre·KLayout 모두 거부. 첫 102개도 그대로 일치 |
| 칩 GDS(2026-11-29, 고친 코드) | 17-pad 코어·칩, 28-pad 코어·칩, v2 칩 두 판 모두 0건. 검사별 게이트 넷 수와 최댓값이 고치기 전과 같음. 맞닿음 입력 오류 없음. 시간(WSL, 다른 무거운 실행 없이 main과 번갈아 측정): 코어 7.7초(main 7.5초), 칩 4건 50~56초(main 39~48초) |

흐름·CI 명령의 실행 결과는 PR 본문에 적는다.

흐름 변경: 있음

## RFC 확인

RFC 0001의 연산·통신·오류·리셋 규칙과 정답 모델은 바꾸지 않는다. RTL을 바꾸지 않고 검사만 더한다.

RFC 0002 DOC01~DOC04에 따라 이 문서는 구현 계획과 결과 기록이며 제작 규약을 정하지 않는다. antenna 0건과 Calibre 일치는 키트 ANT deck 범위의 근거일 뿐 제출 승인이 아니다. 사실(Calibre 결과)과 구현 판단(deck 해석)을 나눠 적었다. PR01·AUTO01에 따라 기능 브랜치에서 PR로 검토받고, 기준 파일 변경은 SPEC 0019대로 도재겸이 근거를 확인한 뒤 우회 머지한다. 에이전트는 머지하지 않는다.
