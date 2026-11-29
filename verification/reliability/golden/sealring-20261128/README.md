# seal ring 위치와 `1.PWL.bad1` 원인 (2026-11-28)

v2 칩 `v_ternary8_chip_top`(seal ring 있음)은 Calibre DRC에서 `1.PWL.bad1`이 1건 나온다(`../chip-v2-20261128/`). seal ring을 빼면 0건이다. 이 1건이 seal ring **위치**(다이 끝에서 37.5 µm) 때문인지 **seal ring 셀** 때문인지 상용 도구로 가렸다. 여기에는 요약(`summary.json`)만 둔다. GDS·`.rep`·`.db`·로그는 저장소 밖 근거 묶음(C12)에 있다.

이 폴더는 판정 근거다. 흐름 코드(칩 조립)는 바꾸지 않았다. seal ring을 넣을지, 넣으면 어느 셀을 쓸지는 운영기관 답을 받은 뒤 정한다.

## 결론

- **`1.PWL.bad1`은 seal ring 위치 때문이 아니다(확인).** 같은 셀을 다이 끝 30 µm로 옮긴 `SEAL_A30`도 1건이다. v2 칩에서 seal ring만 30 µm로 옮긴 판도 1건이다.
- **원인은 MPW 정적 seal ring 셀의 NODRC 띠로 추정한다(deck 식과 마커 모양으로 본 원인).**
  - deck은 `PWELL = (PWELLi OR PSUB) NOT NODRC`이다. 닫힌 NODRC 고리가 기판을 안쪽과 바깥쪽 띠로 나눈다. 바깥 띠에는 tap이 없다.
  - 칩의 마커는 deck 층 EXTENT + 0.01 µm와 seal ring 바깥 가장자리 사이의 **폭 0.01 µm 고리** 하나다(37.49–1862.51 µm와 37.5–1862.5 µm 사이). deck 식과 맞는 강한 정황이다.
  - 다만 MPW 셀에서 NODRC만 뺀 대조는 없고, A·B 셀은 PSD overhang 등 다른 점도 다르다.
- **키트 pcell(`sealring_unit`·`sealring_corner`)은 `1.PWL.bad1`이 0건이다.** 대신 `7.CONT.W` 15, `9.VIA1.W` 2, `11.VIA2.W` 3이 걸린다(seal ring의 긴 CONT·VIA 띠). deck은 이 세 규칙에 `DRC Error Waive : Sealing Region` 주석을 단다(2023-09 추가).
- **"30 µm"를 어느 쪽 기준으로 읽는지에 따라 해석이 갈린다.**
  - 다이 끝 기준이면 지금 배치(37.5 µm)는 7.5 µm 안쪽이다. 키트 pcell은 `SIZE` 1780, 모서리 (60, 60)으로 정확히 30 µm에 놓인다.
  - 회로(패드 금속)와 seal ring 사이 기준이면 지금 배치가 맞다. 패드 금속(97.5 µm)에서 seal ring 안쪽 가장자리(67.5 µm)까지 정확히 30.0 µm다.
  - 어느 쪽이든 MPW 셀을 쓰면 `1.PWL.bad1` 1건은 남는다.
- 공식 `MPW_PAD_28pin` 프레임(1900 × 1900 µm)에는 seal ring 인스턴스가 없다(인스턴스 28개, 도형은 L48 2개). 4·5·6팀의 37.5 µm(67.5/1832.5) 배치는 프레임에서 온 값이 아니다.

## 실행 조건

