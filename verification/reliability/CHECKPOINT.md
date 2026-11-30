# 기준점 절차 (상용 도구 재실행)

> **2026-11-30 현재:** 학교 서버 사용이 종료돼 아래의 새 상용 실행 절차를 수행할 수 없다. 절차는 이력과 재현 방법으로 보존한다. 기존 C5 개발 자료·C19 보정 자료로 오프라인 작업을 하고 C17은 후보 고정 전까지 봉인한다([오프라인 결과](golden/pex-offline-20261130/README.md)). 새 상용 근거가 필요한 규칙·설계·GDS 변경을 과거 판정만으로 검증 완료로 승격하지 않는다. PR 회귀 CI는 이미 저장된 근거로 계속 운영한다.

신뢰성 대응표(`table.md`)의 근거를 상용 도구로 다시 받는 절차다(SPEC 0019 4절). PR마다 하는 일이 아니다. 아래 시점에만 사람이 수동으로 실행하고, 결과 요약을 기준점 PR로 넣는다. 다음 사람이 같은 방법으로 근거를 갱신할 수 있게 순서를 고정한다.

## 1. 언제

| 시점 | 다시 받는 근거 |
| --- | --- |
| 새 DRC 규칙 묶음을 KLayout으로 옮겼을 때 | 새 규칙의 fixture Calibre 판정. 대응하는 규칙을 `ported`에서 `verified`로 올린다 |
| 도구 버전을 바꿨을 때(KLayout 0.30.x 등) | 모든 `verified` 규칙의 fixture 판정, 변형본 판정과 실제 칩 대조. 변형본 golden의 형상 해시는 KLayout 0.28.16으로 계산했으므로(`meta.klayout_version`) 버전이 바뀌어 해시가 달라지면 `check-mutations`가 실패한다 |
| 제출 직전 최종 GDS | 최종 칩 GDS의 Calibre DRC·ANT·LVS와 같은 GDS의 오픈소스 판정. RTL이 `golden/synth-*`의 RTL과 다르면 그 RTL로 Genus를 다시 돌려 합성 대조(PR마다는 흐름 검사 `asic-synth-equiv`가 Yosys netlist만 본다) |
| 제출 GDS가 바뀌었을 때 | 바뀐 제출 GDS의 키트 Calibre DRC·ANT·LVS 전체. 아래 "제출 조건" |

**제출 조건.** 제출 GDS가 바뀌면, 상용 서버를 쓸 수 있는 동안 키트 Calibre DRC·ANT·LVS 전체를 다시 돌려 결과를 기준점으로 남긴다. ETRI 담당자는 칩 레이아웃을 개략적으로 확인하지만 제출 DB의 DRC를 재수행하지는 않는다(2026-11-28 운영기관 회신). 그래서 제출본 DRC는 전부 팀 책임이다. KLayout은 PR마다 verified 규칙만 판정하고, 아직 옮기지 않은 규칙이 남아 있는 동안 Calibre 전체 결과를 대신하지 못한다. 결과는 칩 결과 형식(5절, `golden/chip-<이름>-YYYYMMDD/`)으로 넣고, 같은 GDS의 KLayout 판정을 함께 적는다.

생성기(`scripts/asic/drc_cases.py`)를 고쳐 `verified` 규칙의 fixture 정의가 바뀐 경우도 그 fixture의 golden이 사라지므로 기준점이 필요하다. 변형본 생성기(`scripts/asic/mutate.py`, `scripts/asic/mutate_v2.py`)를 고쳐 같은 seed에서 다른 형상이 나오는 경우도 같다.

## 2. 누가

