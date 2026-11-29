# GPIO 패드 원회로 CDL과 Calibre 패드 LVS (2026-11-28)

키트 GPIO 패드 9종의 원회로 CDL(`cdl/<셀>.cdl`)과, 그 CDL ↔ 키트 GDS의 Calibre LVS 결과(`summary.json`)다. 대응표 `lvs-chip` 칸과 흐름 검사 `asic-chip-lvs`의 근거다. 두 가지 모두 상용 도구 출력이다. 판정과 파일을 손으로 고치지 않는다.

## 원회로 CDL (`cdl/`)

| 항목 | 값 |
| --- | --- |
| 만든 도구 | Virtuoso IC6.1.8 `si -batch -command netlist`, simulator `auCdl` (1차 묶음 K1) |
| 원본 | 공개 키트 tarball `NSPL_05CMOS_PDK_260820.tar.gz`(sha256 `2e49115a08f6af96c1f8433130ad4316551b5eba9001a3133905b544166af954`)의 OA 라이브러리 `ETRI_NSPL_GPIO_250610`·`NSPL_0p5um_Analog_CMOS_2P3M_5V_V1p1_pcell`. 서버의 PDK 사본은 쓰지 않았다 |
| 셀 | PIC, POB4, POB8, POB24, PBCT4, PBCT8, PANA, PVDD, PVSS. 셀마다 하위 셀(INV, INV2, LTSLOGIC …)을 포함한 한 파일 |
| 고친 것 | 없음. 파일 이름만 `<셀>/netlist` → `<셀>.cdl`. 바이트가 받은 그대로임을 `tests/asic/test_gpio_lvs.py`의 sha256 표가 확인한다 |
| 소자 이름 | MOS `nmos4`·`pmos4`, 저항 `$[p2res]`(w·l), 다이오드 `ndiode`·`pdiode`(m·w·l). 키트 LVS deck의 이름 그대로다 |

| 셀 | sha256 |
| --- | --- |
| PANA | `c9a870d3c4e045195619750b87027768525d54aadf4f377d69fb55165732bb23` |
| PBCT4 | `8ce20fd3d38b5aaf88865986570cfc217b8e0b13803bd27af70c25fbb9fcf9da` |
| PBCT8 | `5fbf4449a2b34af82bc899a077d92bdefbcb2bf188d4435b0987d779d32c77b7` |
| PIC | `5aaf21559d6f80d62608cfa49c9af1f6f8340cf2f6c6cf982cdea17b10709f85` |
| POB24 | `42e3b0b6b51dd9cb1bb42b30ab38062ef1b57ec38e3c617f957e350619f16b8c` |
| POB4 | `a312d27404ef311556264804f31fcf6db2ae28ff7b69916c0fc826bf9ad600fb` |
| POB8 | `3f9625aef38951f139fd604d3b3820b6e6223f0f188944c74aaa5fc05f2b3eff` |
| PVDD | `5fd4397ade28d6eee9235168e948dd8bd8fa1cca98dc90e79fe74d8528239bfb` |
| PVSS | `82ec6d658585f2c42c50a042f6c95d5c0c9c7c9b49a5a0fc9d54457e00f45ac4` |

### 저장소에 넣은 이유

다른 golden은 netlist를 저장소 밖에 두고 해시만 적는다. 이 CDL만 저장소에 넣었다. 판단 근거는 다음과 같다.

- CI가 다시 만들 수 없다. 원회로는 키트 안에 OA(OpenAccess) 형식으로만 있고, OA를 CDL로 바꾸려면 Virtuoso가 필요하다. GitHub 실행기에는 Virtuoso가 없고, OA를 읽는 오픈소스 도구도 없다.
- 새로 공개되는 회로가 아니다. 같은 회로가 공개 tarball의 OA schematic에 이미 있다. CI도 매번 같은 tarball을 고정 주소에서 받는다(`scripts/asic/fetch_pdk.py`). CDL은 그 회로를 글로 옮긴 것이다.
- 서버 정보가 없다. 파일 머리말은 라이브러리·셀 이름과 netlist 만든 시각뿐이다. 서버 경로가 들어 있는 `si.env`·`cds.lib`는 넣지 않았다.
- golden 규칙에 맞는다. 상용 도구 출력이고, 아래 Calibre LVS로 키트 GDS와 같은 회로임이 확인됐다. `verification/reliability/**` 아래라서 바꾸면 `baseline-guard` 위반이 된다.
- 키트 원본(GDS·deck·OA)은 여전히 넣지 않는다(SPEC 0019).

