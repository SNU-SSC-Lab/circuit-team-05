# DRC tap 거리 규칙 fixture Calibre golden (2026-11-28 C1a, 묶음 2 마무리)

키트 DRC deck의 tap 거리 규칙 2개(`2.ACT.T1`·`2.ACT.T2`)의 C1a fixture 18개를 Calibre로 한 번씩 검사한 결과다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. KLayout 구현은 `scripts/asic/drc_geometry.py`(`tap_reach`)·`drc_ports.py`, fixture 정의는 `scripts/asic/drc_cases.py`의 `1137`~`1154`(생성기 출력 dict를 그대로 적음)다. 이식 내용은 SPEC 0021(`docs/specs/0021-drc-port-batch1.md`, "묶음 2 마무리" 절)에 있다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C1a 묶음의 Calibre 실행 결과다. 처음에는 미구현 규칙의 pending golden(`../drc-unported-20261128/golden.json`)에 있었다.
- 두 규칙을 KLayout으로 옮기면서 그 파일에서 두 규칙의 항목 18개를 순서·내용 그대로 이 파일로 옮겼다. 원본 파일은 고치지 않았다. 원본 파일 sha256(줄 끝 LF)은 `meta.moved_from_sha256` = `cd3c3c67a37b82dc131a2e80a747c28a3fd1c8dc0176d936f21d01a0c12e02c1`이다(`../drc-fixtures-20261128h/`와 같은 원본).
- 새 Calibre 실행은 없다. 도구(`v2023.4_17.10`), DRC deck(키트 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`), header, 실행 방식은 원본 README와 같다.
- `check-pending`은 pending golden에 남은 이 18개를 `moved`로 센다(조건은 `../drc-fixtures-20261128h/README.md`와 같다).

## 결과

Calibre: 위반 10, 위반 없음 8, 입력 거부 0. 가설과 다른 것은 없다(고친 정의 0).

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0062`~`0066` PMOS 먼 끝이 NTAP에서 축 방향 10·59.99·60.00·60.01·70 µm (`T1`) | 없음 3 · 위반 2 | 축 방향으로 60.00 µm까지 덮는다 |
| `0067` 60.01, 자식 셀이 회전·반사 | 위반 | 계층과 상관없다 |
| `0068` 같은 셀 안 tap | 없음 | |
| `0069` NTAP 없음, `0070` NTAP가 다른 NWELL에 있음 | 위반 · 위반 | 성장은 tap의 well 안에서만 |
| `0071`~`0079` 같은 시험을 기판 PWELL·PTAP으로 (`T2`), `0079` NWELL 고리 밖 PTAP | `T1`과 같음 | |

## KLayout 대조 (2026-11-29, KLayout 0.28.16)

18개 모두 대상 규칙 발동 여부가 Calibre와 같다. 8가지 회전·반사(`tests/asic/test_drc_geometry.py`의 `TapDistanceTests`)에서도 같다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
