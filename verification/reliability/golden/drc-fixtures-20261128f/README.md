# DRC 묶음 3 규칙 추가 fixture Calibre golden (2026-11-28, C10)

묶음 3(active·poly·implant·contact 21개 규칙, SPEC 0021 묶음 3 절)의 fixture가 덮지 못한 형상을 Calibre로 검사한 결과다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. fixture 정의는 `scripts/asic/drc_cases.py`의 끝부분(`0972`~`1004`, 묶음 4가 먼저 머지되어 번호가 밀림)이다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C10 실행(Calibre `v2023.4_17.10`)이다. 입력 묶음은 `c10-fixtures.tar.gz`(sha256 `245189d6e12a77ea2414c6e105dd7e16638c7eba09906b3ddd68d9c831cecc67`)이다. DRC deck은 키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정(sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`)이다. header는 키트 `drc_header.cal`에서 `TOPCELL`만 `fixture`로 바꿨다. GDS 하나마다 한 번 실행했다.
- C10의 DRC fixture는 109개다. 이 파일에는 묶음 3 규칙을 대상으로 한 33개만 있다. 나머지(묶음 1·2·4 규칙, 전역 플래그)는 다른 작업이 다룬다.
- pending을 거치지 않고 바로 `drc_cases.py` fixture로 넣었다. 정의는 C10 생성기 출력을 그대로 적은 것이라, `case_sha256`이 Calibre가 읽은 GDS의 정의와 같다.

## 항목

- 형식: `group`(C10), `gds`(Calibre가 읽은 C10 GDS 이름), `rule`, `deck`(DRC), `case_sha256`, `calibre`, `target_count`, `other_rules`, `refused_reason`. ACUTE 경고가 있던 3개(`0092`~`0094`, 45° poly 띠)에는 `runtime_warnings`가 있다.
- Calibre 판정: 위반 19, 위반 없음 14, 입력 거부 0.
- 가설과 Calibre가 다른 7개는 정의의 `fail`을 Calibre 판정으로 고쳤다. 항목의 `case_sha256`은 고친 정의의 해시이고, Calibre가 읽은 정의의 해시는 `run_case_sha256`에 남겼다(`correction`에 이유). GDS는 도형만으로 만들어지므로 `fail`을 고쳐도 Calibre가 읽은 GDS는 같다.

| GDS | 규칙 | 가설 | Calibre | 정한 것 |
| --- | --- | --- | --- | --- |
| `0058-3.PL1.W2-b3-5-L-gate-arms-60` | `3.PL1.W2` | 위반 | 0 | ㄱ자 게이트의 꺾인 모서리는 자기 변 쌍이 덮는다 |
| `0065-3.PL1.S1-b3-7-space-region-act-vertex-touch` | `3.PL1.S1` | 없음 | 1 | 간격 영역이 ACT와 꼭짓점 하나로만 닿으면 INTERACT가 아니다 |
| `0066-5.NSD.bad1-…-nsd-act-vertex-touch`, `0098-6.PSD.bad1-…-psd-act-vertex-touch` | `5.NSD.bad1`·`6.PSD.bad1` | 없음 | 1 | implant가 ACT와 꼭짓점만 닿으면 떠 있는 implant다 |
| `0067-7.CONT.S8-b3-7-poly2-poly1-vertex-touch` | `7.CONT.S8` | 없음 | 1 | 꼭짓점만 닿은 POLY2는 `PL2_ONLY`다 |
| `0094-2.ACT.E1-r3-m3-45-degree-band-gate-0.6` | `2.ACT.E1` | 위반 | 0 | 45° 게이트 변이 ACT 변과 만나는 곳(맞닿은 변)은 재지 않는다 |
| `0096-7.CONT.E4-r3-m4-contact-poly1-poly2-overlap-vertex-touch` | `7.CONT.E4` | 없음 | 1 | POLY1∧POLY2에 꼭짓점만 닿은 contact는 둘러싸기 대상이다 |

가설대로였지만 KLayout 쪽을 고치게 한 것:

| GDS | Calibre | 정한 것 |
| --- | --- | --- |
| `0063-3.PL1.S3-…-poly-ends-inside-act-0.1-act-0.3-away`, `0064-7.CONT.S4-…-field-poly-ends-inside-contact-…` | 0 | 두 층 EXT는 다른 층 안에 들어간 변을 재지 않는다 |
| `0087-3.PL1.S1-r3-i1-field-poly-vertex-touch-singular` | 2 | 꼭짓점 맞닿음(SINGULAR)은 위반이다 |
| `0088-7.CONT.S3-r3-m1-contact-on-pgate-0.3-from-abutting-ngate` | 1 | NGATE·PGATE는 따로 잰다 |
| `0089-2.ACT.E1-r3-m2-L-act-upper-source-3.00-lower-flush` | 0 | 같은 직선 위에서 끝점만 닿은 ACT 변은 재지 않는다 |
| `0092`·`0095` `3.PL1.W2` 45° 띠·꺾인 게이트(길이 0.6) | 0 | 꺾인·45° 게이트도 자기 변 쌍으로 덮인다 |
| `0053`~`0055` 오목 implant 모서리 | 0 | `EXPAND EDGE`는 오목 모서리를 채우지 않는다(deck 그대로, KLayout도 0) |

## KLayout 대조 (2026-11-28, KLayout 0.28.16)

- 33개 모두 대상 규칙 발동 여부가 Calibre와 같다.
- 21개 규칙의 발동은 C10의 나머지 DRC fixture(입력 거부·PATH 형식 제외 104개 전체)에서도 Calibre `other_rules`와 같다.
- `reliability.py check`가 PR마다 대조한다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
