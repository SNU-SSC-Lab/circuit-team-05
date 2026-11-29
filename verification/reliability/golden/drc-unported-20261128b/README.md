# 묶음 2 규칙·전역 입력 플래그 fixture Calibre golden (pending, 2026-11-28, C10)

아직 KLayout으로 옮기지 않은 묶음 2 규칙(EXTENT, NWELL strap, tap 거리)과 deck 전역 입력 플래그(OFFGRID·ACUTE·NONSIMPLE)의 fixture 34개를 Calibre로 한 번씩 검사한 결과다. 첫 pending golden `../drc-unported-20261128/`과 같은 형식이다(`meta.pending` = `true`). 대응표의 `drc-unported` 칸 근거이고, 묶음 2를 옮길 때 판정을 맞춰 볼 기준이다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 이 golden이 하는 일

- 규칙은 KLayout 구현이 없다. `reliability.py check`는 이 파일을 건너뛴다.
- `python scripts/asic/reliability.py check-pending`이 정의(`scripts/asic/drc_cases_pending.py`의 `C10` 그룹)와 이 golden이 1:1인지 확인한다. 같은 이름·`case_sha256`·규칙이어야 하고, Calibre가 판정한 32개는 정의의 `fail`과 같아야 한다. Calibre가 거부한 2개는 사유가 붙은 제외다.
- 전역 플래그 15개는 규칙이 아니라서 옮기지 않는다. `tests/asic/test_drc_geometry.py`의 `GlobalFlagTests`가 KLayout 입력 검사와 이 golden의 `runtime_warnings`·거부를 PR마다 대조한다.
- 묶음 2 규칙을 옮기면 그 fixture를 `drc_cases.py`로, 이 golden의 항목을 새 fixture golden 폴더로 옮긴다(기준점 PR, `drc_cases_pending.py` 설명과 같음).

## 실행 조건

