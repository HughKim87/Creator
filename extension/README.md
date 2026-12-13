# Extension

- 목적: 앞으로 추가되는 YouTube·영상·제작 workflow·스킬·개별 작업과 runtime 데이터를 core와 분리해 소유한다.
- 읽는 시점: 기반 변경이 아닌 YouTube·영상·제작 workflow·skill·task·runtime·example·report 작업을 분석, 실행, 재개, 검증, 생성 또는 변경할 때.
- 책임: 프로젝트 에이전트가 승인 범위 안에서 유지하고, 사용자가 목표·보호 데이터·외부 효과를 승인한다.
- 상태: 활성 확장 영역.
- 관련 권위: 루트 `PROJECT_RULES.md`와 그 startup이 선택한 current-state document.

## 배치

| 위치 | 책임 |
|---|---|
| `rules/` | YouTube·영상·제작 행동에만 적용되는 조건부 작업 규칙 |
| `docs/` | YouTube·영상·workflow 계약과 사용자 가이드; `docs/reports/`는 요청된 유지보수 보고 |
| `src/` | 도메인·workflow 구현 |
| `config/` | Git 제외 local capability의 버전·무결성·재설치 metadata |
| `schemas/` | extension payload 구조 |
| `tests/` | extension 회귀와 수직 acceptance test |
| `examples/` | 보호 데이터가 아닌 실행 예시 |
| `reports/` | 과거 보존 보고서. 새 유지보수 보고의 위치는 `docs/reports/` |
| `work/` | 기존 작업 자료와 유지보수 설계. 기존 파일은 이전 승인 전 보존 |
| `jobs/` | Git 제외 영상별 입력·작업·출력·상태·로그 |
| `data/` | 실행 시 생성되는 disposable record·event |
| `inputs/` | 영상별 보호 원본; Git 제외 |
| `outputs/` | 영상·SRT·썸네일·업로드 패키지 같은 보호 파생물; Git 제외 |
| `.runtime/` | active owner와 설치·재구축 경로가 있는 로컬 도구·모델·의존성 cache; Git 제외 |
| `../.agents/skills/` | 저장소 전체에서 자동 발견되는 Codex skill source |
| `skills/` | [Creator 설치 목록](skills/INSTALLATION.json)과 [설치 절차](skills/install-extension-skills/WORKFLOW.md), [쇼츠](skills/create-shorts/WORKFLOW.md)·[게임 순위](skills/game-ranking-kr/WORKFLOW.md)·[신작 조사](skills/korean-game-research/WORKFLOW.md)·[채널 진단](skills/youtube-channel-coach/WORKFLOW.md)·[챕터와 해시태그](skills/youtube-timestamp-hashtag/WORKFLOW.md) |

공통 구현·스킬·workflow 개선은 main의 이 영역에 추가한다. 개별 영상 작업은 main의 `jobs/<job-id>/`에 격리한다. [단일 작업 공간](docs/WORKSPACE.md)의 CLI와 공용 runtime catalog를 사용한다. extension 작업을 이유로 core 구현·계약·규칙을 자동 변경하지 않는다.

## 활성 영상 owner

반복 제작의 목적·실제 입력별 실행 연결은 [목적별 제작 경로](docs/domain/youtube/VIDEO_PURPOSE_WORKFLOWS.md)를 참조한다. 공통 규칙과 편집 프로필을 복제하지 않는다. 합성 renderer의 장면 재개에는 [입력·설정 결속 cache](src/video_scene_cache.py)를 사용할 수 있으며, 실제 합성·의미 검수와는 별도 기능이다.

| 작업 | 단일 owner | 경계 |
|---|---|---|
| 촬영 전 근거 패키지 | [YouTube evidence pack 계약](docs/domain/youtube/YOUTUBE_EVIDENCE_PACK_CONTRACT.md) | 대본·편집·파생물 생성 제외 |
| 촬영 후 영상 분석·컷 편집·Premiere XML | [영상 편집 workflow 계약](docs/domain/youtube/VIDEO_EDITING_WORKFLOW_CONTRACT.md) | 보호 데이터는 exact 항목·목적 승인 필요 |

영상 편집 작업은 두 계약의 범위를 섞지 않는다. 세션 원문·버전별 보고서·작업별 수치를 운영 규칙의 owner로 사용하지 않는다.

