# SPEC 0023 DRC 미이식 규칙 묶음 4 (POLY2 저항·SKEW·전역 플래그)

- 상태: 구현·로컬 검증. `feat/drc-port-batch1`(SPEC 0021) 위의 `feat/drc-port-batch4`.
- 작성일: 2026-11-28.
- 관련 규약: RFC 0001 HW01~HW06, RFC 0002 DOC01~DOC04·PR01·AUTO01.
- 번호: 묶음 3(active·poly·implant·contact)이 같은 날 따로 진행되어 0022를 비워 두었다.

## What

키트 Calibre DRC deck의 미이식 규칙 중 `SKEW`(DRAWN SKEW)와 POLY2 저항 규칙 10개(`14.PL2PR.*`)를 KLayout으로 옮긴다. 이미 받아 둔 Calibre 판정(fixture 49개, 2026-11-28 C1a·C1c 묶음)과 실제 형상 변형본 두 golden에서 모두 Calibre와 같아 11개 모두 `verified`다. deck의 전역 입력 플래그(`FLAG NONSIMPLE/OFFGRID/ACUTE/SKEW YES`, 66~69줄)는 규칙이 아니라 입력 검사로 옮긴다.

| 규칙 | deck 줄 | 내용 |
| --- | --- | --- |
| `SKEW` | 202 | 0°·45°·90°가 아닌 변(DRAWN SKEW) |
| `14.PL2PR.W` | 1143 | 저항 POLY2(`PPRES`) 폭 2 µm |
| `14.PL2PR.L` | 1148 | 저항 길이(LVSD와 겹친 두 끝 변 사이) 4 µm |
| `14.PL2PR.S1` | 1159 | 저항 위 contact 간격 0.6 µm |
| `14.PL2PR.S2` | 1166 | 저항 contact는 LVSD에 변으로 맞닿아야 함(겹침·틈 금지) |
| `14.PL2PR.E1` | 1174 | PHRI의 저항 POLY2 둘러싸기 1.0 µm |
| `14.PL2PR.E2` | 1180 | 저항 POLY2의 contact 둘러싸기 0.5 µm |
| `14.PL2PR.bad1` | 1186 | 저항 POLY2는 RES 안(PHRI가 있으면 PHRI 안) |
| `14.PL2PR.bad2`·`bad3`·`bad4` | 1193·1198·1203 | 저항 RES 안 POLY1·ACT, RES 안 NSD·PSD 금지 |

| 결과 | 수 |
| --- | --- |
| verified DRC 규칙 | 113 → 124 (ANT 12개 포함 136) |
| 미이식 DRC 규칙 | 96 → 85 |
| fixture (`drc_cases.py`) | 781 → 830 |
| pending 정의 (`drc_cases_pending*.py`) | 527 → 478 (+ moved 379) |
| 전역 플래그 미검증 | 4개(NONSIMPLE·OFFGRID·ACUTE·SKEW) → 범위를 줄여 남김: OFFGRID 중 OFFGRID_* 규칙이 보지 않는 꼭짓점, KLayout이 판정하는 같은 방향 겹침(스스로 건너는 PATH·같은 방향 keyhole)과 오목 예각(아래 "한계") |

나머지 85개의 순서와 묶음은 저장소 밖 계획 문서에 두었다. 이 SPEC은 묶음 4만 다룬다.

## Why

ETRI 담당자는 제출 칩 레이아웃을 개략적으로 확인하지만, MyChip 제출 GDS의 DRC를 다시 돌리지는 않는다(2026-11-28 운영기관 회신, SPEC 0021). 학교 서버의 Calibre는 언젠가 못 쓰게 되므로, 그 전에 KLayout 판정이 Calibre와 같다는 근거를 규칙마다 쌓아야 한다.

SOP28 칩과 v2 칩에는 키트 GPIO의 POLY2 저항이 7개 있다(RES·LVSD 각 7개). 그래서 PL2PR 규칙은 우리 칩에서도 입력이 있다. 전역 플래그는 모든 입력 도형에 걸리는데 KLayout 쪽 대응이 없어서, 자기 교차 다각형이나 예각이 있는 GDS도 조용히 판정을 받았다.

## How

### POLY2 저항 (deck 348~353줄의 유도층 그대로)

