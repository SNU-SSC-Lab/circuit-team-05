# 17-pad 핀맵 오픈소스 흐름 출력의 Calibre 검사 (2026-11-28)

오픈소스 흐름(`python scripts/run_asic.py --target chip`)이 17-pad 제안 핀맵으로 만든 코어 `v_ternary8_top`와 SOP28 칩 `ternary8_sop28` GDS를 상용 도구 Calibre로 DRC·ANT·LVS 검사한 결과다. 같은 GDS의 KLayout 판정도 함께 적는다. 대응표(`../../table.json`)의 `drc-chip-openflow`·`lvs-core`·`lvs-chip` 칸과 `antenna` 칸 칩 부분의 근거다(SPEC 0019 2절).

핀맵을 28개 연결에서 17개 사용 + NC 11개(3팀 후보 A와 같은 배치)로 바꿨기 때문에 다시 받았다. 코어도 새 핀 위치로 다시 배치배선해서 새 GDS다. 28-pad 칩과 그 코어의 결과는 `../chip-openflow-20261128/`(DRC·ANT·코어 LVS)와 `../lvs-20261128/`(칩 LVS)에 이력으로 남는다. 그 폴더는 고치지 않는다.

`summary.json`의 Calibre 값은 Calibre 보고서에서 옮겨 적었고, 손으로 판정을 고치지 않는다. `calibre/`에는 Calibre 보고서(DRC·ANT `.rep`, LVS `lvs.rep`)와 규칙별 결과 수만 넣었다. 보고서 머리말의 서버 경로·계정은 서버에서 `<rundir>`·`<user>`로 바꾼 상태 그대로다. GDS, source netlist, 로그, 추출 netlist는 저장소에 넣지 않는다(sha256만 적는다).

## 실행 조건