| 항목 | 값 |
| --- | --- |
| 실행일 | 2026-11-28 |
| 도구 | Virtuoso `IC6.1.8-64b.500.29`(시험 셀 생성·strmout), Calibre `v2023.4_17.10`(DRC) |
| DRC deck | 키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`. `drc_header.cal` sha256 `de7ad440618c6b07d8efd80c329d26273ab4a04cf82337da16217c2f960230ce` |
| header | 키트 header에서 `TOPCELL`만 시험 셀 이름으로 바꿈. `DRC MAXIMUM RESULTS ALL` |
| 실행 방식 | GDS 하나마다 `calibre -drc -hier header.cal` 한 번(11회) |
| 키트 | 공개 tarball `NSPL_05CMOS_PDK_260820.tar.gz` sha256 `2e49115a08f6af96c1f8433130ad4316551b5eba9001a3133905b544166af954` |

## 시험 셀 (다이 1900 × 1900 µm, 중앙에 기판 tap 1개)

| 셀 | seal ring | 다이 끝 → seal ring | unit 길이 | `1.PWL.bad1` | 그 밖의 규칙 |
| --- | --- | --- | --- | --- | --- |
| `SEAL_A37` | MPW 정적 셀(NODRC 포함), 4·5·6팀과 같은 배치 | 37.5 µm | 1765 | 1 | 없음 |
| `SEAL_A30` | 같은 MPW 도형, unit만 x로 늘림 | 30 µm | 1780 | 1 | 없음 |
| `SEAL_B37` | 키트 pcell(NODRC 없음) | 37.5 µm | 1765 | 0 | `7.CONT.W` 15, `9.VIA1.W` 2, `11.VIA2.W` 3 |
| `SEAL_B30` | 키트 pcell, `SIZE` 1780 | 30 µm | 1780 | 0 | `7.CONT.W` 15, `9.VIA1.W` 2, `11.VIA2.W` 3 |

- 셀마다 Virtuoso 판과 KLayout 판을 따로 돌렸다. 8회 모두 개수가 같다. 두 판의 sha256은 `summary.json`에 있다.
- 중앙 tap은 실제 칩의 코어 tap 구실이다. tap이 없으면 안쪽 기판도 `1.PWL.bad1`에 걸려 위치 효과를 가린다.

## 칩 수준 확인

| GDS | sha256 | `1.PWL.bad1` | 그 밖의 규칙 |
| --- | --- | --- | --- |
| v2 칩(seal ring 37.5 µm, MPW 셀) | `be4720283cbfc23a9bdca9e9e65609ce1cff60982f90c904a7191d0a3574f9c1` | 1 | 없음 |
| v2 칩, MPW 도형을 30 µm로 옮김 | `86b8437c93161db600451869319d569cbd973190e1b7c9d4baa8edcce84a88ef` | 1 | 없음 |
| v2 칩, 키트 pcell 도형 30 µm | `03fca4133556c8c889c1ecb4a50023169762fe9c7bd0477b26ee2d8f91914bf8` | 0 | `7.CONT.W` 15, `9.VIA1.W` 2, `11.VIA2.W` 3 |

- `1.PWL.bad1` 마커(`.db`)는 모두 구멍 1개짜리 고리 다각형이다.
  - 37.5 µm 칩: 바깥 37.49–1862.51 µm, 안쪽 37.5–1862.5 µm.
  - 30 µm 칩: 바깥 29.99–1870.01 µm, 안쪽 30–1870 µm.
  - 시험 셀은 CHIPBOUNDARY(0..1900)가 EXTENT에 들어가 바깥 경계가 −0.01–1900.01 µm다.

## pcell `SIZE` (Virtuoso 조회)

- unit master의 길이는 `SIZE` µm다. `SIZE` 100·1765·1780에서 ACT 폭이 `SIZE`이고 bBox 폭이 `SIZE` + 1이다(PSD가 양쪽으로 0.5 µm씩 나옴).
- `SIZE` 0.5는 1.0과 같은 셀로 묶인다(pcell 원문의 하한 0.9999).
- `SIZE` 1780.005도 그대로 받아들인다. pcell은 0.01 µm 격자에 맞추지 않으므로 격자는 쓰는 쪽이 맞춰야 한다. 1780은 격자 위에 있다.

## KLayout과의 관계

`1.PWL.bad1`·`7.CONT.W`는 KLayout 쪽 상태가 다르다. `7.CONT.W`·`9.VIA1.W`·`11.VIA2.W`는 verified 규칙이다. `1.PWL.bad1`은 아직 옮기지 않은 묶음 2 규칙이다(`drc-unported-rules`). 묶음 2 이식에 쓸 fixture(`0037` NWELL 고리 = 도형 범위, `0038` 210 µm 틀 구석 tap 하나)는 pending golden `../drc-unported-20261128b/`에 있다. seal ring 셀 자체는 칩 조립에 넣지 않았으므로 PR마다 대조하지 않는다.

서버 이름·주소·계정·경로와 원본 로그는 공개 저장소에 넣지 않는다(SPEC 0019).
