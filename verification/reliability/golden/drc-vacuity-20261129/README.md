# DRC 층 부재 판정의 직접 증거 Calibre golden (2026-11-29, C14)

SPEC 0025의 층 부재 판정(`scripts/asic/drc_vacuity.py`)이 "이 층이 없으면 규칙이 위반을 낼 수 없다"고 한 조건을 Calibre로 직접 확인한 결과다. 위반이 났던 fixture에서 GDS 층 하나의 도형만 모두 지운 변형본 177개를 Calibre에 한 번씩 돌렸다. 이 폴더의 `vacuity.json`은 상용 도구 출력(규칙별 위반 수)에서만 만들었고, 손으로 고치지 않는다.

파일 이름이 `golden.json`이 아닌 것은 일부러다. `reliability.py check`·`check-pending`은 `golden.json`을 KLayout fixture 판정과 1:1로 대조하는데, 이 변형본들은 KLayout 시험 fixture가 아니다. `drc_vacuity.golden_runs()`만 `*/vacuity.json`을 읽는다. 항목의 형식은 fixture golden과 같다.

## 실행 조건

| 항목 | 값 |
| --- | --- |
| 실행일 | 2026-11-29 |
| 도구 | Calibre `v2023.4_17.10` |
| DRC deck | 키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f` |
| header | 키트 `drc_header.cal`(sha256 `de7ad440…30ce`)에서 최상위 셀 이름만 `fixture`로 바꿈. `DRC MAXIMUM RESULTS ALL` |
| 실행 방식 | GDS 하나마다 Calibre 1회(177회, 모두 종료 코드 0, 입력 거부 0) |
| 입력 묶음 | `c14-fixtures.tar.gz` sha256 `bb11df0663c101e732a1217dfee86756b8998bb5f74f0ec3059230c0b5e5bee5`, `manifest.json` sha256 `bf9126df…0a02` |
| 집계 | `calibre_counts.csv` sha256 `4c02d292a5be675f01cb317d84523ae4c7e55c0b648fad841873202278461efb` |

서버 이름·주소·계정·경로와 원본 로그는 공개 저장소에 넣지 않는다(SPEC 0019).

## 변형본

- 원본은 저장소의 fixture 정의(`drc_cases.py`, `drc_cases_pending*.py`)이고, 2026-11-28 Calibre golden에서 그 규칙이 위반을 낸 것이다.
- 변형본 = 원본 정의에서 `removed_layer`의 도형을 모두 뺀 것. `drc_vacuity.removed_layer_case()`가 같은 정의를 다시 만들고, 그 `case_sha256`이 이 파일의 값과 같을 때만 대조에 쓴다(`source_case_sha256`이 원본).
- 두 가지 목적이다.
  - **표시층·조건 층 제거.** 분석이 그 층이 없으면 0이라 하는 규칙(0 주장)이 Calibre에서도 0인지. 17-pad 칩에서 위반 불가·표시층 없음인 54개 규칙 모두, 칩의 근거 층(CAP 53·BJT 56·DIODE 57·ESD 52)을 지운 변형본이 있다.
  - **약점 확인.** 리뷰가 찾은 196개 (규칙, 층): 그 층이 위반이 난 실행에 늘 있어서, 분석에 그 층을 틀린 조건으로 넣어도 간접 대조가 잡지 못하는 경우다. 층을 지워도 Calibre가 위반을 내면 그 층은 조건이 아니다.

## 결과

| 확인 | 결과 |
| --- | --- |
| 0 주장 (변형본, 규칙) | 111건 모두 Calibre 0 |
| 약점 probe | 229개 중 218개는 층을 지워도 Calibre가 위반을 냄(그 층은 조건이 아님이 확인됨), 11개는 0 |
| 남은 약점 (규칙, 층) | 196개 → 7개: `17.NPN.E1`·`17.NPN.W2`(NWELLi), `19.IO.S1`·`19.IO.S2`(NSDi), `19.IO.W1`(POLY1i), `19.IO.W2`(NSDi, POLY1i) |

- 남은 7개는 Calibre도 그 층을 지우면 0을 낸 경우다. 그 층이 실제 조건이거나(예: `19.IO.W1`은 POLY1이 없으면 ESD 게이트가 없어 NET AREA RATIO의 출력이 빈다. 분석은 이 연산을 넓게 봐서 POLY1만으로는 빈다고 하지 않는다), 지운 뒤의 도형에서만 우연히 0인 경우다. 어느 쪽이든 분석은 이 조건을 쓰지 않으므로 안전 쪽이지만, 간접 대조로는 여전히 가를 수 없다.
- 처음 집계(서버 세션)는 refuted 178·not_refuted 51이었다. 집계 스크립트가 `Count = 1  (1)`처럼 공백이 두 칸인 한 자리 수를 0으로 읽었기 때문이다. Calibre `.rep`은 그대로이고, 고친 스크립트로 다시 집계한 값이 위 표와 `calibre_counts.csv`다.

## `vacuity.json` 형식

- `meta`: 위 실행 조건.
- `fixtures[]`: `gds`, `rule`(대상 규칙), `label`, `fail`(분석이 대상 규칙을 0이라 하면 false, 확인용이면 null), `case_sha256`(변형본 정의), `source_case_sha256`(원본 정의), `removed_layer`(GDS 층 번호), `calibre`(`fired`/`clean`/`refused`), `target_count`, `other_rules`(규칙 이름: 위반 수), `calibre_exit`.

## 만든 방법

```
python scripts/asic/drc_vacuity.py import-direct --manifest manifest.json --counts calibre_counts.csv \
  --meta meta.json --out verification/reliability/golden/drc-vacuity-20261129/vacuity.json
```

`manifest.json`·`calibre_counts.csv`·`meta.json`과 원본 `.rep`은 저장소 밖에 보관한다. `import-direct`는 기존 파일을 덮어쓰지 않는다.