- 실행: 프로젝트 담당자 승인 하에 사람이 수동으로 한다. 에이전트가 상용 도구를 스스로 실행하지 않는다.
- 학교 서버: 계정 주인의 동의와 상용 도구 실행 창구가 있을 때만 쓴다. 학교 서버는 우리 것이 아니고 계정도 빌린 것이다.
- 기준점 PR 승인: 도재겸 한 명이 근거를 확인한 뒤 PR 화면에서 우회 머지한다(ruleset의 `bypass_mode: pull_request`). 근거 파일·미검증 목록·규칙 상태를 바꾸는 PR은 필수 체크 `baseline-guard`가 일부러 실패하므로 우회 머지가 기록으로 남는다. 같은 PR에는 `baseline-label` job이 `baseline-change` 라벨을 붙이고, `.github/CODEOWNERS`가 도재겸에게 리뷰를 요청한다(리뷰 요청일 뿐 필수 승인이 아니다). 우회 머지는 `baseline-guard`만 실패하고 나머지 필수 체크가 모두 통과한 PR에만 한다. 에이전트는 머지하지 않는다.
- RFC나 정답 모델도 함께 바꾸는 PR은 RFC 0002 PR01에 따라 팀장(김령교)의 승인을 받은 뒤 병합한다. 기준 파일(golden·대응표·미검증 목록·규칙 상태)만 바꾸는 기준점 PR은 이 조항의 대상이 아니다. 기준 파일과 RFC나 정답 모델을 함께 바꾸는 PR은 팀장(김령교)의 승인과 도재겸의 근거 확인·PR 우회 머지가 모두 필요하다(SPEC 0019).

## 3. 방법

1. **입력 묶음을 먼저 만든다.** 저장소의 커밋을 정하고, 그 커밋에서 입력을 만든다.
   - DRC fixture: `python scripts/asic/drc_selftest.py`로 fixture GDS와 `selftest.json`을 만들고 tarball로 묶는다.
   - 칩: 오픈소스 흐름 출력 GDS(`python scripts/run_asic.py --target chip`) 또는 최종 GDS, LVS source netlist.
2. **입력 해시를 기록한다.** tarball·GDS·netlist·키트 deck 파일의 sha256을 실행 전에 적는다. DRC deck은 `scripts/asic/drc_catalog.py`의 `SOURCE_SHA`(`6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f`)와 같아야 한다.
3. **상용 도구를 무수정 deck으로 실행한다.** 키트 header에서 최상위 셀 이름만 바꾸고 규칙 본문은 고치지 않는다. DRC는 결과 수 제한을 풀고(`DRC MAXIMUM RESULTS ALL`), fixture는 GDS 하나마다 한 번씩 실행한다.
4. **결과를 저장소 밖으로 가져와 요약한다.** 서버에서 받은 원본 보고서·로그는 저장소 밖에 보관한다. 서버 이름·주소·계정·경로는 요약에 옮기지 않는다.
5. **golden을 만든다.** DRC fixture는 아래 5절의 `reliability.py import`로 만든다. 칩 결과는 `summary.json`과 `README.md`를 손으로 적되, 판정은 상용 보고서에 있는 값만 옮긴다.
6. **대응표를 고친다.** `table.json` 칸의 판정·범위·근거·갱신일을 고치고 `python scripts/asic/reliability.py render --table verification/reliability/table.json --out verification/reliability/table.md`로 `table.md`를 다시 만든다. 새 규칙이 검증됐으면 `verification/asic/drc-rules.json`의 `golden_compared`를 true로 바꾼다. 근거가 생긴 미검증 항목은 `unverified.json`에서 같은 PR로 뺀다.
7. **기준점 PR을 연다.** PR 본문에 실행 날짜·도구 버전·deck 해시·입력 해시와, `baseline-guard`가 실패하는 이유를 적는다.

golden은 상용 도구 출력이나 원본 규칙 문서에서만 만든다. 오픈소스 결과로 golden을 만들거나 덮어쓰지 않는다. 기존 golden 폴더는 고치지 않고, 새 실행은 새 날짜 폴더(`golden/<이름>-YYYYMMDD/`)에 넣는다.

## 4. 서버에 흔적을 남기지 않는 규칙

- 작업 폴더는 권한 700의 새 임시 폴더 하나만 쓰고, HOME도 그 안으로 지정해 도구 설정·캐시가 계정 홈에 쌓이지 않게 한다.
- 입력은 해시를 확인한 묶음만 올리고, 다른 사용자의 파일이나 설정을 읽거나 바꾸지 않는다.
- 끝나면 결과를 받은 뒤 임시 폴더 전체를 지우고, 접속에 쓴 SSH 키를 서버의 허용 목록과 내 쪽에서 모두 제거한다.
- 서버 식별 정보(호스트 이름·사용자·실행 경로)가 들어간 보고서 머리말은 보관용 사본에서 자리표시자로 바꾸고, 저장소에는 넣지 않는다.