| 항목 | 값 |
| --- | --- |
| 실행일 | 2026-11-28 |
| 도구 | Calibre `v2023.4_17.10` |
| PDK | 공개 tarball `NSPL_05CMOS_PDK_260820.tar.gz` sha256 `2e49115a08f6af96c1f8433130ad4316551b5eba9001a3133905b544166af954` |
| DRC deck | 키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`, RULECHECK 209개 |
| ANT deck | 키트 `Calibre/ANT/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal` 무수정, sha256 `80dc257e6778121ab9a61a444d0e82c79999dc785d8e6aa5a6a2a5318c7b94b5`, RULECHECK 12개 |
| LVS deck | 키트 `Calibre/LVS/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_LVS.cal` 무수정, sha256 `4cebfddc77ab6b4fb20e869281a895be9933a900670c98ff792ed5204c6366e0`. header `lvs_header.cal` sha256 `59617401426050047494e0ef64976e463ea97a809832a0d5bde8de24fdbf05f2` |
| header | 키트 `drc_header.cal`·`ant_header.cal`·`lvs_header.cal`에서 최상위 셀 이름만 바꿈. DRC 결과 수 제한 없음(`DRC MAXIMUM RESULTS ALL`). 칩 LVS에 `VIRTUAL CONNECT` 없음 |
| 실행 방식 | DRC·ANT는 `calibre -drc -hier`, LVS는 `calibre -lvs -hier -spice` |
| 흐름 | 브랜치 `feat/pinmap-17` 커밋 `8b963bd`, 새 clone, `run_asic.py --target chip --gate` 종료 0 |
| KLayout | KLayout `0.28.16`, `scripts/asic/drc_audit.py` 확장 profile(verified 규칙 113개), 흐름의 antenna 검사(12개), 칩 연결 검사. 같은 날 같은 GDS |

## 입력

| 파일 | 뜻 | sha256 |
| --- | --- | --- |
| `v_ternary8_top.gds` | 코어(칩 안의 코어와 같은 실행) | `fde9f6f9c6d7609247f595d57c7986976f6241c8a0f10af5f447aed8ffbd40bd` |
| `ternary8_sop28.gds` | SOP28 칩(17-pad 제안 핀맵) | `181d5a48001abd5f8b6714801cd13adba307440432a55f390d7024de38fb7f28` |
| `schematic.spice` | 코어 LVS source(흐름의 `lvs/schematic.spice`, 오픈소스 Netgen LVS와 같은 파일) | `4f53c710addfc24dad603641e8cfdbfe0f2c55685b94c1d882ecf2d7058d7c14` |
| `cells.spice` | 키트 표준셀 CDL(흐름의 `technology/cells.cdl`) | `281efca41e93e7f88cf59e18e64159f9772111cfee1f86647cbd6ac3703e9f11` |
| `ternary8_sop28.cdl` | 칩 LVS source | `04830a827dad3df3200b2ade968b7a099d5a535d432e0b04419099e3316931b9` |

칩 LVS source는 `../lvs-20261128/`의 칩(2차 C7)과 같은 방식으로 저장소 밖에서 만들었다. 코어 `schematic.spice`(`.include` 한 줄만 뺌), 키트 표준셀 CDL, K1 패드 원회로(`PIC`·`POB4`·`PVDD`·`PVSS`, 무수정), 그리고 `verification/asic/pinmap.toml`·`scripts/asic/chip.py`의 조립에서 만든 최상위를 합쳤다. 최상위 port는 15개(`VDD`·`VSS` + 신호 13개), 패드 인스턴스 17개, 코어 1개다. NC 11개는 소자가 없는 frame `PAD80`이라 source에 인스턴스가 없다. 최상위를 쓰기 전에 GDS 금속 연결(KLayout, deck의 CONNECT 순서)과 핀맵이 같은지 확인했다.

## 결과

| 설계 | Calibre DRC | Calibre ANT | Calibre LVS | 오픈소스 쪽 같은 GDS 결과 |
| --- | --- | --- | --- | --- |
| `v_ternary8_top` | 0건 | 0건 | CORRECT (ports 15/15, nets 2096/2096, MN 1895/1895, MP 1895/1895), 경고 없음 | Netgen LVS 일치, KLayout 구현 규칙 113개 DRC 0건, antenna 0건 |
| `ternary8_sop28` | 0건 | 0건 | CORRECT (ports 15/15, nets 2129/2129, MN 2329/1947, MP 2195/1934, R 7/7; 축약 후 nets 869/869, instances 1406/1406) | KLayout 구현 규칙 113개 DRC 0건, antenna 0건, 칩 연결 검사 통과(탐침 174개 단선·합선 0, 코어 금속 성분 996개 갈라짐·합쳐짐 0) |

- 칩 LVS 경고는 `Unbalanced smashed mosfets were matched.` 하나다(28-pad 칩 C7과 같음). 패드 안 병렬 MOS를 합친 것이다. 추출 중 `SCONNECT` stamping 경고도 C7 로그와 글자까지 같다.
- `VIRTUAL CONNECT` 없이 supply error가 없었다. pad ring이 17개 pad의 VDD·VSS 레일을 VDD 한 net, VSS 한 net으로 잇는다는 KLayout 연결 검사와 같은 결론이다.
- NC `PAD80` 11개는 비교 net 수에 들어가지 않았다(초기 nets 2129/2129, 28-pad 칩과 같은 수).
- 규칙별 결과 수는 `calibre/rule_counts.csv`(DRC 209·ANT 12 RULECHECK, 코어·칩 모두 0)다.
- 코어 GDS는 흐름을 다시 돌리면 기록 시각 때문에 바이트가 달라질 수 있다. 같은 코어를 담은 칩 GDS는 같은 코드에서 바이트까지 같았다(두 번 실행).
- 판정 범위: DRC는 KLayout 구현 규칙 113개 범위에서 일치다. 옮기지 않은 96개 규칙은 미검증 `drc-unported-rules`에 남는다. 칩 LVS는 Calibre 쪽 결과다. 오픈소스 쪽은 금속 연결 검사와 코어 LVS만 있고 패드 내부 소자 LVS는 미검증 `gpio-internal-lvs`에 남는다.
- 핀맵 자체(NC 11개 미본딩 가능 여부, 팀장 승인)는 이 결과와 무관하게 미검증 `pinmap-25`에 남는다.

서버 이름·주소·계정·경로와 원본 로그는 공개 저장소에 넣지 않는다(SPEC 0019).