영상 편집 SRT 검증·명시 정리, legacy cut CSV 이관, timeline 다중 진단과 `premiere-cs6-v4` XML 생성은 `python -m video_editing`이 소유한다. 활성 전달 계약은 sequence·편집 근거·검수·delivery를 하나로 묶은 `examples/video-edit-timeline-v2.json`이다. v1 timeline·contract는 v2 `working_candidate`로 이관하는 입력에만 사용할 수 있고, `sequence-v5`는 내부 legacy byte 호환 회귀일 뿐 사용자 전달 경로가 아니다. 채택 전 v2 payload는 선언된 Git 제외 scratch에 두며, 후속 `approved_delta`가 소비하는 `current`·`approved` 기준본은 exact protected evidence owner로 승격해 superseded·expiry까지 보존한다. 실제 `inputs/`·`outputs/` 경로는 exact 항목과 목적을 승인받은 작업에서만 사용한다.

과거 영상 spine·분석 문서에서 영상 편집 지식을 환류할 때도 촬영 후 영상 편집 workflow 계약을 domain owner로 사용한다. 범용 파일 추출·정리 절차는 `PROJECT_RULES.md`가 별도로 선택하며 extension이 다시 소유하거나 foundation rule을 직접 라우팅하지 않는다.

## 기반 adapter와 증거 경계

| 책임 | 구현·검증 owner | 경계 |
|---|---|---|
| `VIDEO_JOB` next-step·resume·boundary | [workflow engine](src/video_workflow/engine.py), [engine 회귀](tests/test_video_workflow_engine.py) | deterministic 상태 엔진이며 실제 browser·NotebookLM 실행과 사용자 승인은 [영상 제작 조정 skill](../.agents/skills/coordinate-video-production/SKILL.md)이 소유 |
| workflow 학습·복잡성 후보 | [aggregate learning](src/learning/metrics.py), [learning 회귀](tests/test_learning_metrics.py) | 보호 원문·개별 보고를 보존하지 않는 aggregate-only 계산; 실제 production 표본 전 효과를 주장하거나 rule을 자동 변경하지 않음 |
| Core export consumer·game pilot | [domain conformance](src/domain_conformance.py), [통합 실행점](../scripts/export_conformance.py), [conformance 회귀](tests/test_export_conformance.py) | 같은 Core manifest의 empty·YouTube·최소 game consumer 구조 검증이며 실제 게임 제작·독립 배포 증거가 아님 |

synthetic fixture 통과는 production 작업 완료, 실제 앱 검증, 사용자 승인으로 승격하지 않는다. `.runtime/` 항목은 현재 skill·code에서 참조되고 설치 또는 재구축 방법을 설명할 수 있을 때만 active capability로 유지한다. 과거 보고서의 tool 사용 사실이나 output 존재만으로 참조 없는 binary를 현재 runtime evidence로 보존하지 않는다.

## 관리되는 local runtime

단계 0의 비보호 기술 시험은 내부 모듈 [`review_proxy.py`](src/video_editing/review_proxy.py)와 [합성 회귀](tests/test_video_editing_review_proxy.py)가 소유한다. `render_fixture_proxy`는 `extension/data`의 exact 작업 scratch 안에 있는 합성 source만 받아 lossless MKV와 메모리상의 기술 증거를 만들며, 보호 경로·덮어쓰기·audio hole·지원하지 않는 효과를 거부한다. 초기 지원 범위는 단일 CFR source, sample-aligned 정상 속도 컷, 연속 독립 A/V다. `verify_fixture_binding`은 실제 source/proxy bytes와 editorial identity를 대조하지만 review run의 진위나 실제 지각 검수를 보증하지 않으며 semantic·app·user 상태를 올리지 않는다. 이 모듈은 사용자 XML 전달 진입점이 아니고, 기존 guarded writer·v2 schema·package 공개 API는 그대로다.

저장소 root에서 `PYTHONPATH=extension/src`와 bytecode 금지 조건으로 `python -B -m unittest discover -s extension/tests -p test_video_editing_review_proxy.py -v`를 실행한다. Windows와 manifest의 FFmpeg가 있을 때만 실제 렌더 시험이 수행되며, skip은 capability 통과가 아니다. 테스트는 이번에 만든 임시 fixture만 정리한다. 실제 A/V reviewer·Premiere operator 증명과 보호 source 지원은 별도 미완료 범위다.

[`local-runtime-v1.json`](config/local-runtime-v1.json)은 ignored `.runtime/` binary·model 자체가 아니라 component role·version·tree hash·critical file hash·license·source·reinstall 경계를 소유한다. FFmpeg는 공용 영상 probe·변환 도구이고, whisper.cpp는 선택적 offline backend다. 기존 `video-to-srt`의 faster-whisper primary backend를 암묵 교체하지 않는다.