## 5. golden 형식과 `reliability.py import`

### DRC fixture (`golden/drc-fixtures-YYYYMMDD/golden.json`)

- `meta`: `calibre_version`, `deck_sha256`, `fixture_tarball_sha256`, `generator_commit`, `run_date`, 그리고 fixture 해시 출처.
- `fixtures[]`: `gds`, `rule`(대상 규칙), `case_sha256`(fixture 정의 해시), `calibre`(`fired`/`clean`/`refused`), `target_count`, `other_rules`, `refused_reason`.
- 대조 기준은 대상 규칙의 발동 여부뿐이다. 마커 수와 대상 밖 규칙 발동은 기록만 한다. Calibre가 거부한 fixture는 사유가 붙은 제외로 보이며, 제외만 있는 규칙은 근거가 없는 것으로 본다.

입력은 두 개다. `calibre_counts.csv`는 fixture마다 한 줄(`gds,target_rule,target_rule_count,other_rules_fired,status,calibre_exit,run_ms`)이고, `other_rules_fired`는 `규칙:수;규칙:수` 형식이다. 거부된 fixture는 `calibre_exit`가 0이 아니며, 같은 실행의 로그(`results/<fixture>.calibre.log`)에서 첫 `ERROR:` 줄을 사유로 가져온다. `selftest.json`은 1단계에서 만든 KLayout 결과다.

```
python scripts/asic/reliability.py import --counts calibre_counts.csv --selftest selftest.json \
  --out verification/reliability/golden/drc-fixtures-YYYYMMDD/golden.json \
  --calibre-version v2023.4_17.10 \
  --deck-sha256 6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f \
  --fixture-tarball-sha256 <입력 묶음 sha256> --generator-commit <fixture 생성 커밋> --run-date YYYY-MM-DD
```

- `--deck-sha256`이 `drc_catalog.SOURCE_SHA`와 다르면 거부한다.
- `--out`이 이미 있으면 덮어쓰지 않고 멈춘다.
- 만든 뒤 `python scripts/asic/reliability.py check --selftest selftest.json --golden verification/reliability/golden --out 새폴더`로 대조하고, 검증된 규칙이 모두 일치하는지 확인한다.

### DRC 변형본 (`golden/drc-mutations-YYYYMMDD/golden.json`)

키트 셀(과 선택적으로 코어 GDS 창)의 도형 하나를 고친 GDS를 Calibre로 하나씩 검사한 결과다. 형상 해시(`geometry_sha256`)로 묶는다. 입력은 Calibre 발동 규칙 표(`gds,rules_fired,calibre_exit,run_ms,calibre_error`), 변형본 `manifest.json`, `mutate.py hash`로 낸 형상 해시다.

```
python scripts/asic/mutate.py hash --gds-dir 입력묶음폴더 --out geometry.json
python scripts/asic/reliability.py import-mutations --counts counts.csv --manifest 입력묶음폴더/manifest.json \
  --geometry geometry.json --out verification/reliability/golden/drc-mutations-YYYYMMDD/golden.json \
  --generator scripts/asic/mutate_v2.py --calibre-version v2023.4_17.10 \
  --deck-sha256 6c01207311236d148dc183576fa8f5156e1a21d40a19609322c810fa919c4f0f \
  --corpus-tarball-sha256 <입력 묶음 sha256> --run-date YYYY-MM-DD --klayout-version <형상 해시를 계산한 KLayout>
```

- 저장소에 없는 입력(우리 흐름의 코어 GDS)에서 만든 변형본은 `--checkpoint-only-source 파일이름`으로 표시한다. CI는 이것을 다시 만들지 않고 `not_regenerated`로 세며, 기준점에서 같은 파일을 `check-mutations --core-gds`로 주면 비교한다.
- 만든 뒤 `python scripts/asic/reliability.py check-mutations --kit 키트폴더 --out 새폴더`로 모든 변형본 golden을 대조한다. 예시와 필드 설명은 `golden/drc-mutations-20261128/README.md`(1차, `mutate.py`)와 `golden/drc-mutations-20261128b/README.md`(2차, `mutate_v2.py`)에 있다.

