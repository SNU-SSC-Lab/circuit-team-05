# 공개 NSPL DRC 규칙 대조·시험 결과

2026-11-24 · SPEC 0018 · PR #10 위의 후속 작업

**Calibre 원본의 활성 검사 209개와 비활성 7개를 목록화했다. 이 중 96개를 KLayout 기하 검사로 옮겨 정상·위반 등 427개 도형 시험을 통과했다. 나머지 113개와 원본 도구 교차 대조는 미완료다.** (2026-11-28 갱신: 둘러싸기 경계 24개를 더해 451개가 되었고, Calibre로 같은 fixture를 실행해 96개 규칙 모두 판정이 같다. 451개 중 449개 일치, 2개는 Calibre 입력 거부로 제외. 근거는 `verification/reliability/table.md`, 규칙 상태는 SPEC 0019 3절.) (2026-11-28 갱신 2: SPEC 0021 묶음 1에서 금속·via·PAD 17개 규칙을 더 옮겼다. 이미 받아 둔 Calibre fixture 228개와 변형본 두 golden에서 모두 Calibre와 같아 verified 규칙은 113개, 미이식은 96개다. DRC fixture는 679개이며 677개 일치, 2개 제외.) (2026-11-28 갱신 3: SPEC 0023 묶음 4에서 SKEW와 POLY2 저항 10개 규칙을 더 옮겼다. fixture 49개와 변형본 두 golden에서 모두 Calibre와 같아 verified 규칙은 124개, 미이식은 85개다. DRC fixture는 728개이며 726개 일치, 2개 제외.) (2026-11-28 갱신 4: SPEC 0021 묶음 3에서 active·poly·implant·contact 21개 규칙을 더 옮겼다. Calibre fixture 142개와 C10 추가 시험 33개, 변형본 두 golden에서 모두 Calibre와 같아 verified 규칙은 145개, 미이식은 64개다. DRC fixture는 903개이며 901개 일치, 2개 제외.) 이 수치는 구현 항목 수이며 공정 검증률이나 제작 준비율이 아니다.

전체 번호·원본 줄·본문 해시·이전 검사·추가 구현·부족한 조건은 [전체 대조표](nspl-drc-rule-matrix.md)와 [기계 판독 목록](../../verification/asic/drc-rules.json)에 있다. 담당자에게 전달할 글은 [별도 요청문](pdk-support-request.md)에 정리했다. 발송하지 않았다.

## 무엇을 대조했나

| 자료 | 확인한 역할 |
| --- | --- |
| 260820 키트의 Calibre DRC v1.1 | 이번 이식의 기준. 전체 활성 블록과 주석 처리된 블록을 구분해 추출 |
| 같은 키트의 Assura DRC v1.1 | ID·offGrid 이름 대조 및 식의 차이 조사. 같은 ID가 같은 동작을 뜻한다고 가정하지 않음 |
| 공개 ETRI 저장소의 KLayout 변환본 | 구현 참고. 일부 규칙 비활성·분리된 ID·다른 유도 도형을 확인 |
| PR #10의 routing 검사 | 기존 검사와의 대응. 복합 enclosure 이름과 넓은 금속 근사 등 부분 구현을 표시 |

원본 위치·SHA-256은 목록 JSON의 `sources`에 있다. Calibre 원본은 `6c012073...19c4f0f`, Assura 원본은 `09ce215f...581109`다. 검사는 전체 해시를 비교하며 위 줄임 표기를 입력으로 사용하지 않는다. 원본 PDK는 수정하거나 Git에 복사하지 않는다.

숫자 규칙 외에 OFFGRID 42개와 SKEW도 209개에 포함된다. 전역 `FLAG NONSIMPLE/OFFGRID/ACUTE/SKEW`는 별도 미이식 항목이다(2026-11-28 갱신 3: SPEC 0023에서 입력 검사로 옮겼다. 자기 교차 다각형·예각·`OFFGRID_*` 규칙이 잡지 않는 grid 밖 꼭짓점은 입력 오류로 판정하지 않고, `FLAG SKEW`는 SKEW 규칙으로 대신한다. 규칙 없는 층의 OFFGRID만 Calibre 대조가 없다). Calibre의 별도 ANT deck 전체를 이식한 작업도 아니다. (2026-11-28 갱신: 별도 ANT deck의 12개 검사는 SPEC 0020에서 `scripts/asic/drc_antenna.py`로 옮겼다. fixture 102개의 판정이 Calibre와 같다. 대조표 끝의 "키트 ANT deck" 절에 검사별 줄 번호가 있다.)