넣지 않기로 하면 `asic-chip-lvs`는 PR마다 돌 수 없고 기준점에서만 돌릴 수 있다. 그때는 이 폴더를 지우고 흐름 검사를 `unsupported`로 되돌리는 별도 PR이 필요하다.

## Calibre 패드 LVS (1차 C4c, `summary.json`)

| 항목 | 값 |
| --- | --- |
| 도구 | Calibre `v2023.4_17.10` |
| deck | 키트 `Calibre/LVS/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_LVS.cal` 무수정, sha256 `4cebfddc77ab6b4fb20e869281a895be9933a900670c98ff792ed5204c6366e0` |
| header | 키트 `lvs_header.cal`에서 TOPCELL만 바꾸고 끝에 `VIRTUAL CONNECT NAME "VDD" "VSS"` 한 줄 |
| layout | 키트 `ETRI_NSPL_GPIO_250610.gds`(sha256 `7d54a4948e775fc3a99faf157f91a3510a82c22cc134d677de83dd2214b6e971`) |
| source | 위 `cdl/<셀>.cdl` |
| 명령 | `calibre -lvs -hier -spice layout.spi header.cal` |
| 결과 | 9/9 CORRECT. PVDD만 경고 `Unbalanced smashed mosfets were matched.` |

header 한 줄의 이유: 패드 셀 하나만 두면 VDD 레일 둘·VSS 레일 둘이 셀 안에서 따로 떨어진 net이다. 칩에서는 pad ring이 잇는다. deck의 `LVS ABORT ON SUPPLY ERROR YES` 때문에 이 줄 없이는 9개 중 8개가 추출에서 멈췄다(1차 C4). 칩 LVS에는 이 줄을 쓰지 않는다.

Calibre가 같은 회로로 본 모양 중 오픈소스 쪽 줄이기(`scripts/asic/lvs_reduce.py`)의 근거가 된 것:

- PANA: layout 저항 10개(각 W=2u L=10u, PAD–PADR 병렬) ↔ source `w=20u l=10u` 1개. 보고서 `10 parallel layout resistors were reduced to 1.`(deck `LVS REDUCE PARALLEL RESISTORS YES`)
- PANA: layout 다이오드 1개(Calibre 추출 W=120u L=10u) ↔ source `m=12 w=10u l=10u`. deck은 `LVS REDUCE PARALLEL DIODES NO`이고 `LVS SPICE REPLICATE DEVICES NO`라서 m은 W에 곱해 비교된다.
- PIC: layout ESD MOS finger 16개 ↔ source `m=16`(deck `LVS REDUCE PARALLEL MOS YES`).

## 오픈소스 쪽 대조 (같은 CDL)

KLayout 0.28.16 추출(`scripts/asic/extract.py`, `SSC_JOIN_NETS=VDD,VSS`) + `lvs_reduce.py`(셀마다 평탄화) + Netgen 1.5.323(`verification/asic/netgen_setup.tcl`)으로 9/9 일치(2026-11-29, `verification/asic/gpio-qualification.json`). 일부러 틀린 CDL 15개는 모두 불일치였다(`tests/asic/test_gpio_lvs.py` `KitGpioTests`, 키트 필요). 칩 단위는 `asic-chip-lvs`가 같은 CDL로 PR마다 확인한다. 17-pad 칩 GDS(sha256 `181d5a48…`)에서 오픈소스 칩 LVS 일치 ↔ Calibre 칩 LVS CORRECT(`golden/chip-openflow17-20261128`).