- `PPRES = POLY2 AND (LVSD AND RES)`, `POLY2_RES = POLY2 INTERACT PPRES`, `PRES_DEF = LVSD INSIDE RES`, `PHRES_DEF = (LVSD AND NHRI) INSIDE RES`.
- **W**: `WITH WIDTH PPRES < 2`. 묶음 1의 열림을 그대로 쓴다(1 µm보다 1 dbu 작게 줄였다 키운 넓은 부분을 뺀 나머지). 폭 2.00 µm는 통과, 1.99 µm는 위반(C1c 0000·0001).
- **L**: `B = NOT COIN INSIDE EDGE PPRES LVSD`, `E = WITH EDGE (PPRES INTERACT (POLY2 AND RES)) B`, `F = COIN EDGE E LVSD`, `INT F < 4.0`. PPRES는 LVSD 안에 있으므로 COIN INSIDE EDGE는 LVSD 변과 겹친 PPRES 변이다. E는 다각형마다 LVSD에 겹치지 않는 변이 있는지로 고른다. F는 edge 층이라 새 kind `edge_width`(edge의 INT)로 잰다. LVSD가 POLY2와 폭이 같으면 B가 없어 길이 3 µm도 잡지 않는다(C1c 0009, Calibre 0).
- **S1**: `POLY2_ON_CONT AND (RES INTERACT PRES_DEF)`의 1층 간격(기존 `space`).
- **S2**: `A = LVSD INTERACT PRES_DEF`. `POLY2_ON_CONT_RES AND A`(겹침)와, A의 변과 길이 있는 부분이 겹친 변이 하나도 없는 저항 contact(`NOT WITH EDGE … COIN EDGE`)가 위반이다.
- **E1·E2**: 기존 `enclosure`(OVERLAP 포함). AA 변이 PHRI 변과 겹치면(둘러싸기 0) 위반이다(C1c 0030에서 Calibre E1 1건, KLayout도 1건).
- **bad1~bad4**: deck 식 그대로(`INTERACT`·`NOT`·`AND`).
- 출력이 둘 이상이거나 WITH WIDTH·edge 선택인 규칙은 deck의 출력층을 `drc_geometry.py`에서 만들고, 새 kind `derived`가 그 층의 다각형을 그대로 위반으로 센다.

### SKEW

`DRAWN SKEW`는 그린 그대로의 도형(병합 전, NODRC 빼기 전)의 변 중 0°·45°·90°가 아닌 것이다. 새 kind `skew`는 Calibre가 읽는 deck 층 44개(`drc_ports.DRAWN_LAYERS`)에서 병합하지 않은 변을 보고 `Edges.with_angle(OrthoDiagonalEdges, inverse)`로 고른다. Calibre summary report의 ORIGINAL LAYER STATISTICS를 보면 FVTN(16)만 읽지 않는다(어떤 규칙도 쓰지 않음, `OFFGRID_FVTN`은 FVTP를 본다). 표시층 KEY(1)의 비스듬한 변도 위반이다(C1a 0221). `FLAG SKEW` 경고는 SKEW 규칙과 같은 변에서 났다(C1a 0218~0221). 그래서 SKEW 플래그는 이 규칙으로 대신한다.

### 전역 입력 플래그 (fail closed)

`drc_geometry.drawn_flags`가 deck 층 44개의 그린 도형을 본다. 결과는 판정 결과(`input_flags`)에 남고, `check()`의 기본값(`flags='error'`)에서 다음은 `ValueError`(판정 없음)다. `drc.py`·`drc_audit.py`·`check-mutations`는 이 기본값으로 돌므로 실패로 끝난다.