## 실제로 늘린 검사와 시험

96개에는 grid, well·active·poly·implant·금속 폭, 일부 간격·enclosure, contact/via 치수, 겹침·배치 누락 조건이 포함된다. 복잡한 원본 식을 bbox로 대신 계산하지 않는다. 전위가 같은 well/다른 well, `WITH WIDTH`의 넓은 금속 구분, finger 합계·guard ring·BJT·diode의 복잡한 조건은 미구현으로 남겼다. (2026-11-28 갱신 2: `WITH WIDTH`의 넓은 금속 구분은 SPEC 0021에서 옮겼다. 넓은 부분은 다각형 전체가 아니라 열림(반 폭만큼 줄였다 키움)으로 구한 부분이고, 폭 10.00 µm는 넓은 쪽이다. 넓은 금속과 같은 층 금속의 간격(`*.S2`)은 KLayout 기본 차폐를 끄고 잰다. 둘 다 Calibre fixture로 정했다.) (2026-11-28 갱신 3: POLY2 저항 규칙은 SPEC 0023에서 deck 유도층 `PPRES`·`POLY2_RES`·`PRES_DEF`·`PHRES_DEF` 그대로 옮겼다. 저항 길이(`14.PL2PR.L`)는 LVSD와 겹친 PPRES 끝 변 사이의 INT로 잰다.) (2026-11-28 갱신 4: `COIN EDGE`·`INSIDE EDGE`·`EXPAND EDGE`·`LENGTH` 같은 edge 조건을 쓰는 active·poly·implant·contact 규칙 21개를 SPEC 0021 묶음 3에서 KLayout `Edges`로 옮겼다. 기판 PWELL 둘러싸기 `2.ACT.E4`·`E5`는 기판 범위(`EXTENT`) 확인이 필요해 묶음 2로 넘겼다.)

도형(지금 451개)은 PDK 숫자를 별도로 지정한 시험 정의(`scripts/asic/drc_cases.py`)에서 만든다. 검사 코드의 값을 가져와 기대값을 만들지 않는다. 모든 구현 규칙에는 정상·위반이 있으며 다음 조건도 포함한다.

- 기준값 바로 아래·같음·바로 위, 겹침·맞닿음·일부 미피복
- 회전·반사·이동된 2단계 하위 셀의 위반과 보고 좌표
- hole이 있는 얇은 금속, 사각 bbox가 같지만 직사각형이 아닌 contact/via
- 허용된 contact bar의 양방향 회전, 잘못된 bar 길이
- POLY1 전체가 ACT와 상호작용하는 경우와 단순 교집합의 차이
- 원본 NODRC 마커 적용 범위. ESDI처럼 원본에서 마스킹하지 않는 층은 제외하지 않음
- 0.01µm grid를 표현할 수 없는 DB 단위 거부, 더 세밀한 DB 단위에서도 위반 확인

시험은 GDS로 저장한 뒤 다시 읽고 **목표 규칙의 오류 여부**를 확인한다. 다른 규칙의 오류만 나온 것을 해당 규칙 검출로 세지 않는다. 도형·좌표·기대값·결과는 `selftest.json`과 개별 GDS에 남긴다. 원본 Calibre/Assura의 실행 결과와 비교한 시험은 아니다.

## 원본에서 발견한 차이

