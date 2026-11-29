# SPEC 0024 GPIO 패드 내부 LVS와 칩 LVS

- 상태: 구현·로컬 검증. `feat/gpio-pad-lvs`(main 16c6f59 위).
- 작성일: 2026-11-29.
- 관련 규약: RFC 0001 HW01~HW06, RFC 0002 DOC01~DOC04·PR01·AUTO01.
- 닫는 미검증 항목: `gpio-internal-lvs`(SPEC 0019 3절).

## What

KLayout 추출이 키트 GPIO 패드 셀 안의 소자(큰 ESD MOS, POLY2 저항, ESD 다이오드)를 키트 Calibre LVS deck과 같은 뜻으로 뽑는다. 그 위에서 두 가지를 한다.

1. 키트 GPIO 9종(PIC·POB4·POB8·POB24·PBCT4·PBCT8·PANA·PVDD·PVSS)의 GDS를 Virtuoso auCdl 원회로(K1)와 대조한다. 9/9 일치.
2. 흐름 검사 `asic-chip-lvs`를 오픈소스로 구현한다. 칩 GDS 전체(코어 + 패드 + frame)를 뽑아, 코어 schematic + 키트 표준셀 CDL + K1 패드 CDL로 만든 source와 Netgen으로 대조한다. Calibre가 CORRECT로 본 17-pad 칩 GDS(sha256 `181d5a48…`)에서 일치다.

| 결과 | 값 |
| --- | --- |
| GPIO 9종 (K1 auCdl ↔ 키트 GDS) | Calibre 9/9 CORRECT(1차 C4c) ↔ 오픈소스 9/9 일치 |
| 17-pad 칩 (같은 GDS) | Calibre CORRECT(C11, `golden/chip-openflow17-20261128`) ↔ `asic-chip-lvs` 일치 |
| 28-pad 칩 (이력, 같은 GDS·Calibre 실행의 source) | Calibre CORRECT(C7, `golden/lvs-20261128`) ↔ 오픈소스 일치 |
| 키트 표준셀 34종 (회귀) | 34/34 일치 그대로 |
| 코어 LVS `asic-lvs` (회귀) | 일치 그대로 |
| 일부러 틀린 입력 | 패드 CDL 15개, 칩 source 4개, 칩 GDS 2개 모두 불일치. 같은 회로로 바꾼 것 2개는 일치 |
| 미검증 목록 | `gpio-internal-lvs` 삭제, `asic-chip-lvs`는 더 이상 `unsupported` 허용 아님 |

## Why

`gpio-internal-lvs`의 닫는 조건은 "같은 GPIO CDL(K1)로 오픈소스 패드 셀 LVS 9/9 일치, 그것을 넣은 오픈소스 칩 LVS가 같은 칩 GDS의 Calibre 칩 LVS와 같은 판정"이었다. 지금까지 오픈소스 쪽은 칩에서 금속 연결(`asic-chip-connectivity`)과 코어 LVS만 봤다. 패드 안의 ESD 소자, 입력 저항, 패드와 코어의 소자 수준 연결은 Calibre만 확인했다. 학교 서버를 못 쓰게 되면 칩 GDS가 바뀔 때 패드 쪽을 확인할 방법이 없다.

## How

### 추출 (`scripts/asic/extract.py`)

키트 deck `Calibre/LVS/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_LVS.cal`(sha256 `4cebfddc…`)의 유도층을 그대로 옮겼다. 줄 번호는 그 파일 기준이다.

| 소자·연결 | deck 줄 | KLayout |
| --- | --- | --- |
| EXTLAYER(CAP·BJT·DIODE) 안에는 MOS·tap·S/D 없음 | 173, 182~183 | `NACT = (ACT AND NSD) − DIODE`, `PACT`도 같음 |
| tap | 185~186 | `NTAP = (NACT AND NWELL) NOT INTERACT POLY1`, `PTAP`도 같음 |
| MOS gate·S/D | 188~195, 305~313 | `NGATE`·`PGATE`, S/D는 gate에 맞닿은 조각만(TOUCH). bulk: PMOS = NWELL, NMOS = PSUB |
| P2RES | 200~201, 315~318 | `PPOLYRES = POLY2 AND (LVSD AND RES)`, 단자 = 그 POLY2의 LVSD 밖 부분. W = 맞닿은 변 길이/2, L = 면적/W |
| PDIODE | 243~252, 341~347 | seed = DIODE∩NWELL 중 P+ 양극이 있는 것. POS = 양극, NEG = seed 안 N+. W = 면적(양극∩LVSD)/0.2 µm, L = 면적(양극)/W |
| NDIODE | 243~247, 253~257, 349~355 | seed = DIODE∩PSUB 중 N+가 있는 것. POS = P+, NEG = N+. W = 면적(N+∩LVSD)/0.2 µm, L = 면적(N+)/W |
| 연결 | 264~288 | CONT로 MET1과 S/D·tap·POLY1·저항 단자·다이오드 단자. MET1~MET3, PAD–MET3 |
| 글자 | 159~168 | 최상위 셀의 POLY1·MET1~3·PAD 글자층(PADTXT 47 추가) |
| tap과 well | 289~290 `SCONNECT` | 아래 "약한 연결" |