### 칩 결과 (`golden/chip-<이름>-YYYYMMDD/summary.json`)

실행일, 도구 버전, deck 해시와 무수정 여부, 입력 GDS·source netlist 해시, 설계별 DRC·ANT 결과 수와 LVS 판정(ports·nets·소자 수)을 적는다. 같은 GDS의 오픈소스 판정이 있으면 함께 적는다. 칩 LVS가 있으면 source netlist의 구성(코어 schematic·표준셀 CDL·패드 auCdl)과 각 부분의 해시, `VIRTUAL CONNECT` 사용 여부를 적는다. Calibre 보고서(`.rep`, `lvs.rep`)와 규칙별 결과 수를 `calibre/`에 넣을 수 있다. 머리말의 서버 경로·계정은 자리표시자로 바꾼 것만 넣고, 넣은 파일의 해시를 `summary.json` `meta.reports`에 적는다. 예시는 `golden/chip-openflow17-20261128/`(보고서 포함), `golden/chip-openflow-20261128/`, `golden/chip-v2-20261128/`이다. 칩 GDS가 바뀌어 다시 받으면 새 폴더를 만들고 옛 폴더는 이력으로 둔다. GDS·source netlist·로그 자체는 저장소에 넣지 않는다.

### GPIO 원회로와 패드 LVS (`golden/gpio-lvs-YYYYMMDD/`)

키트 GPIO 셀의 Virtuoso auCdl 원회로를 `cdl/<셀>.cdl`에 받은 그대로 넣고, 그 CDL ↔ 키트 GDS의 Calibre LVS 결과를 `summary.json`에 적는다. 칩 결과와 달리 netlist 자체를 넣는 유일한 경우다. CI가 OA를 CDL로 다시 만들 수 없고, `asic-chip-lvs`가 PR마다 이 CDL을 source로 쓰기 때문이다(이유는 `golden/gpio-lvs-20261128/README.md`). 키트가 바뀌어 다시 받으면 새 폴더를 만들고 `scripts/asic/chip_lvs.py`의 `PADS`를 옮긴다. 오픈소스 쪽은 `qualify_cells.py --cdl <폴더>/cdl --join VDD,VSS --flatten`으로 다시 대조해 `verification/asic/gpio-qualification.json`을 갱신한다.

### 미구현 규칙 fixture (`golden/<이름>-YYYYMMDD/golden.json`, `meta.pending` = true)

KLayout 구현이 없는 규칙의 fixture golden이다. 항목 형식은 DRC fixture golden과 같고, `group`(묶음)과 `deck`(DRC/ANT)이 더 있다. `reliability.py check`는 이 파일을 읽지 않고, `python scripts/asic/reliability.py check-pending`이 fixture 정의(`scripts/asic/drc_cases_pending.py`)와 1:1인지와, Calibre가 판정한 fixture에서 정의의 `fail`이 Calibre 판정과 같은지만 확인한다. fixture 정의는 생성한 파일을 그대로 옮겨 `case_sha256`이 Calibre가 읽은 GDS의 manifest 값과 같게 한다. 가설(`fail`)이 Calibre와 다르면 정의를 Calibre 판정으로 고치고, golden 항목에 Calibre가 읽은 정의의 해시를 `run_case_sha256`으로 남긴다. Calibre가 입력을 거부한 fixture는 정의를 고치지 않고 `refused`와 사유로 남긴다(사유가 붙은 제외, 첫 묶음의 0169·0170과 같음). `raises`는 우리 GDS 작성기나 KLayout이 오류를 내는 경우에만 쓴다.

