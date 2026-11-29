# 묶음 2 해석 확인 fixture Calibre golden (2026-11-28, C10)

묶음 2 규칙의 해석(기판 범위 `EXTENT`, MET1 strap이 tap contact에 맞닿기만 한 경우)을 정하려고 받은 C10 fixture 중 이번에 옮긴 규칙의 11개다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. fixture 정의는 `scripts/asic/drc_cases.py`의 끝(`1126`~`1136`, C10 생성기 출력을 그대로 적은 dict)이다. 이식 내용은 SPEC 0021(`docs/specs/0021-drc-port-batch1.md`, 묶음 2 절)에 있다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C10 묶음(132개)의 Calibre 실행 결과다. 처음에는 pending golden `../drc-unported-20261128b/golden.json`(묶음 2 규칙 19개 + 전역 입력 플래그 15개)에 있었다.
- `1.NWL.S.1`·`1.NWL.S.2`·`1.PWL.bad1`·`2.ACT.E4`·`2.ACT.E5`를 KLayout으로 옮기면서 그 파일에서 이 규칙들의 항목 11개를 순서·내용 그대로 이 파일로 옮겼다. 원본 파일은 고치지 않았다. 원본 파일 sha256(줄 끝 LF)은 `meta.moved_from_sha256` = `7130732538e3809434c851b450c3edcefa410ce042f761c201ac4573683d729a`이다.
- 새 Calibre 실행은 없다. 도구(`v2023.4_17.10`), DRC deck(키트 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`), header, 실행 방식, 입력 묶음(`c10-fixtures.tar.gz` sha256 `245189d6e12a77ea2414c6e105dd7e16638c7eba09906b3ddd68d9c831cecc67`)은 원본 README와 같다.
- 같은 pending golden의 `2.ACT.T1`·`2.ACT.T2` 8개(`0039`~`0046`)와 전역 입력 플래그 15개는 그대로 남는다. `check-pending`은 이 11개를 `moved`로 센다(조건은 `../drc-fixtures-20261128h/README.md`와 같다).

## 결과

Calibre: 위반 7, 위반 없음 4, 입력 거부 0. 가설과 다른 것은 없다(고친 정의 0).

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0031`·`0032` NMOS가 도형 끝, 틀 없음 / CHIPBOUNDARY 틀 (`2.ACT.E4`) | 위반 / 없음 | `BULK = SIZE EXTENT BY 0.01`. 틀이 있으면 기판이 NMOS를 둘러싼다 |
| `0033` 63층(deck에 없는 층) 먼 상자 | 위반 | EXTENT는 deck에 없는 층을 넣지 않는다 |
| `0034` 42층(선언만 하고 쓰지 않는 층) 먼 상자 | 위반 | EXTENT는 Calibre가 읽는 층만 본다. KLayout도 `DRAWN_LAYERS`(Calibre가 읽는 층) 다각형의 범위로 바꿨다. 예전 근사(`top bbox`)는 이 층과 텍스트 라벨도 넣었다 |
| `0035`·`0036` PTAP가 도형 끝 (`2.ACT.E5`) | 위반 / 없음 | 같은 EXTENT |
| `0037` NWELL 고리 = 도형 범위, 안쪽 tap (`1.PWL.bad1`) | 위반 | 고리 바깥 0.01 µm 기판 띠도 PWELL 한 조각이라 tap이 있어야 한다(v2 seal ring 칩의 Calibre 1건과 같은 꼴) |
| `0038` 210 µm 틀 구석 tap 하나 | 없음 | 넓은 기판도 tap 하나면 된다 |
| `0047`~`0049` strap이 tap contact에 변만 닿음, 간격 1.24(`S.1`·`S.2`), 3.99(`S.2`) | 없음 · 위반 · 위반 | 변만 닿은 MET1–CONT는 잇지 않는다(antenna의 C10 `0109`~`0112`와 같은 결과). KLayout은 SPEC 0020의 연결 코드(`drc_antenna.touch_links`)를 그대로 쓴다 |

## KLayout 대조 (2026-11-29, KLayout 0.28.16)

- 5개 규칙 모두 `match`. 11개 모두 대상 규칙 발동 여부가 Calibre와 같다. 대상 밖 규칙 발동도 같다.
- EXTENT를 고치기 전 근사(`top bbox + 0.01`)로 돌리면 `0033`·`0034`만 0건이 되어 Calibre와 다르다(먼 상자가 기판을 넓힘). `drc_cases.py`의 다른 DRC fixture(Calibre golden이 있는 1,009개 중 나머지)에서는 `2.ACT.E4`·`E5`·`1.PWL.bad1` 판정이 두 방식에서 같다. 고친 코드는 11개 모두 Calibre와 같다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