PANA에서 Calibre 추출(1차 C4b)과 같은 값을 낸다: 저항 10개 W=2u L=10u, PDIODE·NDIODE 각 1개 W=120u L=10u. PIC 저항 W=4u L=24u.

**약한 연결(SCONNECT).** deck은 tap이 well에 net을 주기만 하고, tap 둘이 같은 well에 있어도 두 net을 잇지 않는다. 예전 추출은 p-tap을 모두 전역 VSS에 붙이고 n-well을 tap과 바로 이었다. 이러면 코어 VSS 금속이 끊겨도 기판을 통해 이어진 것으로 보여 열림을 숨긴다. 이제 두 번 뽑는다. 처음에는 tap과 well을 잇지 않고 tap마다 net을 찾는다. 두 번째에는 고른 tap만 well에 잇는다.

- n-well 하나에 tap net이 둘 이상이면 오류로 멈춘다(Calibre는 하나를 고르지만 어느 것인지 근거가 없다).
- 기판(PSUB = EXTENT를 0.05 µm 키운 것 − NWELL, 170~177줄)은 이름이 `VSS`인 net(`LVS GROUND NAME`, 93줄)의 tap만 잇는다. Calibre 칩 실행(C7·C11)의 로그 `Stamping conflict in SCONNECT … Net VSS is selected … Rejected nets: 29 30 31 32 33 34`와 같은 규칙이다. 같은 칩에서 오픈소스 추출도 VSS를 고르고 6개 net을 따로 둔다. VSS가 없거나 둘이면 오류로 멈춘다.

**자격 없는 소자는 멈춤.** PIPCAP(CAP), BJT, P2HRES(PHRI), 특수 well(PWELLi·HNWELL·HPWELL·DWELL·DNWELL·DPWELL) 층이 있으면 오류다. 키트 GPIO 9종과 칩에는 없다. ESDI·ESD·ESDD는 deck의 어떤 소자·연결에도 쓰이지 않으므로 그 아래 MOS는 보통 `nmos4`·`pmos4`다.

**패드 단독 실행의 레일 잇기.** `SSC_JOIN_NETS=VDD,VSS`는 Calibre 패드 실행 header의 `VIRTUAL CONNECT NAME "VDD" "VSS"`와 같다. 패드 셀 하나만 두면 레일이 칩의 pad ring 없이 떨어져 있기 때문이다. 칩·코어·표준셀 실행에는 쓰지 않는다.

### 비교 (`scripts/asic/lvs_reduce.py`, `verification/asic/netgen_setup.tcl`)

