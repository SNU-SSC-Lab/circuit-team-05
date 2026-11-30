# 서버 없는 PEX 후속 검증 (2026-11-30)

판정은 **불일치**다. 기본 흐름의 RC 규칙·허용오차·게이트는 바꾸지 않았다. C19 후보가 정확도 기준을 충족하지 못했으므로 C17을 열지 않았다. 이 기록은 기존 Calibre 데이터로 한 오프라인 개발 결과이며 새 상용 실행이나 현재 C13 코어의 PEX 검증이 아니다.

## 자료의 역할

| 자료 | 역할 | 상태 |
| --- | --- | --- |
| C5 | 기존 164개 패턴의 개발·교차 결합 진단 | 기존 상용 기준 3코너 사용 |
| C19 | 실제 OpenDB 도형의 표준 OpenRCX bench 보정 | Calibre xRC 3코너 오류·경고 0, 42,444 net·84,888 port |
| C17 | 다른 치수로 만든 독립 확인 자료 | 후보 고정 전 봉인 유지, 이번 작업에서 사용 안 함 |
| C20 | 직교/평행을 분리한 로컬 최소 재현 | 상용 실행 못 함, Calibre 일치 근거로 사용 안 함 |

`summary.json`의 `commercial_calibration`은 C19 상용 출력에서 유래한 파일 해시·net/단자/소자 수다. `development_comparisons`는 C5의 상용 기준과 로컬 OpenRCX 후보를 비교한 결과로, 상용 정답값을 대체하지 않는다. 큰 DSPF/SPEF·OpenDB·GDS는 저장소에 넣지 않고 해시로 출처를 식별한다. 서버 식별 정보나 인증 정보는 보관하지 않는다.

## 변환 보존과 parser 수정

`scripts/asic/rcx_reference.py`는 C19의 대문자 이름을 manifest의 원래 bench 이름으로 복원한다. 단위(F→pF)만 바꾸고 모든 R/C 구간과 단자를 유지한다. 원본 DSPF와 변환 SPEF를 독립 parser로 다시 읽어 모든 net의 접지·결합 C와 양 끝 R을 비교했다. 세 코너 모두 일치했고, 최대 수치 차이는 `summary.json`에 있다. 이 SPEF로 다시 만든 v1 규칙은 앞서 만든 C19 개발 후보와 **3코너 모두 바이트 동일**했다.

Calibre는 좌표 없는 내부 노드를 `*|S (n:6)`으로 쓰기도 한다. 기존 `pex_compare.read_dspf`가 닫는 괄호를 이름에 붙여 미확인 node로 처리한 오류를 고쳤다. C19에는 해당 annotation이 5,443개 있다. 기존 C5 비교 18개를 다시 계산한 결과 C5 기준 R/C가 바뀐 net은 0개였다. 이 수정으로 교차 결합 문제가 해결됐다고 해석하지 않는다.

보존 확인용 header 합계의 반올림 허용치 `2e-5`는 DSPF 출력 자릿수를 검사하는 값이며 추출 정확도의 허용오차가 아니다. 변환 성공도 정확도 합격이 아니다. 누락·중복·미확인 node, 끊긴 R 경로, 음수/비유한 값, header 합계 불일치는 실패다.

## 개발 비교 결과

같은 OpenROAD 26Q2-1164, 같은 C5 DEF·층별 저항, 결합 문턱 0.001 fF를 사용했다. 표는 본선만 남긴 DEF의 단일·평행·세 선 **106개 단위 길이 값** 중 최대 절대 오차다. 원본 DEF와 본선 DEF를 모두 비교한 18건은 JSON에 남겼다. 기본 폭만 고른 subset으로 합격 범위를 바꾸지 않았다.

| corner | 기존 MIPT 총 C | C19 v1 총 C | 기존 MIPT 같은 층 결합 C | C19 v1 같은 층 결합 C |
| --- | --- | --- | --- | --- |
| typical | 7.34% | 8.50% | 23.11% | 16.73% |
| bestRC | 7.44% | 8.77% | 22.39% | 17.14% |
| worstRC | 10.63% | 8.31% | 24.53% | 16.45% |

v1의 단위 R은 세 코너 모두 사실상 0% 오차다. 같은 층 결합 일부가 좋아졌지만 총 C가 나빠지는 경우가 있으며 사전 총 C ±5%, 결합 ±10% 제안을 여전히 넘는다. v2는 단위 총 C 최대 약 48~51%와 큰 R 오류가 있어 채택하지 않았다. 모든 구성에서 기존 C5의 직교 교차 6종은 결합 0을 냈다(Calibre 약 0.13~0.34 fF/교차). 규칙을 교체하지 않은 이유다.

## C5 실행 경로 확인

기본 규칙에서 `X_MET1xMET2_N10_V`(net ID 287)를 `-debug_net_id 287 -dbg 1`과 `set_debug_level RCX debug_net 1`로 추적했다. 이 victim은 `OverUnder Total Open`, `OverSubRC (No Neighbor)` 경로를 거치며 O/U fringe를 접지 C로 더하고 결합 C는 0으로 남았다. 같은 실행 조건의 평행선 `P_MET1_W1X_S1X_L200_A`(ID 59)에서는 결합 C가 양수다. 실행 로그 해시와 관측값은 `runtime_trace`에 있다.

실행 버전과 같은 [OpenROAD 08f67ee5ec의 extmeasure.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/08f67ee5ec/src/rcx/src/extmeasure.cpp)의 `computeAndStoreRC` 이웃 없음 분기는 fringe를 `updateTotalCap`으로 갱신한다. [extBenchDB.cpp](https://github.com/The-OpenROAD-Project/OpenROAD/blob/08f67ee5ec/src/rcx/src/extBenchDB.cpp)의 보정도 `cntxM` 결합을 ground에 합친다. 관측한 C5 경로는 교차 배선을 문맥 피복으로 처리한다는 설명과 일치한다. 임의의 모든 형상·모든 버전에서 결합 생성이 불가능하다는 증명은 아니다.

## 오프라인 재현

해시가 같은 C19 manifest·원본 DSPF·bench LEF를 준비하고 **새 출력 폴더**에서 실행한다. 아래 경로는 사용자가 준비한 파일의 예시이며 저장소는 큰 원본을 포함하지 않는다.

```sh
REPO=/path/to/checkout
python "$REPO/scripts/asic/rcx_reference.py" c19_manifest.json TEST_LVS.spf reference.spef
BENCH_LEF=bench.lef REFERENCE_SPEF=reference.spef MODEL_MODE=v1 CORNER=typical RULES=rcx.rules \
  openroad -no_init -exit "$REPO/verification/asic/rcx/from_reference.tcl"
```

`REPO`는 저장소 절대 경로다. OpenROAD 로그가 실제로 읽은 42,444 net·53,320 저항과 corner를 확인한다. 단순 종료 코드 0만으로 읽기 성공을 판단하지 않는다. parser·변환기의 작은 재현 시험은 저장소에서 `python -m unittest discover -s tests/asic -p test_rcx_reference.py -v`다.

실제 CI의 `asic-pex`와 전체 정확도 자격은 다르다. `pex` 미검증 항목을 닫지 않으며, GPIO/패키지·ESD·NC 본딩과 새 설계의 상용 대조도 이 기록으로 승인하지 않는다.
