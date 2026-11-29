# 키트 ANT deck 해석 확인 fixture Calibre golden (2026-11-28, C10)

antenna 이식(`scripts/asic/drc_antenna.py`)에서 "Calibre 정답이 없어 해석을 확정하지 못했다"고 남긴 도형 23개를 Calibre ANT deck으로 한 번씩 검사한 결과다. 대응표(`../../table.json`)의 `antenna` 칸 근거 중 하나다. 첫 golden은 `../ant-fixtures-20261128/`(102개)이다. fixture 정의는 `scripts/asic/drc_cases.py`의 끝부분(C10 블록)이다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C10 묶음(132개)의 ANT deck 실행 23개다. 같은 묶음의 DRC deck 결과는 `../drc-fixtures-20261128g/`와 pending golden `../drc-unported-20261128b/`에 있다.
- 정의는 저장소 밖 C10 생성기(`cases_c10.py`)에서 만들었다. 전체는 `scripts/asic/drc_cases_pending_c10.py`에 그대로 있고, `drc_cases.py`의 C10 블록이 같은 정의를 만든다. `case_sha256`은 Calibre가 읽은 GDS의 정의와 같다(고친 1개는 아래).
- `gds`는 Calibre가 읽은 C10 이름(`0109`~`0131`)이다. 대조는 `case_sha256`으로 한다.

## 실행 조건

| 항목 | 값 |
| --- | --- |
| 실행일 | 2026-11-28 |
| 도구 | Calibre `v2023.4_17.10` |
| ANT deck | 키트 `Calibre/ANT/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal` 무수정, sha256 `80dc257e6778121ab9a61a444d0e82c79999dc785d8e6aa5a6a2a5318c7b94b5`(`drc_antenna.ANT_SOURCE_SHA`). `ant_header.cal` sha256 `daf865edfa254a6ca9c3883365e3f28130da0f78c66c9fd568d574ca54247a67` |
| header | 키트 `ant_header.cal`에서 최상위 셀 이름만 `fixture`로 바꿈. `DRC MAXIMUM RESULTS ALL` |
| 실행 방식 | fixture GDS 하나마다 `calibre -drc -hier header.cal` 한 번 |
| 입력 묶음 | `c10-fixtures.tar.gz` sha256 `245189d6e12a77ea2414c6e105dd7e16638c7eba09906b3ddd68d9c831cecc67` |

## 결과

Calibre: 위반 15, 위반 없음 7, 입력 거부 1(`0129`, dbu 0.0005: `Rule file precision 1000 is not consistent with database precision 2000`).

| 무엇을 가르나 | fixture | Calibre | 정한 것 |
| --- | --- | --- | --- |
| 다이오드 CONT가 M1에 변만 닿음 / 꼭짓점만 닿음 | `0109` / `0111` | 위반 / 위반 | `CONNECT MET1 ALL_SD BY CONT`는 맞닿기만 한 CONT로 잇지 않는다 |
| 큰 게이트의 poly CONT가 M1에 변만 닿음 | `0112` | 위반 | `CONNECT MET1 POLY BY CONT`도 같다(큰 게이트가 넷에 안 들어가 비율이 그대로) |
| 대조: 겹침 | `0110`, `0113` | 위반 없음 | 겹치면 잇는다 |
| VIA1 둘이 M1 아래 변에 맞닿음 | `0114` | 위반(11) | `CONNECT VIA1 MET1`(BY 없음)은 변이 맞닿은 VIA1도 넷에 넣는다. **가설(위반 없음)과 달라 정의를 고침** |
| 대조: VIA1 11개 모두 M1 위 | `0115` | 위반(11) | |
| 같은 층 M1 두 조각이 꼭짓점으로만 닿음 | `0116` | 위반 | 꼭짓점만 닿은 같은 층 다각형은 한 도체가 아니다. **KLayout은 0이었다(놓침). 고쳤다** |
| POLY 점퍼로만 이어진 다이오드 둘(0.12 µm² × 2) | `0117`~`0128` | ANT_02_x·05_1은 비율과 무관하게 위반. ANT_03_x·06_01은 비율이 한계를 넘을 때만 위반 | 다이오드 넓이를 CONNECT MET1 POLY 앞(02_x·05_x)과 뒤(03_x·06_0x)에서 판정한다. deck 순서 그대로다 |
| dbu 0.0005 | `0129` | 입력 거부 | KLayout도 입력 오류(`differs from the ANT deck PRECISION`) |
| 게이트 둘이 M1/VIA1 공유 | `0130`, `0131` | 위반 없음 | 게이트 넓이를 넷 전체로 더한다 |

가설과 다른 1개는 정의의 `fail`을 Calibre 판정으로 고쳤다. Calibre가 읽은 정의의 해시는 `run_case_sha256`, 이유는 `correction`에 있다.

## KLayout 쪽을 Calibre에 맞춘 것 (`drc_antenna.py`)

처음 대조(2026-11-28, `origin/main`의 `drc_antenna.py`)에서 23개 중 18개가 같았다.
- `0116`: KLayout 0, Calibre 위반. 놓친 쪽이다. KLayout이 꼭짓점만 닿은 M1 두 조각을 한 도체로 이었다.
- `0109`·`0111`·`0112`·`0114`: KLayout은 "맞닿기만 한 연결"을 입력 오류로 판정하지 않았다(fail closed). Calibre는 판정했다.