규칙을 KLayout으로 옮기면 그 fixture를 `scripts/asic/drc_cases.py`로 옮기고(같은 `case_sha256`), 규칙을 `drc_cases_pending.py`의 `MOVED_RULES`에 넣는다. golden 항목은 pending 파일을 고치지 않고 새 fixture golden 폴더로 그대로 복사한다(`meta.moved_from`·`moved_from_sha256`). `check-pending`은 pending golden에 남은 항목 중 다음을 모두 만족하는 것만 `moved`로 센다: 규칙이 `MOVED_RULES`에 있고, `drc-rules.json`에서 verified이며(그래서 `check`가 그 규칙의 fixture golden 항목을 모두 `drc_cases.py`와 대조하고 하나라도 사라지면 실패한다), pending 정의가 없고, fixture golden에 같은 해시·규칙·Calibre 판정이 있다. 하나라도 어긋나면 실패다. 첫 사례는 키트 ANT deck 12개 검사(102개, `golden/ant-fixtures-20261128/`, SPEC 0020), 두 번째는 DRC deck 금속·via·PAD 17개 규칙(228개, `golden/drc-fixtures-20261128c/`, SPEC 0021), 세 번째는 SKEW·POLY2 저항 11개 규칙(49개, `golden/drc-fixtures-20261128e/`, SPEC 0023), 네 번째는 active·poly·implant·contact 21개 규칙(142개, `golden/drc-fixtures-20261128d/`, SPEC 0021 묶음 3), 다섯 번째는 well·tap·poly antenna 8개 규칙(C1a 56개 `golden/drc-fixtures-20261128h/`, C10 11개 `golden/drc-fixtures-20261128i/`, SPEC 0021 묶음 2)이다. C10 항목은 두 번째 pending golden(`drc-unported-20261128b`)에서 옮겼다. 같은 절차가 pending golden 두 개에 그대로 걸린다. 전역 플래그 ACUTE·NONSIMPLE의 fixture는 규칙이 아니라 옮기지 않고, KLayout 입력 검사 시험이 pending 항목과 대조한다(SPEC 0023). 옮긴 규칙은 변형본 golden 두 개(`check-mutations --kit`)에서도 Calibre와 같아야 verified로 올린다.

**이미 옮긴 규칙의 해석 확인 묶음(2026-11-29, C10).** 옮긴 뒤 남은 의문(맞닿은 연결, WITH WIDTH 대각선 목, 45° 저항 등)을 묻는 fixture는 저장소 밖에서 한 생성기로 만들어 한 번에 Calibre로 돌린다. 생성기 파일은 `drc_cases_pending_<묶음>.py`로 통째 옮긴다(guard가 막는 `math.ceil` 같은 것만 같은 값으로 바꾸고 132개 해시가 manifest와 같은지 확인). 결과는 셋으로 나눈다.
- verified 규칙의 fixture는 `drc_cases.py` 끝에 같은 정의를 만드는 코드로 넣고(해시 같음), 새 fixture golden 폴더(`golden/drc-fixtures-20261128g/`, `golden/ant-fixtures-20261128b/`)로 바로 import한다. pending을 거치지 않는다. 가설과 다른 Calibre 판정은 정의를 고치고 `run_case_sha256`·`correction`을 남긴다(`0072`, `0114`).
- 미구현 규칙과 전역 플래그의 fixture는 새 pending golden(`golden/drc-unported-20261128b/`)으로 넣고 `drc_cases_pending.records()`의 새 그룹(`C10`)으로 정의를 묶는다.
- 다른 작업자가 맡은 묶음(묶음 3)의 fixture 33개는 그 묶음의 PR이 가져갔다(`golden/drc-fixtures-20261128f/`, `MOVED_RULES`라 `C10` 그룹에서 빠짐).
- 묶음 2는 `C10` 그룹의 자기 규칙 fixture 11개를 pending golden에서 새 폴더로 옮겼다(`golden/drc-fixtures-20261128i/`). `2.ACT.T1`·`T2`의 8개와 전역 플래그 15개는 남는다. 묶음 2 마무리(C15)가 그 8개를 `golden/drc-fixtures-20261129b/`로, C1a의 T1·T2 18개를 `-20261129a/`로 옮겼고, C15 22개는 새 폴더 `-20261129c/`에 넣었다. `C10` 그룹에는 전역 플래그 15개만 남는다.
처음 대조에서 KLayout이 Calibre와 다르면(놓침 2개, 더 잡음 1개, 맞닿음 입력 오류 4개) KLayout 쪽을 고친 뒤 golden과 함께 넣는다. 정의를 고쳐 맞추지 않는다.
- 해석 결과는 fixture가 물은 범위까지만 일반화한다. C10의 `BY` 맞닿음 근거는 CONT–MET1뿐이므로 다른 `BY` 쌍의 맞닿음은 antenna 입력 오류로 남긴다(2026-11-29 리뷰 I-1). 다음 Calibre 묶음 후보: VIA1이 MET1·MET2에, VIA2가 MET2·MET3에, CONT가 POLY·ALL_SD·CONT_ANTENNA에 변·꼭짓점만 닿은 경우를 쌍마다 하나씩(나머지 연결은 겹침).

