---
name: install-extension-skills
description: "Creator의 Extension 스킬 목록·버전을 확인하거나 사용자가 요청한 개인 설치·업데이트를 관리한다. 영상 제작이나 Core 공통 스킬 설치에는 사용하지 않는다."
---

# Creator 스킬 설치

프로젝트 전용 스킬이다. [설치 목록](../../INSTALLATION.json)의 common만 개인 설치 대상으로 삼는다. 프로젝트 폴더나 Core를 대상으로 설치하지 않는다. Core 공통 스킬의 설치와 구분한다.

프로젝트 루트에서 아래 명령을 실행한다. Claude는 에이전트 값을 claude로 바꾼다. 개인 설치 요청이 없으면 조회로 끝낸다.

```text
python -B extension/skills/install-extension-skills/current/scripts/manage_extension_skills.py --agent codex --catalog
python -B extension/skills/install-extension-skills/current/scripts/manage_extension_skills.py --agent codex --target-root "<개인 스킬 절대경로>" --skill create-shorts
```

도구는 프로젝트 Core 또는 인접한 Agent-Core-Maintainer의 공개 설치기를 검증해 사용한다. 다른 위치는 검증한 Core의 절대경로를 `--core-root`로 지정한다. 해당 설치기가 없으면 호환 버전이 필요하다고 알린다.

설치 요청과 실제 개인 폴더를 확인하고 plan_id와 버전·대상·상태를 대조한다. 같은 계획 명령에 `--apply --plan-id <ID>`를 붙여 적용한다. 신규 설치와 수정 없는 구버전만 교체한다. current·newer는 유지하며 conflict는 보존하고 차이를 알린다. 영수증을 임의로 생성하지 않는다. 적용 뒤 재조회하여 current와 파일 해시를 확인한다. 실패 시 복구 결과와 남은 경로를 알린다. 게시나 제품 실행은 포함하지 않는다.

## 관리 범위

개인 설치본은 각 스킬의 current가 정본이며 source는 이관 당시 자료다. 실행 파일이나 지침을 변경하면 INSTALLATION.json의 해당 버전을 올린다. 위 예시에서 --skill을 생략하면 전체 공통 패키지를 대조한다.

Creator 안에서는 제작 총괄이 참조하는 .agents/skills의 해당 절차와 도구 연결을 사용한다. 동일 작업을 개인 설치본이나 플러그인으로 반복하지 않는다. 프로젝트의 조사·게시·채널 진단 절차와 개인 절차가 공유하는 동작을 변경하면 양쪽을 대조하고 프로젝트 번들 검사와 독립 설치 검사를 수행한다.