C10 묶음(132개)의 DRC deck 실행 중 34개다. 조건은 `../drc-fixtures-20261128g/README.md`와 같다(Calibre `v2023.4_17.10`, 키트 DRC deck 무수정 sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`, header는 최상위 셀 이름만 바꿈, GDS 하나마다 한 번, 입력 묶음 `c10-fixtures.tar.gz` sha256 `245189d6e12a77ea2414c6e105dd7e16638c7eba09906b3ddd68d9c831cecc67`). 전역 플래그는 RULECHECK가 아니라서 `.rep` RUNTIME WARNINGS 중 그 플래그 줄 수로 셌다.

정의는 `scripts/asic/drc_cases_pending_c10.py`(저장소 밖 C10 생성기를 옮긴 것, `math.ceil` 한 곳만 `-math.floor(-x)`로 바꿈)이다. 132개 모두 `case_sha256`이 묶음 manifest와 같다.

## 결과

Calibre: 위반(또는 경고) 21, 없음 11, 입력 거부 2. 정의의 가설과 다른 것은 거부 2개뿐이다(가설은 "경고 또는 거부").

### 묶음 2 규칙 (19)

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0031`·`0032` NMOS가 도형 끝, 틀 없음 / CHIPBOUNDARY 틀 (`2.ACT.E4`) | 위반 / 없음 | `BULK = SIZE EXTENT BY 0.01`. 틀이 있으면 기판이 NMOS를 둘러싼다 |
| `0033` 63층(deck에 없는 층) 먼 상자 | 위반 | **EXTENT는 deck에 없는 층을 넣지 않는다** |
| `0034` 42층(deck에 선언만 하고 쓰지 않는 층) 먼 상자 | 위반 | **EXTENT는 선언만 한 층도 넣지 않는다**. KLayout의 지금 근사(`top bbox + 0.01`, `drc_geometry.py`)는 두 경우 모두 넣으므로, 묶음 2를 옮길 때 고쳐야 한다 |
| `0035`·`0036` PTAP가 도형 끝 (`2.ACT.E5`) | 위반 / 없음 | 같은 EXTENT |
| `0037` NWELL 고리 = 도형 범위, 안쪽 tap (`1.PWL.bad1`) | 위반 | seal ring 꼴. 고리 바깥 0.01 µm 기판 띠에 tap이 없다(`../sealring-20261128/`) |
| `0038` 210 µm 틀 구석 tap 하나 | 없음 | 넓은 기판도 tap 하나면 된다 |
| `0039`·`0040` 도형 범위를 가르는 NWELL 벽 (`2.ACT.T2`) | 없음 / 없음 | 0.01 µm 통로로 이어진 기판도 한 영역 |
| `0041`·`0042` 벽 우회 경로 95 / 45, 직선 23 | 위반 / 없음 | 거리는 경로(성장)로 잰다 |
| `0043`·`0044` ㄷ자 NWELL 직선 41·경로 100 / 경로 45 (`2.ACT.T1`) | 위반 / 없음 | 같음 |
| `0045`·`0046` 대각선 PMOS L∞ 41 / 45 (유클리드 58 / 63.6) | 없음 / 위반 | 팔각(L∞에 가까운) 성장 |
| `0047`~`0049` strap이 CONT에 변만 닿음, 간격 1.24 (`S.1`·`S.2`), 3.99 (`S.2`) | 없음 · 위반 · 위반 | 변만 닿은 strap은 NWELL을 같은 넷으로 잇지 않는다 |

### 전역 입력 플래그 (15)

| fixture | Calibre | KLayout(`drc_geometry.drawn_flags`) |
| --- | --- | --- |
| `0074`~`0077` 0.005 µm 어긋난 PHRI·NODRC·NODRC 아래 MET1·기판 안 PWELL | OFFGRID 경고 4씩 | 같은 꼭짓점 4개를 OFFGRID로 보고 입력 오류(OFFGRID_* 규칙이 잡지 않는 곳) |
| `0078`~`0080` 89.86° 꼭짓점, 가는 가시, 30° 쐐기 | ACUTE 경고 1·1·2 | ACUTE 1·1·2, 입력 오류 |
| `0103` 오목 예각 V홈 | ACUTE 경고 1(홈 끝) | **처음 0(놓침)**. 오목 꼭짓점도 두 변이 90° 아래로 만나면 ACUTE로 세도록 고쳤다. 지금 1, 입력 오류 |
| `0104` 예각으로 꺾인 PATH | ACUTE 경고 3, OFFGRID 경고 4 | ACUTE 2, `OFFGRID_MET1` 규칙 발동, 입력 오류 |
| `0085` 같은 방향 자기 교차, `0106` 같은 방향 keyhole | `Non-simple boundary` 경고 1, 판정함 | 경고 없이 판정(SPEC 0023). verified 규칙 판정은 Calibre와 같다 |
| `0086` keyhole 슬릿, `0105` 스스로 건너는 PATH | 경고 없음 | 판정 |
| `0107`·`0108` 반대 방향 고리의 꼭짓점·변 맞닿음 | 입력 거부(`Non-orientable boundary`) | 입력 오류(자기 교차) |

- `0104`·`0105`는 GDS PATH 요소다. `drc_fixture_test.py`와 `GlobalFlagTests`가 같은 방식(`DPath`, 끝 flush)으로 쓴다.
- `0104`의 PATH 외곽은 두 도구가 다르다. 예각으로 꺾인 바깥 모서리를 KLayout은 자르고((10.5, −0.5)–(10.686, 0.171)), Calibre는 (11.805, −0.5)까지 늘린다. 그래서 ACUTE 점 수가 3 대 2다. 안쪽 예각 꼭짓점은 양쪽이 같으므로 입력 오류 여부는 같다. 예각 PATH의 외곽 길이를 재는 규칙은 이 차이를 물려받을 수 있지만, 흐름은 ACUTE를 입력 오류로 막는다.
- C10 GDS 128개에 verified 규칙 136개를 모두 돌려 대상 밖 발동을 비교했다. 이 34개의 GDS를 포함해 13,408 판정이 모두 Calibre와 같다(`../drc-fixtures-20261128g/README.md`).

## 만든 방법

`results/out/drc/calibre_counts.csv`에서 이 34개 줄을 고르고, `drc_cases_pending.records()`의 `C10` 그룹으로 `{"records": [{gds, rule, case_sha256}]}`를 만들어 `reliability.import_calibre`에 넣었다. 거부 사유는 같은 실행의 Calibre 로그 첫 `ERROR:` 줄이다. 항목마다 `group`(`C10`)·`deck`(`DRC`)을, RUNTIME WARNINGS가 있는 11개에는 `runtime_warnings`(경고 원문)를 더했다. `meta.pending`을 `true`로 두었다. 만든 뒤 `check-pending`으로 891 대 891(앞 묶음 857 + 이 34) 일치를 확인했다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