### 합성 대조 (`golden/synth-YYYYMMDD/summary.json`)

같은 RTL로 Genus netlist를 받고(서버), 로컬에서 Genus netlist와 Yosys netlist를 각각 RTL과 대조한다. 흐름 검사 `asic-synth-equiv`와 같은 스크립트다. 검사는 포트·클록 구조 검사, 다음 상태 형식 증명, 리셋 뒤 출발 조건(유계 SAT)이다. Genus netlist는 저장소에 넣지 않고 sha256만 적는다. 같은 RTL·netlist를 Conformal LEC으로도 대조해 상용 판정을 따로 남긴다(`golden/synth-lec-YYYYMMDD/`, 아래).

```
python scripts/asic/synth_equiv.py --netlist <Genus netlist> --liberty <키트 tt Liberty> --out <새 폴더> --cell-models <키트 Verilog 셀 모델>
python scripts/asic/synth_equiv.py --netlist <결과>/synth/netlist.v --liberty <키트 tt Liberty> --out <새 폴더> --synth-log <결과>/synth/synth.log --cell-models <키트 Verilog 셀 모델>
```

- 두 실행 모두 `summary.json`의 `status`가 `pass`여야 한다(포트·클록 구조 통과, 모든 짝 증명, 리셋 뒤 출발 조건 통과, 셀 모델 다름 없음). `problems`가 비어 있어야 한다.
- Yosys가 FSM을 다시 부호화하면 합성 로그(`synth.log`)의 `FSM_RECODE` 표가 필요하다. 없으면 상태 레지스터를 짝짓지 못해 실패한다.
- 같은 팀 시험을 두 netlist에 돌린 결과(시험, 증명 아님)와 일부러 고친 netlist가 실패하는 확인을 함께 적는다. golden에는 상용 출력(Genus netlist 해시·`report_gates`)과 오픈소스 판정 기록을 나눠 적는다. 예시는 `golden/synth-20261128/`이다.

### 합성 상용 판정 (`golden/synth-lec-YYYYMMDD/summary.json`)

Conformal LEC으로 RTL(golden) ↔ netlist(revised)를 대조한다. 키트 Liberty를 `read library -liberty -both`로 읽고 `set flatten model -seq_constant`, `add compared points -all`, `compare`를 쓴다. 2026-11-28 실행(`golden/synth-lec-20261128/`)에서 배운 것:

- 레거시 dofile은 `$env(X)`를 풀지 못한다. 셸 환경 변수는 `$X`로 쓴다.
- Yosys netlist는 flop 인스턴스 이름이 일련번호이고 상태 레지스터를 one-hot으로 다시 부호화한다. `read fsm encoding <표> -golden`(합성 로그 `FSM_RECODE` 표를 Conformal 형식으로 옮긴 것)과 `set mapping method -nets`를 함께 쓴다. 부호표만 주면 기능 기반 매핑이 짝을 잘못 지어 Non-equivalent가 날 수 있다(0.68 netlist에서 26개).
- 판정 조건: `report verification`의 Compare Results가 PASS, Non-eq 0, Abort 0, 미매핑은 unreachable만. golden에는 `verification.rpt`·`statistics.rpt`·`unmapped.rpt`와 dofile 변경 diff, 실패한 실행의 보고서를 함께 둔다.

## 6. 첫 사례

2026-11-28 실행이 첫 기준점이다. Calibre `v2023.4_17.10`, 키트 deck 무수정으로 다음을 받았다.

