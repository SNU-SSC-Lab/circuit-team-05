# DRC well·tap·poly antenna 규칙 fixture Calibre golden (2026-11-28, 묶음 2)

키트 DRC deck의 well·tap·poly antenna 규칙 8개(`1.NWL.S.1`·`S.2`·`bad2`, `1.PWL.bad1`·`bad2`, `2.ACT.E4`·`E5`, `3.PL1.ANT`)의 fixture 56개를 Calibre로 한 번씩 검사한 결과다. 대응표(`../../table.json`)의 `drc-fixtures` 칸 근거 중 하나다. KLayout 구현은 `scripts/asic/drc_geometry.py`·`drc_ports.py`, fixture 정의는 `scripts/asic/drc_cases.py`의 `c1a_wells()`(`1070`~`1125`)다. 이식 내용은 SPEC 0021(`docs/specs/0021-drc-port-batch1.md`, 묶음 2 절)에 있다. `golden.json`은 상용 도구 출력에서만 만들었고, 손으로 고치지 않는다.

## 어디서 왔나

- 2026-11-28 C1a 묶음의 Calibre 실행 결과다. 처음에는 미구현 규칙의 pending golden(`../drc-unported-20261128/golden.json`)에 있었다.
- 8개 규칙을 KLayout으로 옮기면서, 그 파일에서 8개 규칙의 항목 56개를 순서·내용 그대로 이 파일로 옮겼다. 원본 파일은 고치지 않았다(기존 golden 폴더는 고치지 않는다, `../../CHECKPOINT.md` 3절). 원본 파일 sha256(줄 끝 LF)은 `meta.moved_from_sha256` = `cd3c3c67a37b82dc131a2e80a747c28a3fd1c8dc0176d936f21d01a0c12e02c1`이다.
- 새 Calibre 실행은 없다. 도구(`v2023.4_17.10`), DRC deck(키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`), header, 실행 방식(GDS 하나마다 한 번)은 원본 README와 같다.
- `python scripts/asic/reliability.py check-pending`은 pending golden에 남은 이 56개를 `moved`로 센다. 8개 규칙이 `drc_cases_pending.py`의 `MOVED_RULES`에 있고 `drc-rules.json`에서 verified이며, pending 정의가 없고, 이 파일에 같은 `case_sha256`·규칙·Calibre 판정이 있어야 한다. 하나라도 어긋나면 실패다.
- 같은 계획 묶음의 `2.ACT.T1`·`2.ACT.T2`(tap 거리 60 µm, `SIZE … INSIDE OF … STEP`)는 옮기지 않았다. fixture 18개는 pending golden에 그대로 남는다(SPEC 0021 묶음 2 절).

## 항목

- 형식은 원본 그대로다: `group`(모두 C1a), `gds`(Calibre가 읽은 C1a GDS 이름), `rule`, `deck`(모두 DRC), `case_sha256`, `calibre`, `target_count`, `other_rules`, `refused_reason`.
- `case_sha256`는 `drc_cases.py` fixture 정의의 해시와 56개 모두 같다. 순서도 같다.
- Calibre 판정이 정의의 기대값과 다른 fixture는 없다(고친 정의 0, `run_case_sha256` 없음).
- Calibre 판정: 위반 26, 위반 없음 30, 입력 거부 0.
- fixture마다 도형 둘레 10 µm 밖에 CHIPBOUNDARY(0층) 사각형이 있다. 그래서 기판 PWELL(`BULK = SIZE EXTENT BY 0.01`)의 경계가 시험 도형에 닿지 않는다.

| 규칙 | fixture | 규칙 | fixture |
| --- | --- | --- | --- |
| `1.NWL.S.1` | 6 | `1.PWL.bad2` | 7 |
| `1.NWL.S.2` | 9 | `2.ACT.E4` | 6 |
| `1.NWL.bad2` | 7 | `2.ACT.E5` | 4 |
| `1.PWL.bad1` | 9 | `3.PL1.ANT` | 8 |

## KLayout 대조 (2026-11-29, KLayout 0.28.16)

`reliability.py check`가 PR마다 하는 대조와 같다.

```
python scripts/asic/drc_selftest.py --out 폴더
python scripts/asic/reliability.py check --selftest 폴더/selftest.json --out 결과폴더
```

- 8개 규칙 모두 `match`. fixture 56개 모두 대상 규칙 발동 여부가 Calibre와 같다. 제외 0.
- 대상 밖 규칙 발동(`other_rules`)도 56개 모두 Calibre와 같았다(KLayout 구현 규칙 범위). 이 8개 규칙은 pending에 남은 다른 fixture와 이미 옮긴 fixture(`other_rules`가 있는 것)에서도 Calibre와 같게 발동했다. 판정에는 쓰지 않고 기록만 한다.
- `check()`는 계층을 평탄화해 판정한다. fixture마다 회전·반사된 자식 셀 판(`child-rotated`)이 하나씩 있고, 8가지 회전·반사 모두로 놓아 판정이 같은지 KLayout에서 따로 시험한다(`tests/asic/test_drc_geometry.py`의 `Batch2Tests`). 이것은 Calibre 대조가 아니라 KLayout 쪽 일관성 시험이다.
- 마커 수는 다를 수 있다(예: `0006` KLayout 2, Calibre 1). 판정에는 쓰지 않는다.

### deck 해석을 정한 fixture

| fixture | Calibre | 정한 것 |
| --- | --- | --- |
| `0004`·`0006` 다른 넷 NWELL 간격 1.24·3.99 | `S.1` 없음·`S.2` 위반 | NWELL의 전위는 tap(`SCONNECT NTAP NWELL BY CONT`)의 넷이다 |
| `0000`·`0010` MET1로 이은 tap, 간격 1.24·3.99 | `S.1` 위반·`S.2` 없음 | MET1–CONT–NTAP로 이은 두 NWELL은 같은 넷 |
| `0005`·`0012` tap 없는 NWELL 두 개 | `S.1` 없음·`S.2` 위반 | tap 없는 NWELL은 저마다 다른 넷 |
| `0013`·`0014` NWELL 저항 간격 3.99·4.00 | 위반·없음 | `S.2`의 두 번째 문장(`OneSpace_check RESNW 4`) |
| `0017` NWELL 밖에서 맞닿은 P+ | `1.NWL.bad2` 없음 | AND는 넓이가 있어야 한다 |
| `0025` NWELL 안의 P+ tap | `1.PWL.bad1` 위반 | `PTAP = (PACT NOT NWELL) …`이라 NWELL 안 P+는 기판 tap이 아니다 |
| `0026`·`0028` NWELL 고리 안 PWELL 섬 | tap 없으면 위반, 있으면 없음 | PWELL 조각마다 tap이 있어야 한다 |
| `0057` 좁게 그린 PWELL | `2.ACT.E4` 없음 | `PWELL = PWELLi OR PSUB`: 그린 PWELL은 기판과 합쳐진다 |
| `0140`·`0141` ratio 200.00·200.01 | 없음·위반 | `NET AREA RATIO … > 200`은 등호를 넣지 않는다 |
| `0146` 두 번째 게이트에 MET1로 이은 ratio 300 | 없음 | 넷 전체(poly 넓이 합 / 게이트 넓이 합)로 잰다 |

## 변형본·칩 대조

- 칩 GDS(C13 17-pad 코어 `5d464abf…`·칩 `b0f6a841…`, 28-pad 코어·칩, v2 두 판)에서 이 8개 규칙은 KLayout 0건이다. v2 seal ring 판만 `1.PWL.bad1` 1건이고, 같은 GDS의 Calibre도 `1.PWL.bad1` 1건이다(`../chip-v2-20261128/`).
- 변형본 golden 두 개(`../drc-mutations-20261128/`, `../drc-mutations-20261128b/`)에도 이 규칙들의 Calibre 결과가 들어 있다. `check-mutations`는 이 브랜치에서 로컬로 돌리지 않았다(PR CI 몫, SPEC 0021 묶음 2 절).

서버 이름·주소·계정·경로는 넣지 않는다(SPEC 0019).
