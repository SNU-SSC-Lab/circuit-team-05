# DRC tap 거리 규칙 해석 확인 fixture Calibre golden (2026-11-28 C10, 묶음 2 마무리)

`2.ACT.T1`·`2.ACT.T2`의 해석(꺾인 well을 돌아가는 성장, 대각선 방향)을 정하려고 받은 C10 fixture 8개다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. fixture 정의는 `scripts/asic/drc_cases.py`의 `1155`~`1162`(C10 생성기 출력 dict를 그대로 적음)다. 이식 내용은 SPEC 0021(`docs/specs/0021-drc-port-batch1.md`, "묶음 2 마무리" 절)에 있다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C10 묶음(132개)의 Calibre 실행 결과다. 처음에는 pending golden `../drc-unported-20261128b/golden.json`에 있었다.
- 두 규칙을 KLayout으로 옮기면서 그 파일에서 두 규칙의 항목 8개를 순서·내용 그대로 이 파일로 옮겼다. 원본 파일은 고치지 않았다. 원본 파일 sha256(줄 끝 LF)은 `meta.moved_from_sha256` = `7130732538e3809434c851b450c3edcefa410ce042f761c201ac4573683d729a`이다(`../drc-fixtures-20261128i/`와 같은 원본).
- 새 Calibre 실행은 없다. 도구(`v2023.4_17.10`), DRC deck(키트 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`), header, 실행 방식, 입력 묶음(`c10-fixtures.tar.gz` sha256 `245189d6e12a77ea2414c6e105dd7e16638c7eba09906b3ddd68d9c831cecc67`)은 원본 README와 같다.
- 같은 pending golden에는 전역 입력 플래그 15개만 남는다.

## 결과

Calibre: 위반 3, 위반 없음 5, 입력 거부 0. 가설과 다른 것은 없다(고친 정의 0).

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0039`·`0040` NWELL 벽이 도형 범위를 가로지름(틀 없음 / 있음) (`T2`) | 없음 · 없음 | |
| `0041`·`0042` 벽을 돌아가는 길 95 µm / 45 µm, 직선 23 µm (`T2`) | 위반 · 없음 | 성장은 well 밖으로 건너뛰지 않고 돌아간다 |
| `0043`·`0044` U자 NWELL, 직선 41 µm·길 100 µm / 길 45 µm (`T1`) | 위반 · 없음 | 같음 |
| `0045`·`0046` 대각선 PMOS, L∞ 41(유클리드 58.0) / L∞ 45(63.6) (`T1`) | 없음 · 위반 | 정사각형 성장은 아니다 |

## KLayout 대조 (2026-11-29, KLayout 0.28.16)

8개 모두 대상 규칙 발동 여부가 Calibre와 같다. 8가지 회전·반사에서도 같다.

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