| 항목 | 확인한 차이 | 현재 처리 |
| --- | --- | --- |
| `OFFGRID_FVTN` | Calibre 본문은 FVTP, Assura는 FVTN/FVTP 각각 검사 | Calibre 본문 그대로 구현하고 차이를 명시. FVTN까지 검사했다고 주장하지 않음 |
| `13.PAD.A` | Calibre 본문은 최소 폭 80µm, min/max 주석과 차이. Assura에는 별도의 사각 치수 식 | 최소 폭으로 시험. 80µm 초과를 임의로 금지하지 않고 적용 기준 질문 |
| 금속 antenna | Calibre DRC의 3개 metal ANT는 비활성, Assura에는 실행 식이 있음. 별도 Calibre ANT deck도 있음 | 어떤 검사 묶음을 제출에 적용할지 담당자 확인. 임의로 삭제·통합하지 않음. 별도 ANT deck은 그대로 옮겨 흐름에서 실행(SPEC 0020). DRC deck의 `3.PL1.ANT`(poly antenna)는 2026-11-29 묶음 2에서 deck의 CONNECT 넷으로 옮김(SPEC 0021 묶음 2) |
| 기판 범위 `EXTENT` | `top bbox`(모든 층과 텍스트 라벨)로 근사하면 deck이 읽지 않는 층의 먼 도형이 기판을 넓혀 `2.ACT.E4`를 놓침(C10 `0033`·`0034`) | Calibre가 읽는 층 다각형의 범위로 고침. 그런 다각형이 없으면 원점 1 µm 상자(첫 golden `0168`, SPEC 0021 묶음 2) |
| NWELL 전위·tap 거리 | `EXT … CONNECTED`, `SCONNECT NTAP NWELL BY CONT`는 넷 연결이 필요. `SIZE … INSIDE OF … STEP 0.3 TRUNCATE 0.3 BEVEL 4`는 KLayout에 같은 연산이 없음 | 넷은 antenna 이식의 연결 코드(맞닿음 규칙 포함)로 만듦(`1.NWL.S.*`). tap 거리(`2.ACT.T1`·`T2`)는 C15 마커에서 읽은 한 단계 다각형(4면 bevel 20각형)을 단계마다 더하고 well로 자름(SPEC 0021 묶음 2 마무리). 꺾인 well 모서리 뒤에서는 Calibre가 더 멀리 덮어 KLayout이 더 잡을 수 있음 |
| `*.S2` 넓은 금속 간격 | `EXT MET1UP10 MET1`에서 넓은 부분의 변마다 같은 자리에 금속 변이 있음. KLayout 기본 차폐가 그 변으로 틈 건너편을 가려 위반 0건 | 차폐 없이 재는 kind `separation_unshielded`(SPEC 0021). Calibre fixture 48개와 같음 |
| `3.PL1.W2` 게이트 길이 | `INT A <= 100 REGION`의 영역을 모든 A 변 쌍(유클리드)으로 만들면 서로 다른 finger 사이 field까지 덮여, 한쪽 poly 변만 닿는 게이트 끝이 위반 0건. Calibre는 그 끝을 위반으로 냄(변형본 `0525-POB4-v3`, 4건). 투영 부분만 쓰면 꺾인·45° 게이트에서 거짓 위반(C10 `0058`·`0092`·`0095`, Calibre 0건) | POLY1∧ACT 다각형 하나 안의 변 쌍을 A 부분으로 자른 사각형만 씀(SPEC 0021 묶음 3). 변형본 4건과 C10 모두 같음 |
| `2.ACT.E1` 게이트 변 둘러싸기 | ACT 변과 같은 자리에 놓인 게이트 변(poly 끝이 ACT 변과 같음)을 KLayout `inside_check`는 0으로 잼 | 그 부분과 거리 0인 맞닿은 쌍은 재지 않음(SPEC 0021 묶음 3). Calibre fixture `0134`, C10 `0089`·`0094`와 같음 |
| INTERACT 꼭짓점 맞닿음 | KLayout `interacting`은 꼭짓점 하나만 닿아도 닿은 것으로 봄. Calibre는 떨어진 것으로 봄(C10 `0065`~`0067`·`0096`·`0098`) | 묶음 3의 새 선택에는 꼭짓점을 뺀 `interacting_strict`를 씀. 기존 verified 규칙의 유도층은 그대로(SPEC 0021 묶음 3 한계) |
| 두 층 EXT의 다른 층 안 변 | KLayout은 다른 층 안에 들어간 변도 잼. Calibre는 `INSIDE ALSO` 없이는 재지 않음(C10 `0063`·`0064`) | 묶음 3의 두 층 간격은 통째로 들어간 변을 빼는 `separation_outside`(SPEC 0021 묶음 3) |
| 공개 변환본의 `NMOS`·`POLY1_ON_ACT` | 원본의 INTERACT 선택과 변환본의 AND 교집합은 다른 도형을 만들 수 있음 | 옮긴 식은 원본의 전체 polygon 선택을 유지하고 좁은 tail 반례로 시험 |
| Assura/변환본 ID 차이 | `7.CONT.E.1`·`7.SONT.S8`·`5.PSD.*` 등 다른 이름이 있음 | 같은 문자열이 없는 것을 곧바로 검사 누락으로 결론 내리지 않음 |