- 저항·다이오드를 CDL 형식(`RR1 a b $[p2res] m=1 w=4u l=24u`)과 추출 형식(`R$1 a b p2res W=4u L=24u`)에서 같게 읽는다. W·L·M 말고 다른 인자, 다른 모델, M·R·D·X 말고 다른 소자는 오류다.
- `m`은 W에 곱한다. Calibre가 PANA의 source `pdiode m=12 w=10u` ↔ layout 1개 W=120u를 CORRECT로 봤다(C4c, `LVS SPICE REPLICATE DEVICES NO`).
- 병렬 저항(같은 모델·같은 두 net·같은 L)은 W를 더한다(deck 80줄, C4c PANA의 `10 parallel layout resistors were reduced to 1.`). L이 다르면 합치지 않는다(더 엄격).
- 다이오드는 합치지 않는다(78줄 `LVS REDUCE PARALLEL DIODES NO`). 직렬 저항 합치기(81줄)는 `lvs_reduce`가 하지 않는다. Netgen이 W·L이 같은 직렬 저항만 스스로 합친다(12u+12u ↔ 24u 일치, deck과 같은 방향). W나 L이 다르면 합치지 않는다(deck보다 엄격). 2026-11-29 리뷰 M-1로 바로잡았다.
- auCdl의 빈 `.PARAM` 줄은 건너뛰고, 하위 회로 호출의 `/`는 빈칸으로 읽는다(Calibre `LVS SPICE SLASH IS SPACE YES`).
- `flatten_top`: 패드·칩 대조는 두 쪽을 한 회로로 평탄화한 뒤 줄인다. 계층 source(PIC → INV·INV2)와 평평한 layout이 같은 병렬 묶음을 갖게 하려는 것이다. 이미 `/`가 든 이름, 모르는 하위 회로, 재귀, 인자 있는 호출은 오류다.
- Netgen 허용오차 0을 `p2res`·`pdiode`·`ndiode`에도 건다(deck `TRACE PROPERTY R(P2RES)/D(PDIODE)/D(NDIODE) W W 0, L L 0`). 저항 두 끝은 바꿔도 되고(같은 PPLY2 층), 다이오드 POS/NEG는 바꾸지 않는다. 대상 소자 class가 한쪽에 하나도 없으면 setup이 멈춘다. Netgen은 setup 오류를 경고(`There were errors reading the setup file`)로만 찍으므로, 새 대조 경로는 이 문장도 실패로 본다.

### 칩 LVS (`scripts/asic/chip_lvs.py`, `flow.py`의 `asic-chip-lvs`)

source는 C7·C11의 Calibre source와 같은 방법으로 만든다. 칩 계획(`chip-plan.json`)의 사용 pad마다 K1 패드 하나를 둔다. 신호 pad의 PAD 단자는 패키지 net, 코어 쪽 단자(PIC `Y`, POB4 `A`)와 같은 이름의 코어 핀은 `core_<이름>` net이다. PVDD·PVSS와 코어 전원 핀은 VDD·VSS다. NC 자리는 소자가 없어 instance를 두지 않는다. 계획에 PIC·POB4·PVDD·PVSS 말고 다른 master가 있으면 오류다. layout은 칩 GDS를 평평하게 뽑는다(최상위 PAD 글자가 포트, 레일 잇기 없음). 흐름에서는 코어 LVS 뒤에 돈다(약 7초).

흐름 순서(`--target chip`)에서 추가한 단계는 `asic-chip-lvs`이고, 다른 단계의 순서는 같다.

### 변경 전

```mermaid
flowchart LR
  A[asic-chip-gds] --> B[asic-chip-connectivity] --> C[asic-chip-antenna] --> D[asic-extract] --> E[asic-lvs] --> F[asic-gate]
  X[asic-chip-lvs: unsupported 고정, 미검증 허용]
```

### 변경 후

```mermaid
flowchart LR
  A[asic-chip-gds] --> B[asic-chip-connectivity] --> C[asic-chip-antenna] --> D[asic-extract] --> E[asic-lvs] --> G[asic-chip-lvs 추가: 칩 전체 추출 + Netgen] --> F[asic-gate]
```

### 핵심 코드 차이

`scripts/asic/flow.py`:

```diff
-            checks['asic-chip-lvs'] = {'status': 'unsupported', 'detail': 'core LVS is separate; ...'}
 ...
         print('asic-lvs', checks['asic-lvs']['status'], flush=True)
+        if args.target == 'chip':
+            checks['asic-chip-lvs'] = chip_level_lvs(out, top)
-UNQUALIFIED_DEFAULT = frozenset({'asic-pex', 'asic-drc', 'asic-chip-lvs', 'asic-chip-timing', 'asic-pinmap'})
+UNQUALIFIED_DEFAULT = frozenset({'asic-pex', 'asic-drc', 'asic-chip-timing', 'asic-pinmap'})
```

`chip_level_lvs`에서 예외가 나면 `fail`이다(통과로 바뀌지 않는다). 칩 GDS가 없으면 `not_run`이다.

흐름이 만든 source(`lvs-chip/source.spice`)와 C11 Calibre source(`ternary8_sop28.cdl`)로 같은 GDS를 대조하면 둘 다 일치이고, 줄인 뒤 소자 수가 같다.

### K1 CDL을 저장소에 넣은 이유