| 플래그 | KLayout | Calibre | 근거 |
| --- | --- | --- | --- |
| NONSIMPLE: 외곽선이 스스로 건너 양쪽 방향으로 감기는 다각형(wrap count가 양수인 곳과 음수인 곳이 모두 있음) | 입력 오류 | 입력 거부(`Non-orientable boundary`) | C1a 0225·0226 거부. 변형본 1차 golden에서 Calibre가 거부한 81개와 KLayout이 이 조건으로 고른 GDS가 81개로 같음(0개 더, 0개 덜, 2026-11-28 한 번 대조) |
| 같은 방향으로 자기와 겹치는 다각형 | 병합해 판정 | 경고(`Non-simple boundary`) 뒤 판정 | 변형본 1차 golden의 14개(꼭짓점을 옮겨 생긴 고리 한 종류). KLayout이 고른 14개와 같고, verified 규칙 판정이 Calibre와 같음(`check-mutations`). C10(2026-11-29): 같은 방향 자기 교차 `0085`·같은 방향 keyhole `0106`도 경고 뒤 판정, 스스로 건너는 PATH `0105`는 경고 없이 판정. verified 규칙 판정이 Calibre와 같음 |
| 꼭짓점 하나로만 자기와 닿는 다각형 | 판정 | 경고 없이 판정 | C1a 0227 |
| ACUTE: 두 변이 90° 미만으로 만나는 꼭짓점(볼록 꼭짓점과 V자 홈 바닥 같은 오목 꼭짓점) | 입력 오류 | 경고 뒤 판정 | C1a 0218·0220·0221·0222는 경고, 0216·0217·0219·0223·0224는 경고 없음. C10 `0078`~`0080`·`0104`(PATH) 경고. 오목 예각 V홈 `0103`도 Calibre가 홈 바닥에 경고했다. 처음 구현은 볼록 꼭짓점만 세어 놓쳤고(판정해 버림), 2026-11-29 오목 꼭짓점도 세도록 고쳤다. 입력 오류가 나는지(발동 여부)는 모든 fixture에서 Calibre와 같다. 위치는 `0104`만 다르다: 예각으로 꺾인 PATH의 바깥 모서리를 KLayout은 자르고((10.5, −0.5)–(10.686, 0.171)), Calibre는 (11.805, −0.5)까지 뾰족하게 늘린다(경고 3점, KLayout 2점). 안쪽 예각 꼭짓점은 양쪽 모두 잡으므로 흐름은 입력 오류로 막힌다 |
| OFFGRID: 0.01 µm grid 밖 꼭짓점 중 `OFFGRID_*` 규칙이 잡지 않는 것(PHRI·NODRC, NODRC 아래에 숨은 꼭짓점, 기판 안 PWELL) | 입력 오류 | 경고 뒤 판정 | C10 `0074`~`0077`: Calibre가 그린 꼭짓점 4개마다 경고, KLayout도 같은 4개. `OFFGRID_*` 규칙이 있는 층은 규칙 위반으로 남는다(fixture 127개에서 Calibre 경고와 규칙 발동이 같은 곳, C10 `0104` PATH 꼭짓점도 같음) |

- **ACUTE·OFFGRID를 입력 오류로 둔 이유.** Calibre는 경고만 내고 판정한다. 하지만 예각 꼭짓점 근처의 거리 측정(`ABUT < 90`)과 grid 밖 꼭짓점은 KLayout과 Calibre가 다르게 다룰 수 있다. 근거 없이 0건으로 통과시키지 않도록 판정하지 않는다. Calibre보다 엄격한 쪽이다.
- **같은 방향 자기 겹침은 판정한다.** 이것까지 입력 오류로 하면 Calibre가 판정한 변형본 14개를 KLayout이 판정하지 못해 `check-mutations`가 실패한다. 이 14개에서 verified 규칙 판정이 Calibre와 같으므로 병합 판정을 그대로 둔다.
- **fixture 시험만 보고 모드.** `drc_fixture_test.py`는 `flags='report'`로 돌려 ACUTE·OFFGRID를 기록만 하고 규칙을 판정한다. SKEW fixture 0218·0220·0221은 예각이 있는데 Calibre가 SKEW를 판정했으므로, 규칙 판정을 비교하려면 판정이 필요하다. NONSIMPLE은 두 모드 모두 입력 오류다(Calibre도 판정이 없음).
- **ACUTE·NONSIMPLE fixture 7개는 pending에 남는다.** 규칙이 아니어서 `drc-rules.json` 상태와 `check-pending`의 moved 조건에 맞지 않는다. `tests/asic/test_drc_geometry.py`의 `GlobalFlagTests`가 C1a 0216~0228 13개 모두에서 KLayout 입력 검사를 Calibre 결과(`runtime_warnings`, 거부)와 대조한다. 합성 도형으로 PHRI·NODRC·NODRC 아래 MET1·FVTN의 grid 밖 꼭짓점, 같은 방향 자기 겹침도 시험한다.
- 키트 GPIO·PAD·표준셀 GDS, 변형본 1,495개, 칩 GDS 4개에는 KLayout 입력 플래그가 없다(2026-11-28). 변형본·칩 GDS의 Calibre summary report에도 ACUTE·SKEW·OFFGRID 경고가 없다(경고가 난 것은 C1a fixture와 원래 OFFGRID fixture뿐). 묶음 1의 빈 입력 규칙은 그대로다(deck 층 번호 전체에 다각형이 없을 때만 오류, 표시층만 있는 GDS는 판정).

