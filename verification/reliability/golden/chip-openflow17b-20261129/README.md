# filler 빈 행을 고친 17-pad 흐름 출력의 Calibre 검사 (2026-11-29)

오픈소스 흐름(`python scripts/run_asic.py --target chip`)이 만든 코어 `v_ternary8_top`와 SOP28 칩 `ternary8_sop28` GDS를 상용 도구 Calibre로 검사한 결과다. DRC·ANT·LVS를 돌렸고, 같은 GDS의 오픈소스 판정도 함께 적는다. 대응표(`../../table.json`)의 다음 칸의 근거다(SPEC 0019 2절).
- `drc-chip-openflow`
- `lvs-core`
- `lvs-chip`
- `antenna`의 칩 부분

다시 받은 이유는 흐름이 바뀌었기 때문이다(SPEC 0017 5-1).
- 논리 셀 없는 코어 행의 FILL을 지운다. 전에는 FILL만 있는 행의 NSD·PSD가 ACT와 닿지 않아 `5.NSD.bad1`·`6.PSD.bad1` 위반이 났다.
- 흐름의 Yosys를 CI와 같은 0.33으로 고정했다. 그래서 netlist가 달라졌다(논리 437셀).
- 이 GDS의 코어 맨 위 3행은 셀이 없다.

핀맵과 pad 배치는 `../chip-openflow17-20261128/`(Yosys 0.68 netlist, 빈 행 없음)과 같다. 그 폴더는 이력으로 그대로 둔다.

`summary.json`의 Calibre 값은 Calibre 보고서에서 옮겨 적었고, 손으로 판정을 고치지 않는다. `calibre/`에는 상용 도구 출력만 넣었다.
- Calibre 보고서: DRC·ANT `.rep`, LVS `lvs.rep`
- 규칙별 결과 수: `rule_counts.csv`
- 실행별 요약: `summary.csv`

보고서 머리말의 서버 경로·계정은 서버에서 `<work>`·`<user>`로 바꾼 상태 그대로다. 저장소에 넣지 않은 것은 sha256만 적는다: GDS, source netlist, 로그, 추출 netlist, 서버 쪽 README.

## 실행 조건

| 항목 | 값 |
| --- | --- |
| 실행일 | 2026-11-29 |
| 도구 | Calibre `v2023.4_17.10` |
| PDK | 공개 tarball `NSPL_05CMOS_PDK_260820.tar.gz` sha256 `2e49115a08f6af96c1f8433130ad4316551b5eba9001a3133905b544166af954` |
| DRC deck | 키트 `Calibre/DRC/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal` 무수정, sha256 `6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`, RULECHECK 209개 |
| ANT deck | 키트 `Calibre/ANT/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal` 무수정, sha256 `80dc257e6778121ab9a61a444d0e82c79999dc785d8e6aa5a6a2a5318c7b94b5`, RULECHECK 12개 |
| LVS deck | 키트 `Calibre/LVS/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_LVS.cal` 무수정, sha256 `4cebfddc77ab6b4fb20e869281a895be9933a900670c98ff792ed5204c6366e0`. header `lvs_header.cal` sha256 `59617401426050047494e0ef64976e463ea97a809832a0d5bde8de24fdbf05f2` |
| header | 키트 header에서 최상위 셀 이름만 바꿈. `DRC MAXIMUM RESULTS ALL`. 칩 LVS에 `VIRTUAL CONNECT` 없음 |
| 실행 방식 | DRC·ANT는 `calibre -drc -hier`, LVS는 `calibre -lvs -hier -spice` |
| 흐름 | 브랜치 `fix/filler-empty-rows` 커밋 `baaba42`, 새 clone, Yosys 0.33(고정), `run_asic.py --target chip --gate` 종료 0 |
| KLayout | KLayout `0.28.16`. 같은 GDS에 다음을 실행했다 |
| | - `scripts/asic/drc_audit.py` 확장 profile(main의 verified 규칙 124개, PR #22 묶음 3의 145개) |
| | - 흐름의 antenna 검사(12개) |
| | - 칩 연결 검사·칩 LVS |

## 입력

| 파일 | 뜻 | sha256 |
| --- | --- | --- |
| `v_ternary8_top.gds` | 코어(칩 안의 코어와 같은 실행) | `5d464abf394a310da942ff8309d7f0fd1b09371be9e0c2e98290e6f8bb198876` |
| `ternary8_sop28.gds` | SOP28 칩(17-pad 제안 핀맵) | `b0f6a841fb49a41675345c374c58a312b75e3f3108690d2b6fbfcd412abb02d0` |
| `schematic.spice` | 코어 LVS source(흐름의 `lvs/schematic.spice`) | `95d8ef7d9f3aae47f3975be6e44cb1bc43adfc44863710842d086c9fd3c351bb` |
| `cells.spice` | 키트 표준셀 CDL(흐름의 `technology/cells.cdl`) | `281efca41e93e7f88cf59e18e64159f9772111cfee1f86647cbd6ac3703e9f11` |
| `ternary8_sop28.cdl` | 칩 LVS source(`../chip-openflow17-20261128/`과 같은 방식) | `ffe70fe7f49358f0d30a8f7f527c2e48997c9fb6b1b236384ded7eb7789b49d1` |

## 결과

| 설계 | Calibre DRC | Calibre ANT | Calibre LVS | 오픈소스 쪽 같은 GDS 결과 |
| --- | --- | --- | --- | --- |
| `v_ternary8_top` | 0건 | 0건 | CORRECT (ports 15/15, nets 2185/2185, MN 1946/1946, MP 1946/1946), 경고 없음 | Netgen LVS 일치, KLayout 구현 규칙 DRC 0건(124·145개), antenna 0건 |
| `ternary8_sop28` | 0건 | 0건 | CORRECT (ports 15/15, nets 2218/2218, MN 2380/1998, MP 2246/1985, R 7/7; 축약 후 nets 908/908, instances 1559/1559) | KLayout 구현 규칙 DRC 0건(124·145개), antenna 0건, 칩 연결 검사 통과, 칩 LVS(`asic-chip-lvs`, Netgen) 일치(ports 15, NMOS 1993·PMOS 1985·P2RES 7) |

- `5.NSD.bad1`·`6.PSD.bad1`은 코어·칩 모두 0건이다. FILL을 지운 빈 행 3개는 위반이 아니다. 고치기 전 CI 코어에서는 KLayout이 3+3건을 냈다.
- 칩 LVS 경고는 `Unbalanced smashed mosfets were matched.` 하나다(C7·C11과 같음).
- 추출 중 `SCONNECT` stamping 경고(VSS 선택, 거부 net 6개)도 C7·C11과 같다.
- `VIRTUAL CONNECT` 없이 supply error가 없었다.
- 규칙별 결과 수는 `calibre/rule_counts.csv`다(DRC 209·ANT 12 RULECHECK, 코어·칩 모두 0).
- 코어 GDS는 흐름을 다시 돌리면 GDS 머리의 날짜만 달라진다. 칩 GDS는 같은 코드에서 바이트까지 같았다(두 번 실행).
- 판정 범위: DRC 일치는 KLayout 구현 규칙 범위에서다. 옮기지 않은 규칙은 미검증 `drc-unported-rules`에 남는다.

서버 이름·주소·계정·경로와 원본 로그는 공개 저장소에 넣지 않는다(SPEC 0019).