- DRC fixture 427개(첫 묶음 기록): 425 일치, 2개 Calibre 거부(dbu). 아래 둘러싸기 묶음과 합치면 451개 중 449개 일치, 2개 제외(금속·via·PAD 묶음 228개, SKEW·POLY2 저항 묶음 49개, active·poly·implant·contact 묶음 142개와 그 추가 시험 33개를 더한 지금은 903개 중 901개 일치, 2개 제외. 2026-11-29 well·tap·poly antenna 묶음 67개를 더해 970개 중 968개, 묶음 2 마무리의 tap 거리 26개와 C15 22개를 더해 1,018개 중 1,016개). 입력 묶음 sha256 `a125b25350f984c46dde3d9c73f172bd085508ac540eddb35b86709e18a394d8`, 생성 커밋 `303bcb6` → `golden/drc-fixtures-20261128/`
- 둘러싸기 경계 fixture 24개(`0427`~`0450`): 24개 모두 정의의 기대값과 같음 → `golden/drc-fixtures-20261128b/`. 두 묶음을 합쳐 fixture 451개 중 449개 일치, 2개 제외(2026-11-28 첫 기준점 기록)
- 키트 셀 변형본 695개(1차, `mutate.py`): 81개 Calibre 거부(자기 교차) → `golden/drc-mutations-20261128/`
- 키트 셀 604개 + 코어 창 196개 변형본 800개(2차, `mutate_v2.py`): Calibre 거부 0 → `golden/drc-mutations-20261128b/`
- 오픈소스 흐름 코어·SOP28 칩의 DRC·ANT·LVS → `golden/chip-openflow-20261128/`(28-pad 핀맵). 핀맵을 17개 사용으로 바꾼 뒤(같은 날 3차) 새 코어·칩 GDS의 DRC·ANT·코어/칩 LVS → `golden/chip-openflow17-20261128/`
- 2026-11-29(C13): 흐름 변경(SPEC 0017 5-1, 빈 코어 행의 FILL 제거·Yosys 0.33 고정) 뒤 17-pad 코어·칩 GDS의 DRC·ANT·코어/칩 LVS → `golden/chip-openflow17b-20261129/`(DRC 0·ANT 0·LVS CORRECT, 지금 칩 행 근거. C11 폴더는 이력)
- 1차 K1·C4c(같은 날): 키트 GPIO 9종 Virtuoso auCdl과 그 Calibre 패드 LVS 9/9 CORRECT → `golden/gpio-lvs-20261128/`(2026-11-29 저장소에 넣음, SPEC 0024)
- v2 칩의 DRC·ANT·LVS → `golden/chip-v2-20261128/`
- 2차(같은 날): 아직 KLayout에 없는 113개 규칙·전역 플래그·ANT deck 12개 검사의 fixture 857개 → `golden/drc-unported-20261128/`(ANT 102개는 KLayout 이식 뒤 `golden/ant-fixtures-20261128/`로, 금속·via·PAD 17개 규칙의 228개는 `golden/drc-fixtures-20261128c/`로, SKEW·POLY2 저항 11개 규칙의 49개는 `golden/drc-fixtures-20261128e/`로, active·poly·implant·contact 21개 규칙의 142개는 `golden/drc-fixtures-20261128d/`로, well·tap·poly antenna 8개 규칙의 56개는 `golden/drc-fixtures-20261128h/`로 옮김), 코어·SOP28 칩·표준셀 34종·GPIO 9종 LVS → `golden/lvs-20261128/`, OpenSTA ↔ Tempus 타이밍 → `golden/sta-20261128/`, ngspice ↔ Spectre → `golden/spice-20261128/`, Calibre xRC 기준 자료(파일은 저장소 밖) → `golden/pex-reference-20261128/`, 같은 RTL의 Genus·Yosys netlist ↔ RTL 형식 증명(Genus netlist는 저장소 밖) → `golden/synth-20261128/`
- 3차(같은 날, 서버 묶음 K4·L1): 흐름의 새 SDC를 Tempus가 읽은 기록 → `golden/sdc-tempus-20261128/`, Conformal LEC RTL ↔ Genus·Yosys 0.33·0.68 → `golden/synth-lec-20261128/`
- 3차(같은 날, C10): 묶음 3 규칙의 추가 시험 도형 33개(꺾인·45° 게이트, 꼭짓점 맞닿음, 오목 implant 모서리 등) → `golden/drc-fixtures-20261128f/`(pending을 거치지 않고 `drc_cases.py`에 바로 넣음)
- 4차(2026-11-29, C14): 층 부재 판정(SPEC 0025)의 직접 증거. 위반이 났던 fixture에서 GDS 층 하나를 지운 변형본 177개 → `golden/drc-vacuity-20261129/vacuity.json`(`reliability.py check`가 읽는 `golden.json`과 섞이지 않게 이름을 달리함). 집계 스크립트는 `TOTAL Result Count = N (M)`의 공백 수에 기대지 않게 쓴다(첫 집계가 `= 1  (1)`을 0으로 읽었다)

