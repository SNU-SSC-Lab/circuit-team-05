# DRC 묶음 1·4 해석 확인 fixture Calibre golden (2026-11-28, C10)

묶음 1(금속·via·PAD)과 묶음 4(POLY2 저항) 이식에서 "Calibre 정답이 없어 해석을 확정하지 못했다"고 남긴 도형 42개를 Calibre로 한 번씩 검사한 결과다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. fixture 정의는 `scripts/asic/drc_cases.py`의 끝부분(C10 블록)이다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C10 묶음(132개: DRC deck 109, ANT deck 23)의 Calibre 실행 결과 중 묶음 1 규칙 31개와 묶음 4 규칙 11개다.
- 같은 묶음의 나머지는 다른 곳에 있다.
  - ANT deck 23개: `../ant-fixtures-20261128b/`.
  - 묶음 2 규칙 19개와 전역 입력 플래그(OFFGRID·ACUTE·NONSIMPLE) 15개: pending golden `../drc-unported-20261128b/`.
  - 묶음 3 규칙 33개: 묶음 3(PR #22)의 fixture golden.
- 정의는 저장소 밖 C10 생성기(`cases_c10.py`)에서 만들었다. 전체 132개는 `scripts/asic/drc_cases_pending_c10.py`에 그대로 있다(`math.ceil` 한 곳만 `-math.floor(-x)`로 바꿈). `drc_cases.py`의 C10 블록은 그중 이 42개와 ANT 23개를 만드는 코드다. 이 파일이 쓸 수 없는 것(lambda, `math`)만 바꿨다. 그래서 `case_sha256`이 Calibre가 읽은 GDS의 정의와 같다.
- `gds`는 Calibre가 읽은 C10 이름(`0000`~`0102`)이다. 저장소 selftest의 fixture 번호와는 다르다. 대조는 `case_sha256`으로 한다.

## 실행 조건

| 항목 | 값 |
| --- | --- |
| 실행일 | 2026-11-28 |
| 도구 | Calibre `v2023.4_17.10` |
| DRC deck | 키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`(`scripts/asic/drc_catalog.py`의 `SOURCE_SHA`). `drc_header.cal` sha256 `de7ad440618c6b07d8efd80c329d26273ab4a04cf82337da16217c2f960230ce` |
| header | 키트 `drc_header.cal`에서 최상위 셀 이름만 `fixture`로 바꿈. `DRC MAXIMUM RESULTS ALL` |
| 실행 방식 | fixture GDS 하나마다 `calibre -drc -hier header.cal` 한 번 |
| 입력 묶음 | `c10-fixtures.tar.gz` sha256 `245189d6e12a77ea2414c6e105dd7e16638c7eba09906b3ddd68d9c831cecc67` |
| 결과 수 | `.rep`의 평면 결과 수. 판정은 대상 규칙의 발동 여부만 쓴다 |

결과 파일(`calibre_counts.csv`·`warnings.tsv`·`refused.tsv`)과 정의 파일의 sha256은 `meta`에 있다. 원본 `.rep`·`.db`·로그·GDS는 저장소 밖 근거 묶음에 보관한다.

## 결과

Calibre: 위반 21, 위반 없음 20, 입력 거부 1(`0011`, dbu 0.01: `Rule file precision 1000 is not consistent with database precision 100`).

| 규칙 | fixture | 규칙 | fixture |
| --- | --- | --- | --- |
| `8.MET1.S2` | 14 | `14.PL2PR.W` | 2 |
| `9.VIA1.E1` | 5 | `14.PL2PR.L` | 3 |
| `9.VIA1.E2` | 4 | `14.PL2PR.S2` | 1 |
| `9.VIA1.S2` | 3 | `14.PL2PR.E2` | 3 |
| `13.PAD.P` | 4 | `14.PL2PR.bad2`·`bad3` | 1·1 |
| `8.MET1.S1` | 1(거부) | | |

가설과 Calibre가 다른 것은 1개다. 정의의 `fail`을 Calibre 판정으로 고쳤고, Calibre가 읽은 정의의 해시는 `run_case_sha256`, 고친 이유는 `correction`에 있다.

| fixture | 가설 | Calibre | 정한 것 |
| --- | --- | --- | --- |
| `0072-14.PL2PR.L-…-L-bent-body-cut-ends-perpendicular` | 위반 | 위반 없음 | ㄱ자 저항의 서로 수직인 두 끝 변을 `INT F < 4.0`이 재지 않는다. KLayout도 0 |

### 해석을 정한 fixture

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0012`~`0015` 대각선 목 | 0·0·0·2 | WITH WIDTH는 정사각형 열림처럼 동작한다. 꼭짓점 7.07 µm 떨어진 목도 넓은 금속(UP10)이다 |
| `0016`~`0020` 45° 사각형·평행사변형 | 0·0·1·0·0 | 45° 넓은 금속도 같은 방식. `0017`~`0020`은 ACUTE 경고(`runtime_warnings`)와 함께 판정됐다 |
| `0021-8.MET1.S2-…-hole-in-tail-0.9-from-cut` | 위반 없음 | 두 층 `EXT MET1UP10 MET1`은 MET1 안에 있는 UP10 변(넓은 판과 꼬리 사이의 WITH WIDTH 경계)을 재지 않는다. **KLayout은 1을 냈다(더 잡음). `drc_geometry.py`를 고쳐 0이 됐다** |
| `0022`~`0027` 경계에 닿은 via | 꼬리 E1만, 판 E2만, 0.6 떨어지면 둘 다 없음 | 겹친 변(둘러싸기 0)도 OVERLAP으로 잰다 |
| `0028`·`0029` 넓은 판 꼭짓점 맞닿음 | 위반 | SINGULAR |
| `0005`·`0030` 팔각 PAD, PAD 꼭짓점 맞닿음 | 위반 없음 | OVERUNDER가 135° 모서리와 맞닿은 꼭짓점 옆을 채우지 않는다 |
| `0008`·`0009` via 배열 간격 0.40·0.41 | 없음·위반 | 0.40은 UNDEROVER 2.4로 사라진다(정확히 4.8 µm) |
| `0081`~`0084` LVSD가 RES 밖으로 나온 고저항 | 2·0·1·1 | NHRI가 있으면 `PHRES_DEF` 경로로 규칙이 걸린다 |
| `0099`~`0101` 45° 저항 | 0·1·1 | 45° 변에서도 `WITH WIDTH < 2`·`INT F < 4`가 수직 거리로 잰다 |

## KLayout 대조 (2026-11-28, KLayout 0.28.16)

`reliability.py check`가 PR마다 하는 대조와 같다.

```
python scripts/asic/drc_selftest.py --out 폴더
python scripts/asic/reliability.py check --selftest 폴더/selftest.json --out 결과폴더
```

- 12개 규칙 모두 `match`. Calibre가 판정한 41개 모두 대상 규칙 발동 여부가 같다. `0011`은 사유가 붙은 제외다(KLayout도 `dbu cannot represent`로 입력 오류).
- 처음 대조에서 `0021` 하나가 달랐다(KLayout 1, Calibre 0). `separation_unshielded` 검사가 UP10 변 중 MET1 안에 있는 변이 만든 쌍을 버리도록 고쳤다(`drc_geometry.py`). 놓친 쪽(Calibre 위반, KLayout 0)은 없었다.
- 같은 C10 GDS 128개(DRC 106 + ANT 22, Calibre가 읽은 것)에 verified 규칙 136개를 모두 돌려 대상 밖 발동까지 비교했다. 13,408 판정이 모두 Calibre와 같다(둘 다 위반 또는 둘 다 없음).
- 마커 수는 다를 수 있다(예: `0009` KLayout 41, Calibre 1). 판정에는 쓰지 않는다.

## 만든 방법

`results/out/drc/calibre_counts.csv`에서 이 42개 줄을 고르고, `drc_cases.py`의 정의 해시로 `{"records": [{gds, rule, case_sha256}]}`를 만들어 `reliability.import_calibre`에 넣었다. 거부 사유는 같은 실행의 Calibre 로그 첫 `ERROR:` 줄이다. 항목마다 `group`(`C10`)·`deck`(`DRC`)을 더했다. 고친 1개에는 `run_case_sha256`·`correction`을, RUNTIME WARNINGS가 있는 4개에는 `runtime_warnings`(경고 원문)를 더했다. 나머지 형식은 `../drc-fixtures-20261128b/golden.json`과 같다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