### 기존 방식을 그대로 따름 (SPEC 0020·0021)

- fixture 49개를 `drc_cases_pending_c1a.py`(SKEW 0216~0221)·`drc_cases_pending_c1c.py`(14.PL2PR 0000~0042)에서 `drc_cases.py` 끝(`0781`~`0829`)으로 옮겼다. 코드는 그대로이고 이름만 `drc_cases.py` 규칙(밑줄·import 금지)에 맞췄다(접두어 `c1a_`·`c1c_`, `R = '14.PL2PR.'` → `PR`). 49개의 `case_sha256`은 Calibre가 읽은 정의와 순서까지 같다. Calibre 판정이 가설과 다른 fixture는 없었다(고친 정의 0).
- golden은 고치지 않는다. pending golden(`drc-unported-20261128/golden.json`)에서 11개 규칙의 항목 49개를 순서·내용 그대로 새 폴더 `golden/drc-fixtures-20261128e/golden.json`으로 옮겼다(`meta.moved_from_sha256`). 11개 규칙을 `MOVED_RULES`에 넣었고 `drc-rules.json`에서 verified이므로 `check-pending`은 이 49개를 `moved`로 센다.
- 기존 verified 규칙의 kind와 연산은 바꾸지 않았다. 새 kind는 `derived`·`edge_width`·`skew`다.

### 변경 전

```mermaid
flowchart TD
    PEND["drc_cases_pending_c1a/c1c.py SKEW·PL2PR 49개 + 플래그 7개"] --> CP["check-pending: golden과 1:1만"]
    GDS["코어·칩 GDS"] --> AUD["drc_audit.py 113개 규칙 · 전역 플래그 없음"]
    CASES["drc_cases.py 781개"] --> SELF["drc_selftest → reliability.py check (verified 125)"]
    MUT["변형본 golden 2개"] --> CM["check-mutations (DRC verified 113)"]
```

### 변경 후

```mermaid
flowchart TD
    CASES["drc_cases.py 830개 · 49개 옮김"] --> SELF["drc_selftest(플래그 보고 모드) → reliability.py check (verified 136)"]
    NG["golden/drc-fixtures-20261128e · 추가(항목 그대로 복사)"] --> SELF
    PG["golden/drc-unported-20261128 (그대로)"] --> CP["check-pending: 478 정의 + 379 moved"]
    PG --> FT["GlobalFlagTests: 플래그 fixture 13개 ↔ Calibre 경고·거부"]
    GDS["코어·칩 GDS"] --> FLAG{"전역 입력 플래그"}
    FLAG -- "있음" --> ERR["입력 오류(판정 없음)"]
    FLAG -- "없음" --> AUD["drc_audit.py 124개 규칙"]
    MUT["변형본 golden 2개"] --> CM["check-mutations (DRC verified 124)"]
```

```diff
  # scripts/asic/drc_geometry.py
+ def drawn_flags(layout, top, reg):   # NONSIMPLE / ACUTE / OFFGRID on the drawn shapes of DRAWN_LAYERS
+ def check(layout, top, selected=None, flags='error'):
+     input_flags = drawn_flags(layout, top, reg)
+     if input_flags['NONSIMPLE']['count']: raise ValueError('self-crossing polygon ...')
+     if flags == 'error' and (ACUTE or OFFGRID): raise ValueError('global input flag ...')
+ reg['PPRES'] = reg['POLY2'] & reg['LVSD'] & reg['RES']      # ... PL2PR 출력층
+ elif kind == 'derived':    errors = list(regions)
+ elif kind == 'edge_width': errors = [regions[0].width_check(scale(value))]
+ elif kind == 'skew':       drawn edges .with_angle(OrthoDiagonalEdges, True)

  # scripts/asic/drc_ports.py
+ add('SKEW', 'skew', ' '.join(DRAWN_LAYERS))
+ add('14.PL2PR.L', 'edge_width', 'PPRES_LVSD_EDGES', 4)   # 외 PL2PR 9개
```