Calibre 결과대로 넷을 다시 만들었다.
- 같은 층: 겹치거나 변을 공유하면 한 도체다. 꼭짓점만 닿으면 따로다.
- `CONNECT MET1 x BY CONT`: CONT가 MET1과 넓이를 가지고 겹친 곳에서만 잇는다. 변·꼭짓점 맞닿음은 잇지 않는다.
- `CONNECT a b`(BY 없음, `GATE POLY`·`VIA1 MET1`·`VIA2 MET2`): 겹치거나 변을 공유하면 잇는다.
- KLayout 추출기는 맞닿은 도형을 모두 잇는다. 그래서 CONT가 MET1에 닿기만 한 곳이 있으면 CONT–MET1은 겹침을 1 dbu 줄인 연결 도형으로만 잇는다. 꼭짓점만 닿은 도형이 있는 층은 그 층을 1 dbu 줄인 core로 이어, 그런 두 도형이 이어지지 않게 한다. 나머지는 그린 그대로 직접 잇는다.

아직 Calibre 근거가 없어 입력 오류로 남긴 것(fail closed):
- CONT–MET1 밖 `BY` 쌍(VIA1–MET1·MET2, VIA2–MET2·MET3, CONT–POLY·ALL_SD·CONT_ANTENNA)의 변·꼭짓점 맞닿음. 근거는 CONT–MET1 세 개(`0109`·`0111`·`0112`)뿐이다.
- `CONNECT a b`(BY 없음)에서 a와 b가 꼭짓점으로만 닿은 곳.
- 연결 도형을 쓸 때 너비 2 dbu보다 얇은 CONT–MET1 겹침, 꼭짓점 맞닿음이 있는 층에서 core를 끊거나 없애는 너비 2 dbu 이하 부분.
- deck 층 번호의 datatype 0이 아닌 도형(이전과 같음).

## KLayout 대조 (2026-11-28, KLayout 0.28.16)

```
python scripts/asic/drc_selftest.py --out 폴더
python scripts/asic/reliability.py check --selftest 폴더/selftest.json --out 결과폴더
```

- 고친 뒤 Calibre가 판정한 22개 모두 대상 검사 발동 여부가 같다. `0129`는 사유가 붙은 제외다.
- 22개 GDS 각각에 12개 검사를 하나씩 따로 돌려 대상 밖 발동도 비교했다. 검사별 단독 실행 기준으로 264 판정이 모두 같다. `0114`는 12개 검사를 함께 돌리면 입력 오류다(VIA1–MET1이 `ANT_02_2` 등에서는 `BY` 쌍이라 변 맞닿음의 근거가 없다).
- 그래서 흐름(코어·칩에 12개 검사를 함께 실행)에서는 `0114` 같은 VIA1 변 맞닿음이 판정되지 않고 입력 오류로 끝난다.
- 첫 golden 102개도 그대로 102개 모두 같다.
- 마커 수는 다르다. KLayout은 위반 넷 하나를 1개로, Calibre는 결과 다각형 수로 센다(예: `0114` Calibre 11, KLayout 1).

## 칩 대조 (같은 GDS, 고친 코드)

`../ant-fixtures-20261128/README.md`의 칩 4건과 17-pad 핀맵 칩 2건에 고친 코드를 다시 돌렸다. 칩 5건 모두 0건이고, 12개 검사마다 게이트 있는 넷 수와 가장 큰 식 값이 고치기 전 코드와 같다.

| GDS | sha256 | Calibre ANT | KLayout(고친 코드) | 고치기 전과 같은 값 |
| --- | --- | --- | --- | --- |
| 17-pad 코어 `v_ternary8_top` | `fde9f6f9c6d7609247f595d57c7986976f6241c8a0f10af5f447aed8ffbd40bd` | 0건(`../chip-openflow17-20261128/`) | 0건 | 같음 |
| 17-pad SOP28 칩 `ternary8_sop28` | `181d5a48…` | 0건(같은 폴더) | 0건 | 같음 |
| 28-pad 코어 `v_ternary8_top` | `fa6ab910…` | 0건 | 0건 | 같음(첫 README 표와 같음) |
| 28-pad SOP28 칩 `ternary8_sop28` | `967bcad6…` | 0건 | 0건 | 같음(첫 README 표와 같음) |
| v2 칩(seal ring 없는 판·있는 판) | `521a5010…`·`be472028…` | 0건 | 0건 | 같음(첫 README 표와 같음) |

17-pad 판의 검사별 최댓값(한계와 비교): ANT_02_1 코어 1.33 / 칩 2.37, ANT_02_2 53.62 / 53.62, ANT_02_3 196.12 / 0, ANT_05_1 0.14 / 0.41, ANT_05_2 0.32 / 0.32. 칩에는 맞닿음 입력 오류가 없다.

실행 시간(2026-11-29 리뷰 반영 뒤, WSL, 다른 무거운 실행 없이 main과 번갈아 측정): 코어 7.7초(main 7.5초), 칩 4건 50~56초(main 39~48초). 늘어난 몫은 맞닿음 검사(공유 변, 꼭짓점 맞닿음 무리)다. 이 칩들에는 CONT가 MET1에 닿기만 한 곳이 없어 넷은 main처럼 직접 잇는다. 리뷰 전 판은 모든 CONT–MET1을 연결 도형으로 이어 칩이 70~85초(부하 아래 190~225초)였다.

## 만든 방법

`results/out/ant/calibre_counts.csv` 23줄과 `drc_cases.py`의 정의 해시로 `reliability.import_calibre`와 같은 형식의 항목을 만들었다. `import_calibre`는 meta의 deck 해시가 DRC deck(`drc_catalog.SOURCE_SHA`)인지 확인하므로, 같은 함수로 만든 뒤 `meta.deck_sha256`을 ANT deck 해시로 바꾸고 `meta.deck`을 더했다. 거부 사유는 같은 실행의 Calibre 로그 첫 `ERROR:` 줄이다. 항목마다 `group`(`C10`)·`deck`(`ANT`)을 더했고, 고친 1개에는 `run_case_sha256`·`correction`을 더했다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