`verification/reliability/golden/gpio-lvs-20261128/cdl/`에 받은 그대로 넣었다(`.cdl`은 `.gitattributes`에서 LF 고정). 근거는 그 폴더 README에 적었다. 요약: 원회로는 공개 키트에 OA로 이미 있고, OA를 CDL로 바꾸는 데는 Virtuoso가 필요해 CI가 다시 만들 수 없으며, 파일에 서버 정보가 없다. 상용 도구 출력이라 golden 규칙에 맞고 baseline-guard가 변경을 막는다. 키트 원본 파일(GDS·deck·OA)은 여전히 넣지 않는다.

### 시험 (`tests/asic/test_gpio_lvs.py`)

| 묶음 | 필요한 것 | 내용 |
| --- | --- | --- |
| `PadCdlTests`, `PassiveTests`, `FlattenTests`, `ChipSourceTests` | 없음 | K1 sha256, 저항·다이오드 읽기·합치기·오류, 평탄화 이름·오류, 칩 source 모양 |
| `NetgenPassiveTests` | Netgen | 저항 W·L·끝, 다이오드 크기·방향·종류 → 불일치. 저항 끝 바꿈·병렬 나눔 → 일치 |
| `KitGpioTests` | KLayout, Netgen, `SSC_TEST_NSPL_KIT` | 9/9 일치. 틀린 CDL 15개(아래) 불일치, 같은 회로 2개 일치. 레일 잇기 없이 PIC를 뽑으면 VSS net 둘이 한 기판에 있어 추출이 멈춤(Calibre C4는 supply error로 멈춤) |
| `ChipRunTests` | KLayout, Netgen, `SSC_TEST_CHIP_RUN`(흐름 결과 폴더) | 칩 일치. source: 패드↔코어 교차, 패드 저항 L, ESD finger, PVSS 하나 뺌 → 불일치. GDS: 코어 VSS·VDD 공급선 끊음 → 불일치 |

틀린 패드 CDL 15개: PIC 저항 L·W·끝, PIC ESD NMOS finger 16→15, PIC 입력 보호 NMOS W, POB4 PMOS W, POB4 인버터 연결, POB24 NMOS source, PBCT4 gate, PANA 다이오드 m·L·방향, PANA 저항 L, PVDD clamp finger, PVSS clamp L. 같은 회로: PANA 저항 `m=1 w=20u` → `m=2 w=10u`, PVDD `W=720u m=2` → `W=1440u m=1`.

코어 공급선을 끊은 GDS는 예전 추출(전역 VSS)이면 기판을 통해 이어진 것으로 보여 일치가 났을 경우다. 지금은 코어 쪽 tap이 거부 net이 되어 불일치다.

## 한계

- deck이 하는데 하지 않는 줄이기: 직렬 MOS(77줄), W나 L이 다른 직렬 저항(81줄, 같은 W·L은 Netgen이 합침), L이 다른 병렬. 모두 일치를 불일치로만 바꿀 수 있다.
- n-well 하나에 tap net이 둘인 경우와 기판에 VSS가 없거나 둘인 경우는 Calibre가 하나를 고르지만 여기서는 멈춘다. 지금 칩·패드·표준셀에는 없다.
- `LVS FILTER UNUSED OPTION AB RC RE RG`(85줄)는 옮기지 않았다. 쓰이지 않는 소자가 있으면 오픈소스 쪽만 불일치가 난다(엄격한 쪽). 지금 칩에는 없다.
- PIPCAP·BJT·P2HRES는 자격이 없다(층이 있으면 멈춤).
- 패드 대조는 Calibre header 한 줄(`VIRTUAL CONNECT NAME`)과 같은 레일 잇기를 쓴다. 칩 대조는 쓰지 않는다.
- Calibre 근거는 GDS 2건(28-pad, 17-pad)과 패드 9종이다. 칩 GDS가 바뀌면 기준점에서 Calibre 칩 LVS를 다시 받는다(CHECKPOINT 제출 조건).
- 추출은 datatype 0만 읽는다. deck은 `LAYER MAP` 없이 번호만 써서 Calibre는 모든 datatype을 읽는다. 그래서 deck 층 번호(0~60)에 datatype이 0이 아닌 도형(글자 제외)이 있으면 멈춘다. 지금 칩·키트 GDS는 모두 datatype 0이다.

## 2026-11-29 리뷰 반영

리뷰 판정은 "수정 필요, Critical 없음"이었다. 레이아웃 쪽 반례(패드 11개, 칩 4개, 기판 tap 합성 4개)도 모두 불일치이거나 추출이 멈췄다.