흐름의 단계와 순서는 그대로다. `drc_audit.py`(asic-gate의 코어·칩 감사)가 `PORTS` 전체를 실행하므로 새 규칙 11개와 입력 검사가 자동으로 들어간다.

### 파일

| 파일 | 내용 |
| --- | --- |
| `scripts/asic/drc_geometry.py` | PL2PR 유도층·출력층, kind `derived`·`edge_width`·`skew`, `drawn_flags`, `check(flags=…)` |
| `scripts/asic/drc_ports.py` | 11개 규칙, `DRAWN_LAYERS` |
| `scripts/asic/drc_cases.py`, `drc_cases_pending.py` | fixture 49개 이동, `MOVED_RULES` |
| `scripts/asic/drc_fixture_test.py` | `flags='report'`, 기록에 `input_flags` |
| `scripts/asic/drc_catalog.py` | 규칙 대조표의 전역 플래그 문구 |
| `verification/asic/drc-rules.json` | 11개 규칙 상태, `global_flags_unported` |
| `verification/reliability/**` | `golden/drc-fixtures-20261128e/`, 대응표 DRC 행, 미검증 `drc-unported-rules`·`drc-global-flags` |
| `tests/asic/**` | 수 갱신, 새 golden 시험, `GlobalFlagTests`, `DefaultModeTests`(기본 모드가 입력 오류인지) |

### 합격 조건과 검증

1. fixture 49개 모두 KLayout 판정 = Calibre 판정. 제외 0.
2. 변형본 두 golden(`check-mutations --kit`)에서 verified DRC 규칙 124개 모두 불일치 0, KLayout 입력 오류 0.
3. 칩 GDS 네 개(오픈소스 흐름 코어·SOP28 칩, v2 칩 두 판)에서 KLayout 124개 규칙 0건, 입력 플래그 0. Calibre도 같은 GDS에서 0건이다(v2 seal ring 판의 Calibre 1건은 미이식 `1.PWL.bad1`).
4. `check-pending` 통과(478 정의 + 379 moved + 2 제외 = 857).
5. 플래그 fixture 13개(C1a 0216~0228)에서 KLayout 입력 검사가 Calibre 경고·거부와 같다(`GlobalFlagTests`).
6. golden·규칙 상태·대응표를 바꾸므로 `baseline-guard`가 실패한다(기준점 PR, 도재겸 우회 머지).

### 2026-11-28 실행 결과 (로컬, KLayout 0.28.16)

| 명령 | 결과 |
| --- | --- |
| 프로토타입: pending DRC fixture 527개 전부에 11개 규칙(보고 모드) | 대상 규칙·대상 밖 규칙 발동, ACUTE 경고가 Calibre와 모두 같음. 0225·0226은 입력 오류(Calibre 거부) |
| 기존 fixture 679개(DRC)에 11개 규칙 | 대상 밖 규칙 발동이 Calibre `other_rules`와 모두 같음(0169는 Calibre 거부·KLayout 판정, 기존과 같음) |
| 변형본 1차 695개 입력 검사 | KLayout 자기 교차 81개 = Calibre 거부 81개, 같은 방향 겹침 14개 = Calibre `Non-simple boundary` 경고 14개. ACUTE·SKEW·OFFGRID 0(Calibre 경고도 0) |
| 변형본 2차 800개 입력 검사 | 플래그 0(Calibre 경고 0, 거부 0) |
| `check-mutations --kit` | 두 golden 통과, 한쪽만 위반 0, KLayout 입력 오류 0. 1차 609 GDS × 124 = 75,516 판정(둘 다 642 · 둘 다 없음 74,874), 2차 키트 셀 602 × 124 = 74,648(723 · 73,925) |
| `check-mutations --core-gds`(2차, 코어 sha256 `fa6ab910…` 일치) | 798 GDS × 124 = 98,952 판정(둘 다 2,167 · 둘 다 없음 96,785 · 한쪽만 0) |
| 새 규칙이 변형본에서 발동한 곳 | `14.PL2PR.W` 4·`14.PL2PR.S2` 9·`14.PL2PR.E2` 1개 GDS에서 Calibre·KLayout 둘 다 발동(GPIO 저항 변형). `SKEW`와 나머지 7개 PL2PR 규칙은 둘 다 없음뿐 |
| 칩 GDS 4개, 124개 규칙 | 코어·SOP28·v2(seal ring 없음)·v2(있음) 모두 KLayout 0건, 입력 플래그 0. Calibre 0·0·0·1(`1.PWL.bad1`, 미이식) |

