# SPEC 0025 DRC 미이식 규칙의 층 부재 판정

- 상태: 구현·로컬 검증. `main`(b7cc6a3) 위의 `feat/drc-vacuity`.
- 작성일: 2026-11-29.
- 관련 규약: RFC 0001 HW01~HW06, RFC 0002 DOC01~DOC04·PR01·AUTO01.
- 번호: 묶음 3(active·poly·implant·contact)이 0022를, GPIO 패드·칩 LVS(#26)가 0024를 써서 0025다.
- 승인: 2026-11-28 도재겸(미이식 규칙을 하나씩 옮기는 대신 GDS마다 위반이 나올 수 없음을 증명하는 방식).

## What

키트 Calibre DRC deck의 활성 규칙 209개 중 KLayout으로 옮기지 않은 규칙(`drc-rules.json`의 `implementation`이 `unported`)을 GDS마다 두 가지로 나눈다.

- **위반 불가(impossible)**: 규칙이 읽는 소자 층 중 일부가 이 GDS에 없어서, 도형이 어떻든 Calibre가 위반을 낼 수 없다. 예: CAP(53) 층이 없으면 `15.CAP.*`는 출력이 비어 있다.
- **표시층 없음(marker_absent)**: ESD 소자(ESDI 26·ESDD 59)는 있는데 DRC 표시층 ESD(52)가 없어서만 출력이 빈다. Calibre도 검사하지 않으므로 위반 불가로 세지 않고 열린 항목 `esd-marker-absent`로 남긴다.
- **위반 가능(possible)**: 그런 층 조합이 없다. 지금처럼 미검증(`drc-unported-rules`)으로 남는다.

이것은 규칙을 옮긴 것이 아니다. 규칙의 판정을 KLayout이 하지 않는다. 입력 층이 없다는 사실만 쓴다.

| 결과 | 수 |
| --- | --- |
| 분석한 규칙 | 활성 209개 전부(옮긴 규칙 포함) |
| 판단할 수 없어 fail closed | 1개(`SKEW`, `DRAWN SKEW`) |
| 17-pad SOP28 칩(흐름 출력 b0f6a841…)에서 미이식 64개(main b7cc6a3, 옮긴 규칙 145) | 위반 불가(소자 없음) 38개 · 표시층 없음(ESD, 열린 항목) 16개 · 위반 가능 10개 |
| 코어(흐름 출력 5d464abf…)에서 미이식 64개 | 위반 불가 54개 · 표시층 없음 0개 · 위반 가능 10개 |
| 묶음 2(SPEC 0021, 2026-11-29) 뒤 미이식 56개 | 칩: 위반 불가 38 · 표시층 없음 16 · 위반 가능 2(`2.ACT.T1`·`T2`). 코어: 54 · 0 · 2. 28-pad·v2 칩도 같은 2개 |
| 묶음 2 마무리(SPEC 0021, C15, 2026-11-29) 뒤 미이식 54개 | 칩: 위반 불가 38 · 표시층 없음 16 · 위반 가능 0. 코어: 54 · 0 · 0. 28-pad·v2 칩도 같음. `asic-drc`는 표시층 없음 16개(`esd-marker-absent`)로 여전히 unsupported |
| Calibre golden 대조(간접) | 3,248개 실행(층 제거 변형본 177개 포함), 규칙 발동 9,791쌍, 어긋남 0 |
| 직접 증거(C14, `golden/drc-vacuity-20261129`) | 층 하나를 지운 변형본 177개: 0 주장 111건 모두 Calibre 0, 칩 판정 54개 규칙 모두 근거 층을 지우면 Calibre 0. 약점 (규칙, 층) 196개 → 7개 |

## Why

미이식 규칙 상당수는 우리 칩에 없는 소자(PIP 커패시터 CAP, BJT, 다이오드 DIODE)에 걸린다. ESD 규칙 16개는 소자는 있으나 DRC 표시층이 없어 Calibre도 적용하지 않는다(아래 "ESD 표시층"). 이 규칙들을 하나씩 KLayout으로 옮기면 품이 크고, 옮겨도 우리 칩에서는 늘 0건이다. 그런데 "옮기지 않았다"는 이유만으로 asic-drc가 계속 미검증으로 남는다. 반대로 칩에 실제로 있는 층에 걸린 규칙은 옮기거나 근거를 받아야 한다. 어느 규칙이 실제로 걸릴 수 있는지를 GDS마다 자동으로 가르면, 남은 일의 범위가 정확해진다. 새 층을 쓰는 설계가 들어오면 해당 규칙이 자동으로 다시 위반 가능이 된다.

## How

### 1. deck 의존성 분석 (`scripts/asic/drc_vacuity.py`, 생성물 `verification/asic/drc-vacuity.json`)

deck의 `LAYER` 줄, 유도층(`NAME = ...`), `DMACRO`, 규칙 본문을 층 식으로 읽는다. 규칙마다 `empty_when`을 만든다. `empty_when`은 층 이름 묶음의 목록이다. 한 묶음의 층이 GDS에 모두 없으면 규칙의 출력이 빈다. 빈 목록 `[]`은 "늘 위반 가능"이다. 규칙 출력이 둘 이상이면 모든 출력이 빌 때만 규칙이 빈다.

| 연산 | 결과가 비는 조건 |
| --- | --- |
| `A AND B` | A 또는 B가 빔 |
| `A OR B`, `A XOR B` | A와 B가 모두 빔 |
| `A NOT B` | A가 빔 |
| `INTERACT`·`INSIDE`·`ENCLOSE`·`CUT`·`TOUCH`·`COIN[CIDENT] [INSIDE/OUTSIDE] EDGE`·`INSIDE EDGE`·`TOUCH [..] EDGE`·`WITH EDGE` (A에서 B로 고름) | A 또는 B가 빔 |
| 위 연산에 개수 조건(`== 0`, `< 2` 등)이 붙음, `NOT ...` 형태 전부, `OUTSIDE`, `OUTSIDE EDGE` | A가 빔(B가 비면 A가 오히려 다 남을 수 있음) |
| `INT A`, `EXT A` (한 층) | A가 빔 |
| `INT/EXT/ENC A B` (두 층) | A 또는 B가 빔(두 층의 변 짝이 없으면 측정값이 없음) |
| `SIZE`(INSIDE OF·UNDEROVER 등 포함)·`HOLES`·`DONUT`·`COPY`·`[NOT] RECTANGLE`·`[NOT] WITH WIDTH`·`[NOT] LENGTH`·`CONVEX EDGE`·`EXPAND EDGE`·`OFFGRID` | A가 빔 |
| `EXTENT` | 늘 있음. 그래서 `BULK`·`PSUB`·`PWELL`도 늘 있음 |
| `NET AREA RATIO`, `DFM PROPERTY` | 입력 층이 모두 빔(출력은 입력 층의 도형에서만 나옴. 더 좁게 보지 않음) |
| 그 밖(`DRAWN SKEW`, 모르는 낱말·옵션, 괄호 없는 연이은 중위 연산, 정의 안 된 층, 4096항 초과) | 판단 불가 → 그 규칙은 늘 위반 가능(fail closed) |

- 판단 불가는 그 규칙이 기대는 식 어디에 있어도 규칙 전체를 닫는다. 지금 deck에서는 `SKEW`(`DRAWN SKEW`) 하나뿐이고, `SKEW`는 이미 옮긴 규칙이다.
- 넓게 본 연산(`conservative`)은 `3.PL1.ANT`(`NET AREA RATIO`)와 `19.IO.W1`(`DFM PROPERTY`)이다.
- 분석 파일에는 규칙마다 `empty_when`, 근거 deck 줄(`deck_lines`: 규칙, 쓰인 유도층·LAYER·DMACRO 줄), `fail_closed`, `conservative`가 있다. deck sha256이 `drc_catalog.SOURCE_SHA`와 같을 때만 만든다. `drc_audit.py`는 실행할 때마다 키트 deck으로 분석을 다시 만들어 저장소 파일과 같은지 확인한다(다르면 실패).
- 분석은 규칙의 구현 상태를 모른다. 어느 규칙이 미이식인지는 실행할 때 `drc-rules.json`에서 읽는다. 그래서 규칙을 옮기는 PR(묶음 3 등)은 이 파일을 고칠 필요가 없다.

예(분석 파일에서):

| 규칙 | `empty_when` | 뜻 |
| --- | --- | --- |
| `15.CAP.bad1` | `[["ACTi"], ["CAP"]]` | ACT나 CAP가 없으면 위반 불가 |
| `15.CAP.bad2` | `[["CAP"], ["POLY1i", "POLY2i"]]` | CAP가 없거나, POLY1·POLY2가 둘 다 없으면 |
| `5.NSD.bad1` | `[["NSDi"]]` | `NOT INTERACT`이므로 NSD만 본다 |
| `1.PWL.bad1` | `[]` | PWELL이 PSUB(EXTENT)를 포함해 늘 있음 |

### 2. GDS 층 확인 (KLayout)

`drc_vacuity.census()`가 KLayout으로 최상위 셀 아래의 층마다 `pya.Region(cell.begin_shapes_rec(layer)).count()`를 센다. 텍스트만 있는 층은 0이다(`is_empty()`는 텍스트 때문에 틀린다. antenna 때의 사례). deck의 `LAYER NAME 번호`는 그 번호의 모든 datatype을 읽으므로 datatype을 합친다. 최상위 셀이 쓰지 않는 셀의 도형은 세지 않는다(Calibre도 `LAYOUT PRIMARY` 아래만 읽는다).

### 3. 게이트 연결

```diff
  # scripts/asic/drc_audit.py
+ analysis = drc_vacuity.validate(args.pdk)                 # 저장소 분석 = 키트 deck 분석
+ census = drc_vacuity.census([{'gds': args.gds, 'top': args.top}])[0]   # layers.json
+ vacuity = drc_vacuity.verdicts(analysis, drc_vacuity.unported(catalog), drc_vacuity.present(census))
- status = 'fail' if errors else 'incomplete'
+ status = 'fail' if errors else 'pass' if (위반 가능 0 and 표시층 없음 0 and ported 0) else 'incomplete'
+ result: layers_present, unported_impossible{규칙: 없는 층}, unported_marker_absent{규칙: ESD(52)}, unported_possible[규칙]

  # scripts/asic/flow.py
- checks['asic-drc'] = {'status': 'unsupported', 'detail': 'full NSPL rule coverage not yet qualified ...'}
+ checks['asic-drc'] = drc_decision(run_drc_audits(pdk, [코어, 칩], out))   # drc-audit-core/, drc-audit-chip/
```

- `asic-drc`: 코어와(칩 실행이면) 칩 GDS의 `drc_audit.py` 결과로 정한다. 하나라도 위반·오류면 `fail`. 모두 `pass`(구현 규칙 0건, 옮긴 규칙이 모두 verified, 미이식 규칙이 모두 위반 불가)면 `pass`. 그 밖은 지금처럼 `unsupported`이고, detail에 위반 가능 규칙 목록을 적는다. `unsupported`는 미검증 목록 `drc-unported-rules`의 `allows_checks`가 허용한다.
- 요약(`drc-audit-*/summary.md`)에 "미이식 N개: 위반 불가 M개 · 표시층 없음 E개 · 위반 가능 K개", 위반 가능 규칙 목록, 없는 층별 위반 불가·표시층 없음 규칙을 적는다.
- 표시층 없음(`marker_absent`)이 하나라도 있으면 `drc_audit.py`는 `pass`가 아니다(`incomplete`). `asic-drc` detail에도 따로 적는다. 열린 항목 `esd-marker-absent`의 `allows_checks`도 `asic-drc`다.
- 옮겼지만 Calibre 대조 전(`ported`)인 규칙이 생기면 `asic-drc`는 `unsupported`이고, `drc-unported-rules`가 이 경우도 허용한다(what에 적음, 지금 0개).
- `asic.yml`의 따로 도는 코어·칩 감사 단계는 그대로다(같은 `drc_audit.py`이므로 같은 요약이 나온다). 흐름은 감사를 한 번 더 돌린다(코어 약 3초, 칩 약 11초).

#### 변경 전

```mermaid
flowchart TD
    GDS["코어·칩 GDS"] --> AUD["drc_audit.py: 구현 145개"]
    AUD --> ST["status incomplete (늘)"]
    FLOW["flow.py"] --> DRC["asic-drc = unsupported (고정)"]
```

#### 변경 후

```mermaid
flowchart TD
    DECK["키트 DRC deck"] --> ANA["drc_vacuity.py analyze → drc-vacuity.json (추가)"]
    GDS["코어·칩 GDS"] --> AUD["drc_audit.py: 구현 145개"]
    GDS --> CEN["KLayout 층 count() → layers.json (추가)"]
    ANA --> VER["미이식 규칙: 위반 불가 / 위반 가능 (추가)"]
    CEN --> VER
    RULES["drc-rules.json 구현 상태"] --> VER
    AUD --> ST["status: fail / pass / incomplete"]
    VER --> ST
    FLOW["flow.py"] --> RUN["코어·칩 drc_audit 실행 (추가)"] --> DRC["asic-drc = fail / pass / unsupported"]
```

### 4. Calibre로 검증 (`tests/asic/test_drc_vacuity.py`)

분석이 "위반 불가"라 한 규칙을 Calibre가 그 GDS에서 낸 적이 있으면 분석이 틀린 것이다. 저장소의 Calibre golden 전부를 이것으로 대조한다. KLayout 없이 돈다.

| golden | GDS의 층을 아는 방법 | 실행 |
| --- | --- | --- |
| fixture `drc-fixtures-*`, pending `drc-unported-20261128` | `case_sha256`이 같은 fixture 정의(`drc_cases.py`, `drc_cases_pending*.py`)의 도형 층 | 1,649개(묶음 3의 `-20261128d`, C10의 `-20261128f` 포함. ANT deck fixture·Calibre 거부 제외) |
| 변형본 `drc-mutations-20261128`(695), `-20261128b`(800) | `drc-vacuity-corpus.json`의 KLayout 층 확인. `mutate.geometry_sha256`이 golden과 같은 GDS만 | 1,414개(Calibre 거부 81개 제외) |
| 칩 `chip-openflow-20261128`, `chip-openflow17-20261128`, `chip-v2-20261128`, `chip-openflow17b-20261129`(C13, 지금 흐름 출력) | 같은 파일의 층 확인. 파일 sha256이 golden과 같은 GDS만 | 8개 |

- 규칙마다 Calibre가 낸 위반 수 대신 "발동 여부"를 본다. 대상 규칙과 `other_rules`(대상 밖 규칙)를 모두 쓴다. 209개 규칙 전부를 대조한다(옮긴 규칙의 조건도 같은 분석이다).
- 결과: 발동 9,791쌍(규칙 209개, 즉 전부) 중 "위반 불가"(표시층 없음 포함)로 본 것 0. 분석이 "위반 불가"라 한 (GDS, 규칙) 쌍은 536,734개다(층 제거 변형본 포함). C10 fixture는 묶음 3과 함께 golden(`drc-fixtures-20261128f`)으로 들어와 시험에 포함된다.
- **간접 대조의 한계.** 어긋남 0은 "Calibre가 위반을 낸 실행에서 분석도 위반 가능이라 했다"만 보여 준다. "층이 없으면 0"을 직접 증명하지는 않는다. 위반이 난 실행에 늘 함께 있는 층은 틀린 조건으로 들어가도 이 대조가 잡지 못한다. 2026-11-29 리뷰가 칩에서 위반 불가인 54개 규칙에 틀린 한 층 조건 2,251개를 넣어 보니 196개를 잡지 못했다(규칙당 발동 실행 1~39회, 거의 pending 한 묶음).
- **직접 증거(C14, `golden/drc-vacuity-20261129/vacuity.json`, 2026-11-29 Calibre).** 위반이 났던 fixture에서 GDS 층 하나의 도형을 모두 지운 변형본 177개를 한 번씩 돌렸다(거부 0). 변형본 정의는 `drc_vacuity.removed_layer_case()`가 저장소 정의에서 다시 만들고 `case_sha256`으로 golden에 묶는다(파일 이름이 `golden.json`이 아닌 것은 `reliability.py check`가 KLayout fixture와 1:1로 대조하는 파일과 섞이지 않게 하려는 것). 시험 `DirectEvidenceTests`가 고정하는 것:
  - 분석이 0이라 한 (변형본, 규칙) 111건이 모두 Calibre 0이다(간접 대조와 같은 시험이 잡는다).
  - 17-pad 칩에서 위반 불가·표시층 없음인 미이식 규칙(지금 54개) 모두, 원본에서 위반이 났고 칩의 근거 층(CAP 53·BJT 56·DIODE 57·ESD 52)을 지운 변형본에서 Calibre가 0을 낸 기록이 있다(`direct_evidence`).
  - 약점 (규칙, 층)은 196개에서 7개로 줄었다(`weak_conditions`). probe 229개 중 218개는 층을 지워도 Calibre가 위반을 내 그 층이 조건이 아님을 보였다.
- **남은 7개(not_refuted probe 11개).** `17.NPN.E1`·`17.NPN.W2` 없는 NWELLi, `19.IO.S1`·`19.IO.S2` 없는 NSDi, `19.IO.W1` 없는 POLY1i, `19.IO.W2` 없는 NSDi·POLY1i. 이 층을 지우면 Calibre도 0이다. 그 층이 실제 조건이거나(예: `19.IO.W1`은 POLY1이 없으면 ESD 게이트가 없어 `NET AREA RATIO`의 출력이 빈다. 분석은 이 연산을 넓게 봐서 POLY1만으로 빈다고 하지 않는다), 지운 뒤의 도형에서만 0인 경우다. 분석은 이 조건을 쓰지 않으므로 칩 판정을 넓히지 않는다. 하지만 누가 이 조건을 잘못 넣어도 어느 대조도 잡지 못한다. 그래서 시험이 이 7개를 그대로 고정한다(조건을 바꾸면 시험을 같이 고쳐야 한다).
- **직접 증거의 범위.** 확인한 것은 시험한 fixture 도형(규칙당 한두 개)에서의 결과다. "표시층이 없으면 어떤 도형에서도 0"은 deck 식(표시층과 AND)에서 나온 판단이고, Calibre로는 그 도형들에서만 확인했다. 칩에 없는 다른 조건 층(예: `[ACTi]`)은 직접 시험 대상이 아니었다.
- **집계 수정.** 서버 세션의 첫 집계는 refuted 178·not_refuted 51이었다. 집계 스크립트가 `Count = 1  (1)`(한 자리 수 앞 두 칸)을 0으로 읽었다. `.rep`은 그대로이고, 고친 스크립트로 다시 집계한 값(refuted 218·not_refuted 11, 0 주장 111건 유지)으로 golden을 만들었다.
- **corpus 파일 확인 절차.** `drc-vacuity-corpus.json`의 층 목록은 우리 KLayout 결과이고, 해시는 GDS가 같다는 것만 묶는다. 층 목록 자체를 다시 확인하려면 기준점에서 아래 `corpus` 명령으로 다시 만들어 저장소 파일과 같은지 비교한다(다르면 기준점 PR로 고친다). 층을 더 넣는 변경은 대조를 약하게 하므로 CODEOWNERS 리뷰 대상이다.
- 묶이지 않은 golden 항목이 하나라도 있으면 시험이 실패한다(층을 모르는 실행을 조용히 빼지 않는다).
- `drc-vacuity-corpus.json`은 저장소 밖 GDS(변형본은 `--kit`으로 다시 만들 수 있다, 칩은 기준점 폴더)의 층 목록이다. golden이 아니라 우리 KLayout 결과이며, 해시로 golden에 묶인다. 다시 만드는 명령은 아래와 같다.

```sh
python scripts/asic/drc_vacuity.py analyze --pdk NSPL키트경로
python scripts/asic/drc_vacuity.py corpus \
  --mutations drc-mutations-20261128=변형본1차폴더 --mutations drc-mutations-20261128b=변형본2차폴더 \
  --chip chip-openflow-20261128=코어.gds@v_ternary8_top ... --chip chip-v2-20261128=v2칩.gds
python scripts/asic/drc_vacuity.py cross-check
python scripts/asic/drc_vacuity.py gds --gds 칩.gds --top ternary8_sop28
```

저장소 밖 결과(C10 fixture 132개)도 같은 방법으로 대조했다(아래 실행 결과). golden이 저장소에 들어오면 시험이 자동으로 포함한다.

### 5. 기록

- 대응표 DRC 행과 `drc-unported-rules`는 "옮긴 규칙 N + 이 칩에서 위반 불가 M + 위반 가능 K"로 나눠 적는다. 위반 불가는 옮긴 것이 아니다.
- CODEOWNERS: `drc_vacuity.py`, `drc-vacuity.json`, `drc-vacuity-corpus.json`.

### 파일

| 파일 | 내용 |
| --- | --- |
| `scripts/asic/drc_vacuity.py` | deck 분석, 판정, KLayout 층 확인, golden 대조(간접·직접 증거, 약점 계산), 층 제거 golden 가져오기(`import-direct`), CLI |
| `scripts/asic/drc_audit.py` | 분석 확인, 층 확인, 미이식 규칙 판정, `pass` 상태, 요약 |
| `scripts/asic/flow.py` | `asic-drc`를 코어·칩 감사로 판정(`drc_decision`, `run_drc_audits`) |
| `verification/asic/drc-vacuity.json` | 분석 결과(생성물) |
| `verification/asic/drc-vacuity-corpus.json` | 변형본·칩 GDS 층 목록(생성물) |
| `verification/reliability/**` | 대응표 DRC 행, 미검증 `drc-unported-rules`, 새 열린 항목 `esd-marker-absent`, 새 golden `golden/drc-vacuity-20261129/`(C14) |
| `tests/asic/test_drc_vacuity.py` | 연산 규칙, 표시층 없음 분류, 항 수 상한, 분석 고정, Calibre 간접 대조, C14 직접 증거·남은 약점 7개, 흐름 판정, KLayout 층 확인, `drc_audit.py` 끝까지 실행(키트·KLayout이 있을 때) |
| `.github/CODEOWNERS`, `docs/specs/*` | 새 파일 리뷰 요청, 이 SPEC |

## 합격 조건과 검증

1. 연산 규칙 시험(`OperatorTests`)이 표의 규칙과 fail closed를 지킨다.
2. 분석 파일 = 키트 deck 분석(`drc_audit.py` 실행마다, `SSC_TEST_NSPL_KIT`가 있으면 시험에서도).
3. Calibre golden 전체에서 어긋남 0, 묶이지 않은 항목 0.
4. 흐름 `run_asic --gate`(칩): 종료 코드 0. `asic-drc`는 위반 가능 규칙이 남으면 `unsupported`.
5. `baseline-guard`는 대응표·미검증 목록 변경으로 실패한다(기준점 PR, 도재겸 우회 머지).

### 2026-11-29 실행 결과 (로컬, KLayout 0.28.16, 새로 받은 저장소 사본. main b7cc6a3 병합 뒤 4d399e6)

| 명령 | 결과 |
| --- | --- |
| `drc_vacuity.py analyze` | 209개 규칙. fail closed 1(`SKEW`), conservative 2(`3.PL1.ANT`, `19.IO.W1`). 미이식 중 늘 위반 가능은 `1.PWL.bad1` 하나 |
| `drc_vacuity.py corpus` | 변형본 1,495개 모두 `geometry_sha256`이 golden과 같음, 칩 8개(C13 포함) 파일 sha256이 golden과 같음 |
| `drc_vacuity.py cross-check` | 3,248 실행(fixture·pending 1,649, 변형본 1,414, 칩 8, 층 제거 177), 발동 9,791쌍, 209개 규칙 모두 발동, 어긋남 0, 묶이지 않은 항목 0 |
| C14 직접 증거(`DirectEvidenceTests`) | 칩 판정 54개 규칙 모두 근거 층 제거 → Calibre 0, 약점 196 → 7 |
| C10 fixture | #22로 golden `drc-fixtures-20261128f`가 들어와 위 cross-check에 포함. 처음 저장소 밖에서 따로 센 수(실행 106·발동 306)는 C14와 같은 집계 실수(한 자리 수를 0으로 읽음)로 발동을 낮게 셌다 |
| `python -m unittest discover -s tests/asic`(키트 있음) | 389개 통과(건너뜀 2: #26의 칩 실행 폴더가 필요한 시험) |
| `drc_selftest.py` → `reliability.py check`, `check-pending` | 통과(verified 157 = DRC 145 + ANT 12, 불일치 0), 통과(857 = 336 정의 + 521 moved, 제외 2) |
| `run_asic.py --target chip --gate`(tools.json의 Yosys 0.33·OpenROAD를 PATH 앞에) | 종료 코드 0, 상태 incomplete. `asic-drc` unsupported(코어 위반 불가 54·표시층 없음 0·위반 가능 10, 칩 38·16·10), 감사 두 번 44초. 칩 GDS sha256 b0f6a841…(C13 Calibre 칩과 같은 파일) |
| `drc_audit.py` 코어·칩(흐름 안, 그리고 따로 한 번 더) | 둘 다 오류 마커 0, 상태 incomplete, 위반 불가 54·38, 표시층 없음 0·16, 위반 가능 10·10 |
| `baseline_guard.py --base origin/main` | 위반 5건(대응표 json·md, 미검증 목록, 새 미검증 항목 `esd-marker-absent`, CODEOWNERS). 예상 |

## 한계

- **deck 해석은 우리 판단이다.** 연산마다 "비는 조건"은 SVRF 연산의 뜻에서 정했다(위 표). Calibre 대조는 "Calibre가 발동했는데 분석이 위반 불가"인 오류만 잡는다. 분석이 너무 넓게 "위반 가능"이라 하는 것은 안전 쪽이라 잡지 않는다.
- **대조가 덮지 못하는 조건.** 간접 대조는 "발동한 실행에서 조건이 너무 강하지 않음"만 확인한다. 직접 증거(C14)는 칩 판정 54개 규칙의 근거 층과 리뷰 약점 196개 중 189개를 덮는다. 남은 것은 7개 (규칙, 층)과, 시험한 도형 밖의 일반화(deck 식에 기댐)다.
- **층 확인은 도형 유무만 본다.** 폭 0 PATH·면적 0 다각형도 "있음"으로 센다(안전 쪽). datatype을 가리지 않는다(deck과 같다).
- **늘 위반 가능한 규칙.** PWELL은 PSUB(칩 전체 EXTENT)를 포함한다. 그래서 `1.PWL.bad1`은 `empty_when`이 비어 어느 GDS에서도 위반 불가가 되지 않는다. 2026-11-29 묶음 2에서 옮겼다(SPEC 0021). 지금 미이식 규칙 중 `empty_when`이 빈 것은 없다.
- **ESD 표시층.** 키트 설계규칙 v1.1 층 표에서 ESDI(26)는 ESD 이온주입 층, ESDD(59)는 ESD 소자 drain 전극, ESD(52)는 DRC에서만 쓰는 ESD 소자 영역 표시층이다(키트 layermap·tf·LVS·ANT·PEX deck, Assura도 같은 번호). 키트 GPIO에는 26번 도형 18개, ESDD 134개(모두 26번 안), 26번 안의 게이트 268개가 있고 52번은 0개다(2026-11-29 리뷰 측정). deck의 `EACT`·`ESD_*`는 모두 `AND ESD`이므로 Calibre도 우리 게이트도 GPIO의 ESD 소자에 `19.IO.*`·`20.LU.*` 16개를 적용하지 않는다. 같은 칩의 Calibre 0건은 이 규칙을 검사한 결과가 아니다. 17-pad 칩·28-pad 칩·v2 칩 두 판 모두 26·59는 있고 52는 없다. 그래서 이 16개는 소자가 없는 CAP·BJT·DIODE 규칙과 나눠 표시층 없음으로 보고, 열린 미검증 항목 `esd-marker-absent`로 남긴다(닫는 근거: 운영기관 답, 또는 52 표시층을 넣은 판의 Calibre 결과). 참고로 26번을 ESD로 보고 KLayout으로 비슷한 검사를 하면 GPIO에서 0건이었다(Calibre 근거 아님, 리뷰).

## RFC 확인

RFC 0001의 연산·통신·오류·리셋 규칙과 정답 모델은 바꾸지 않는다. RTL을 바꾸지 않고 검사 판정만 더한다.

RFC 0002 DOC01~DOC04에 따라 이 문서는 구현 계획과 결과 기록이며 제작 규약을 정하지 않는다. "위반 불가"는 키트 deck의 식과 GDS의 층 유무에서 나온 판단이며 Calibre 실행 결과가 아니다. 제출 승인도 아니다. 사실(Calibre 결과, 층 수)과 구현 판단(연산의 비는 조건)을 나눠 적었다. PR01·AUTO01에 따라 기능 브랜치에서 PR로 검토받고, 기준 파일 변경은 SPEC 0019대로 도재겸이 근거를 확인한 뒤 우회 머지한다.