이름 대조는 전체 목록을 빠짐없이 살피기 위한 수단이다. 두 도구의 연결·edge·예외 의미가 같다는 판정은 아니다. 원본의 sealing-region 예외를 일반 셀·새 배선에 넓혀 적용하지 않는다.

## 실제 GDS에 적용

대상은 PR #10에서 만든 Yosys 0.33·Netgen 1.5.133 호환 실행의 코어와 제안 SOP28 GDS다. RTL이나 배선은 이번 작업에서 바꾸지 않았다. KLayout 0.28.16으로 새 검사 96개를 실행해 두 대상 모두 오류 마커 0개였다. GDS 해시·검사 코드 해시·원본 해시·도구 버전·실행 시간은 [실험 기록](../../verification/asic/drc-audit-20261124.json)에 남긴다.

| 대상 | 실행한 기하 검사 | 오류 마커 | 로컬 시간 |
| --- | --- | --- | --- |
| 코어 | 96개 | 0개 | 4.633초 |
| 제안 SOP28 | 96개 | 0개 | 13.595초 |

(2026-11-28 갱신 2: 같은 두 GDS와 v2 칩 두 판에 구현 규칙 113개를 실행해 모두 0건이었다. 같은 GDS의 Calibre DRC는 0건이고, v2 seal ring 판만 아직 옮기지 않은 `1.PWL.bad1` 1건이다. 기록은 `verification/reliability/golden/drc-fixtures-20261128c/README.md`.) (2026-11-28 갱신 3: SKEW·POLY2 저항 11개를 더한 124개로 네 GDS를 다시 실행해도 모두 0건이고 전역 입력 플래그도 없다. SOP28 칩과 v2 칩 두 판의 GPIO 저항 7개가 PPRES로 잡힌다. 기록은 `verification/reliability/golden/drc-fixtures-20261128e/README.md`.) (2026-11-28 갱신 4: active·poly·implant·contact 21개를 더한 145개로 다시 실행해도 같은 GDS와 17-pad 핀맵 코어·칩 모두 0건이다. 기록은 SPEC 0021 묶음 3 절.) (2026-11-29 갱신 5: C10 묶음으로 묶음 1·4·antenna가 남긴 해석을 Calibre로 확인했다. 놓침 2개(같은 층 꼭짓점 맞닿음 antenna `0116`, 오목 예각 ACUTE `0103`)와 더 잡음 1개(꼬리 안 구멍 `8.MET1.S2` `0021`)를 KLayout 쪽에서 고쳤다. 묶음 2 쪽은 Calibre `EXTENT`가 deck이 쓰지 않는 층(선언하지 않은 63층, 선언만 한 42층)을 넣지 않는다는 답을 받았다(`0033`·`0034`). 지금 KLayout의 기판 범위 근사(`top bbox + 0.01`)는 모든 층을 넣으므로 묶음 2를 옮길 때 고친다. v2 seal ring 판의 `1.PWL.bad1`은 seal ring 위치 때문이 아니고, 원인은 MPW seal ring 셀의 NODRC 띠로 추정한다. 기록은 `verification/reliability/golden/drc-fixtures-20261128g/`, `ant-fixtures-20261128b/`, `drc-unported-20261128b/`, `sealring-20261128/`의 README.) (2026-11-29 갱신 6: well·tap·poly antenna 8개를 더한 153개로 17-pad·28-pad 코어·칩과 v2 두 판을 다시 실행했다. v2 seal ring 판만 `1.PWL.bad1` 1건이고 같은 GDS의 Calibre도 1건, 나머지는 모두 0건이다. 기판 범위 근사는 Calibre가 읽는 층의 범위로 고쳤다. 기록은 SPEC 0021 묶음 2 절과 `drc-fixtures-20261128h/`·`i/`의 README.)