흐름·CI 명령의 실행 결과는 PR 본문에 적는다.

흐름 변경: 없음

## 한계 (2026-11-28 리뷰)

11개 규칙은 fixture 판정이 모두 Calibre와 같아 SPEC 0019의 verified 정의를 충족한다. 그러나 근거가 덮지 않는 범위가 있다. 다음 서버 묶음(저장소 밖 계획의 B4-1·B4-4·B4-5·B4-6·B4-7)에서 Calibre 정답을 받는다.

- **고저항 경로(`PHRES_DEF`, NHRI).** C1c fixture에는 NHRI가 없었다. C10 `0081`~`0084`(2026-11-29, `golden/drc-fixtures-20261128g/`)가 LVSD가 RES 밖으로 나오고 NHRI만 RES 안에 있는 저항을 시험했다. Calibre 2·0·1·1, KLayout 같음.
- **저항 모양.** C10에서 LVSD가 한쪽 긴 변만 덮는 경우(`0071`, 위반), ㄱ자 저항(`0072`, Calibre 0: 서로 수직인 두 끝 변은 재지 않음, 가설을 고침), contact가 LVSD에 꼭짓점만 닿는 경우(`0073`, 위반), 45° 저항(`0099`~`0101`), LVSD = RES(`0102`)를 받았다. KLayout이 모두 같다.
- **SKEW.** 위반 fixture 4개 중 3개(0218·0220·0221)는 예각도 있어 보고 모드(`flags='report'`)에서만 판정된다. 실제 흐름에서는 같은 입력이 입력 오류가 된다. 변형본·칩에서 SKEW는 한 번도 발동하지 않았다. SKEW는 평탄화한 좌표의 변을 본다(Calibre는 셀 좌표로 보고한다). 90°의 배수가 아닌 각도로 놓인 instance에서는 둘이 갈릴 수 있다.
- **변형본의 실제 형상 근거.** 둘 다 발동한 PL2PR 규칙은 `W`·`S2`·`E2`뿐이다. 나머지는 "둘 다 위반 없음"뿐이다.
- **전역 플래그.** 2026-11-28 리뷰가 남긴 형상은 C10(2026-11-29, pending golden `golden/drc-unported-20261128b/`)에서 Calibre 판정을 받았다. 스스로 건너는 PATH·같은 방향 keyhole은 판정(keyhole은 경고 뒤), 오목 예각 V홈은 ACUTE 경고(KLayout을 고침), 반대 방향 고리의 꼭짓점·변 맞닿음은 입력 거부(KLayout 입력 오류와 같음), 가는 가시는 ACUTE 경고다. `GlobalFlagTests`가 C1a 13개와 C10 15개를 PR마다 대조한다. 그래서 미검증 `drc-global-flags`를 닫았다. 남은 차이는 의도한 것이다: Calibre는 ACUTE·OFFGRID 경고 뒤 판정하지만 KLayout 흐름은 판정하지 않는다(더 엄격함).
- **기본값 고정.** 흐름이 쓰는 기본 모드(`flags='error'`)는 `DefaultModeTests`가 지킨다. `check()`를 인자 없이 부르거나 `drc.py`를 확장 프로파일로 돌렸을 때 예각 입력이 판정 없이 실패하지 않으면 시험이 실패한다.

## RFC 확인

RFC 0001의 연산·통신·오류·리셋 규칙과 정답 모델은 바꾸지 않는다. RTL을 바꾸지 않고 검사만 더한다.

RFC 0002 DOC01~DOC04에 따라 이 문서는 구현 계획과 결과 기록이며 제작 규약을 정하지 않는다. 124개 규칙 verified는 키트 DRC deck 범위에서 KLayout 판정이 Calibre와 같다는 근거일 뿐 제출 승인이 아니다. 85개 규칙과 전역 OFFGRID의 일부(규칙 없는 층)는 아직 Calibre 근거가 없다. 사실(Calibre 결과)과 구현 판단(deck 해석, 입력 오류로 둔 범위)을 나눠 적었다. PR01·AUTO01에 따라 기능 브랜치에서 PR로 검토받고, 기준 파일 변경은 SPEC 0019대로 도재겸이 근거를 확인한 뒤 우회 머지한다. 에이전트는 머지하지 않는다.