tree hash는 각 파일의 `POSIX 상대경로|byte 크기|SHA-256` 행을 상대경로 기준 ordinal 정렬하고 LF와 마지막 LF로 직렬화한 뒤 SHA-256을 계산한다.

clean clone에서 runtime 전체가 없으면 optional `absent`이며 전체 프로젝트 실패가 아니다. 현재 workspace에서 보존 runtime을 요구하고 실제 실행까지 검증할 때는 다음 gate를 사용한다.

```powershell
python -B extension/src/local_runtime.py --require-present --probe
```

manifest와 실제 tree·critical hash가 다르거나 component 일부만 존재하면 `drift/incomplete`로 실패한다. runtime 파일은 계속 Git에서 제외하며 manifest·schema·verifier·synthetic test만 commit한다.

## 영상 편집 규칙 소유

활성 영상 편집 규칙의 조건부 선택은 소비 저장소 루트 `PROJECT_RULES.md`의 단일 route가 소유한다. 이 문서는 도메인 구조와 실제 workflow owner만 안내하며 병렬 규칙 라우터로 사용하지 않는다.

독립 영상에서 실패가 반복되어 보류 항목의 승격을 검토할 때는 [영상 편집 규칙 후보](docs/domain/youtube/VIDEO_EDITING_RULE_CANDIDATES.md)를 근거로 사용한다. 후보 문서는 현재 운영 규칙이나 기본 합격값이 아니다.

## Core 의존 경계

- extension은 `PROJECT_RULES.md`가 선택한 승인된 foundation interface만 사용한다.
- extension 문서와 규칙은 foundation rule을 직접 라우팅하지 않고, 사용자의 상위 route를 따른다.
- foundation은 domain extension을 import하거나 extension owner를 소유하지 않는다.
- foundation interface가 부족하면 임시 우회 구현을 조용히 추가하지 않고, boundary rule의 새 interface 검토 gate를 따른다.
- foundation 변경이 필요하면 사용자의 exact 승인 경계를 먼저 확인한다.

## 원본 장면·삭제·피드백 검사

XML 두 전달 경로는 최신 `--editorial-state-json`을 필수로 받는다. [`editorial_state.py`](src/video_editing/editorial_state.py)는 원본 기준 필수 장면 보존, 실제 삭제의 검토 누락, 사용자 피드백의 stale 검증을 차단한다. `editorial-check`와 `record-feedback`의 필드·실행·한계는 위 영상 편집 workflow 계약의 「원본 장면 설계와 최신 피드백 입력」이 소유한다. 후보 preflight는 v2를 사용하며 관찰 recorded와 기술 passed를 구분한다. 예시는 [`editorial-state-v1.json`](examples/editorial-state-v1.json), 회귀는 [`test_video_editing_editorial_state.py`](tests/test_video_editing_editorial_state.py)다.

## Core와 대응하는 Extension 구조

같은 기능을 신설·개편할 때 연결한 Core의 공개 계약과 실제 공개 폴더를 먼저 확인한다. 상대 계층, 폴더명과 파일명, 대소문자, 진입 링크를 맞추고 소비자 전용 경로는 유지한다. 공개 진입에 영향이 있는 차이는 이곳에 명시한다.

스킬은 Core의 `skills/INSTALLATION.json`, `SOURCES.json`, 각 스킬의 `WORKFLOW.md`, `current/`, `codex/`, `claude/`를 따른다. `source/`는 원본이 있을 때만 보존한다. 공급자는 `extension-creator`이며 설치기는 프로젝트 전용이다. 프로젝트에 연결된 Core의 공개 설치기를 사용한다. 설치기 변경 시 검증 후 어댑터의 SHA-256을 갱신한다.

개인 폴더에 배포하지 않는다. Codex에서 쇼츠·신작 조사·채널 코치·게시 설명은 `.agents/skills`의 프로젝트 실행본과 제작 번들로 관리한다. 쇼츠는 스크립트·HTML·자료도 current와 일치해야 한다. 신작·채널·게시 설명은 프로젝트 전용 연동을 보존하고 변경 시 관련 패키지와 함께 검토한다. 신작 일정 대조에는 [프로젝트 대조 도구](skills/korean-game-research/current/scripts/compare.py)를 사용할 수 있다. 게임 순위는 [프로젝트 설치기](skills/install-extension-skills/current/SKILL.md)로 관리한다. 배포 변경 시 해당 버전을 올리고 `python -B -m unittest discover -s extension/tests -p "test_create_shorts*.py"`와 제작 번들 검사를 실행한다.