두 GDS 모두 원본 NODRC 면적과 실제 제외 면적은 0이었다. 오류 0건이어도 상태는 `incomplete`, `qualified_process_drc`는 false다. 아직 없는 113개 검사, 전역 입력 플래그, 원본 도구와의 대조를 통과한 결과가 아니다. 원본 NODRC 영역과 층별 제외 면적도 보고서에 기록한다.

## 재실행

저장소 맨 위에서 Ubuntu/WSL의 Python과 KLayout을 사용한다. 결과 폴더는 새 경로를 지정한다.

```sh
python scripts/asic/drc_catalog.py --pdk NSPL키트경로 --out 새목록폴더
python scripts/asic/drc_selftest.py --out 새시험폴더
python scripts/asic/drc_audit.py --pdk NSPL키트경로 --gds 코어.gds --top v_ternary8_top --out 새코어검사폴더
python scripts/asic/drc_audit.py --pdk NSPL키트경로 --gds 조립칩.gds --top ternary8_sop28 --out 새칩검사폴더
```

`drc_audit.py` 종료 코드 0은 목록 확인과 **구현된 기하 검사**에 오류가 없다는 뜻이다. 2026-11-29부터 미이식 규칙은 층 부재 판정(SPEC 0025, `scripts/asic/drc_vacuity.py`)을 받는다. GDS에 규칙의 입력 층이 없으면 위반 불가, 있으면 위반 가능(미검증)이다. 결과는 `result.json`의 `unported_impossible`·`unported_possible`, 층별 도형 수는 `layers.json`, 요약은 `summary.md`에 있다. 위반 가능이 0이고 옮긴 규칙이 모두 verified일 때만 상태가 `pass`다. 위반 불가는 규칙을 옮긴 것이 아니다. JSON에는 미완료 상태가 남으며 제작 통과가 아니다. 위반·입력 변경·목록 누락·잘못된 공정 해시는 1로 끝난다. 예전 `drc.py` 기본 routing 프로필과 7개 연습 시험은 유지한다. 확장 기하 프로필은 이 감사 명령으로 별도 실행한다.

GitHub workflow는 원본 목록·확장 도형 시험을 먼저 확인하고 GDS 생성 후 코어/조립칩 감사를 따로 수행한다. 앞 ASIC strict 판정이 실패해도 GDS가 있으면 이 독립 검사는 실행한다. 요약과 결과는 같은 artifact에 7일 보관한다. GitHub 실행기 한도가 막혀 있으면 원격 미실행으로 기록한다. 현재 전체 ASIC strict 판정의 미확인 항목을 성공으로 바꾸지 않는다.

## 디자인 킷에서 더 알아낼 수 있는 것

| 자료 | 키트에 있는 내용 | 남은 작업 |
| --- | --- | --- |
| DRC | Calibre/Assura 원본과 관련 실행 header | 나머지 규칙 이식·교차 대조. 원본 간 차이의 최종 적용 기준은 담당자 확인 |
| RC | ITF·ICT·TLUplus·QRC·MIPT, QRC 패턴/모델 파일 | 형식·단위·geometry 대응 해석 후 OpenRCX 재사용 가능성 확인 |
| GPIO | GDS와 PIC/POB4/PVDD/PVSS 등의 OA 원회로 | OA를 읽는 호환 환경에서 원회로 SPICE/CDL 내보내기. 소자·핀·모델 대조 |
| 핀맵 | 표준 pad 위치·GPIO 도형 | 필수 전원·본딩/미사용 처리와 팀의 최종 보드 연결 확정 |

추가 조사에서 QRC typical의 `profiles`에 `.dat/.dat.gz` 90개, `models`에 `.net_ascii` 계열 자료가 있음을 확인했다. 일부 압축 표는 숫자열로 읽힌다. 다만 각 열의 물리량·단위·패턴 대응을 검증하지 않았으므로 기준 SPEF라고 부르지 않는다. 우선 형식 설명이나 기존 변환 경로를 요청하고, 재사용이 어렵다면 새 패턴의 기준 추출을 지원받는 순서로 요청문을 작성했다.

따라서 모든 추가 정보를 외부에서 새로 받아야 하는 것은 아니다. 키트의 정보를 변환·시험하는 작업은 우리가 진행할 수 있다. 서로 다른 deck의 적용 기준, 신뢰도 비교 결과와 최종 핀맵 승인은 코드나 파일명만으로 확정하지 않는다.