## 7. 2026-11-28 실행에서 배운 절차

### 서버에 파일을 남기지 않기

- 실행 스크립트 첫머리에 `umask 077`과 `unset HISTFILE`을 둔다. fixture GDS와 deck 링크는 실행 폴더에 잠깐 두고 실행이 끝나면 바로 지운다.
- 결과를 받기 전에 서버 쪽에서 보고서·로그 머리말의 서버 식별 정보를 자리표시자(`<host>`, `<user>`, `<rundir>`, `<work>`, `<calibre>`)로 바꾼다. 압축된 로그(`.gz`) 안도 바꾼다.
- 서버에 python이 없으면 측정·집계는 결과를 받은 뒤 로컬에서 같은 스크립트로 한다(2차 K2).
- 끝나면 임시 폴더 전체를 지우고, 지웠다는 사실을 결과 README에 적는다.

### 결과 정리 방식

- 묶음마다 `REQUEST.md`(정확한 명령·header 변경), `SHA256SUMS`(입력), 결과 README(도구 판, deck·입력 sha256, 실제 명령, 지시서와 다르게 한 점)를 둔다.
- 결과 CSV는 열을 고정한다(`gds,target_rule,target_rule_count,other_rules_fired,status,calibre_exit,run_ms`). `status`는 실행 상태일 뿐이고, 의도와의 비교는 로컬에서 한다.
- 저장소에는 판정에 필요한 요약(`golden.json` 또는 `summary.json` + `README.md`)과 해시만 넣는다. DSPF·SPEF·svdb·GDS·원본 보고서는 저장소 밖 근거 묶음에 두고, README에는 실행일과 sha256으로 가리킨다. 로컬 컴퓨터 경로도 적지 않는다.
- 두 도구를 비교할 때는 입력을 같게 만든 방법을 적는다. 이름 형식 차이(SPEF의 인스턴스 `X` 접두어, 넷 이름 대소문자)를 로컬에서 고쳤다면 고친 규칙과 개수, 고친 파일의 sha256을 남긴다. 한 도구만 읽는 제약 문법(OpenSTA 전용 `delete_from_list`)은 다른 도구용 사본을 만들고 정확한 diff를 적는다. 흐름 SDC는 2026-11-28부터 표준 `get_ports` 나열이라 Tempus가 그대로 읽는다(`golden/sdc-tempus-20261128/`).

### deck 수정이 불가피할 때

키트 deck은 고치지 않는 것이 원칙이다. 그래도 그대로는 실행이 안 되면(2차 C5: PEX deck이 batch xRC를 거부) 다음 순서를 지킨다.

1. 먼저 header만으로 해결되는지 시험하고, 안 되면 그 오류 문구를 기록한다.
2. 키트 deck은 그대로 두고 실행 폴더에 사본을 만든다.
3. 바꿀 줄의 정확한 diff를 실행 전에 파일로 적어 둔다(`expected_*.diff`). 실행 스크립트는 사본과 키트 deck의 실제 diff가 이 파일과 한 글자라도 다르면 멈춘다.
4. 실행 폴더마다 실제 diff와 사본의 sha256을 남기고, golden README에 diff 전문을 적는다(`golden/pex-reference-20261128/README.md`).
5. header에 줄을 더한 경우도 같은 방식으로 기록한다(GPIO 단독 LVS의 `VIRTUAL CONNECT NAME "VDD" "VSS"`, `golden/lvs-20261128/README.md`).