| 지적 | 고친 것 |
| --- | --- |
| I-1 평탄화가 같은 이름의 `.SUBCKT` 두 개 중 첫째를 조용히 씀 | `flatten`이 대소문자 무시로 같은 이름을 만나면 `duplicate .SUBCKT` 오류(평탄화 안 할 때와 같은 규칙). 리뷰 반례(INV 두 정의)를 `FlattenTests.test_duplicate_subcircuit_stops`로 |
| I-2 datatype 0만 읽음 | 위 "한계"의 멈춤. `DatatypeTests`: MET1 `32/1`로 D와 VSS를 잇는 도형, CAP `53/1` → 멈춤. `42/1` 글자만 있으면 그대로 추출 |
| M-1 직렬 저항 설명이 실제와 다름 | `lvs_reduce.py`·`netgen_setup.tcl`·이 문서를 고침. Netgen이 W·L이 같은 직렬 저항만 합친다(`NetgenPassiveTests.test_series_resistors_merge_only_when_equal`) |
| M-2 코어 추출이 `SSC_JOIN_NETS`·`SSC_TOPS`를 지우지 않음 | `flow.py`의 `asic-extract` 환경에서 지운다 |
| M-3 코어 LVS 콘솔 검사에 setup 경고가 빠짐 | `flow.py`가 칩 LVS와 같은 `chip_lvs.CONSOLE_ERROR`를 쓴다 |
| M-4 음성 시험이 CI에서 건너뜀 | 워크플로는 고치지 않았다. `asic.yml`은 단위 시험 전에 키트를 `$RUNNER_TEMP/nspl`에 받아 둔다. 그래서 `KitGpioTests`·`KitMutationTests`는 GitHub Actions에서 `SSC_TEST_NSPL_KIT`가 없어도 그 키트를 쓴다(`fetch_pdk.py`가 남긴 sha256 표식이 고정 tarball과 같을 때만). `ChipRunTests`는 흐름 결과 폴더가 필요한데, 단위 시험이 `run_asic` 전에 돌아 워크플로를 고치지 않고는 CI에서 돌릴 수 없다 |
| M-5 칩 레이아웃 쪽 소자 반례가 시험에 없음 | 남김. 리뷰의 칩 레이아웃 반례(PIC 저항 우회, ESD finger 제거, PVDD clamp 제거, 공급선 절단 + 이름으로 가리기)는 모두 fail이었다. 시험으로 옮기는 것은 다음 일 |

## 검사 기록 (2026-11-29, 로컬)

| 검사 | 결과 |
| --- | --- |
| `qualify_cells.py --cells (GPIO 9종) --cdl golden/gpio-lvs-20261128/cdl --join VDD,VSS --flatten` | 9/9 일치 (`verification/asic/gpio-qualification.json`) |
| `qualify_cells.py --all` (키트 표준셀) | 34/34 일치 (`verification/asic/cell-qualification.json` 해시 갱신) |
| `chip_lvs.py` C11 GDS + C11 Calibre source / 흐름이 만든 source | 둘 다 일치, ports 15, MOS 3876·P2RES 7(줄인 뒤 두 쪽 같음), 거부 net 6 |
| `chip_lvs.py` C7 GDS + C7 Calibre source | 일치 |
| WSL `run_asic.py --target chip --gate` | 종료 0, `asic-chip-lvs` pass, `asic-lvs` pass. 칩 GDS sha256 `181d5a48…`(C11과 같은 바이트) |

## RFC 확인

RFC 0001의 연산·통신·오류·리셋 규칙과 정답 모델은 바꾸지 않는다. RTL을 바꾸지 않고 LVS 검사 범위만 넓힌다.

RFC 0002 DOC01~DOC04에 따라 이 문서는 구현 계획과 결과 기록이며 제작 규약을 정하지 않는다. 칩 LVS 일치는 키트 LVS deck 범위에서 오픈소스 판정이 같은 GDS의 Calibre 판정과 같다는 근거일 뿐 제출 승인이 아니다. 사실(Calibre 결과, 오픈소스 실행 결과)과 구현 판단(약한 연결에서 VSS를 고르는 규칙, 평탄화, K1 CDL을 저장소에 넣은 결정)을 나눠 적었다. PR01·AUTO01에 따라 기능 브랜치에서 PR로 검토받는다. golden·미검증 목록·대응표를 바꾸므로 SPEC 0019의 기준점 PR(우회 머지) 절차를 따른다.
