---
name: install-extension-skills
description: "Creator의 Extension 스킬 목록·버전을 확인하거나 이 프로젝트 내부의 설치·업데이트를 관리한다. 영상 제작이나 Core 공통 스킬 설치에는 사용하지 않는다."
---

# Creator 스킬 설치

[설치 목록](../../INSTALLATION.json)의 버전 있는 project만 이 프로젝트 안에서 관리한다. Core의 common과 동명인 자체 스킬은 등록하지 않는다. Codex는 프로젝트의 `.agents/skills`, Claude Code는 `.claude/skills`만 사용한다. 설치기 자신은 진입 전용이다.

프로젝트 루트에서 실행한다. Claude Code는 agent 값을 claude로 바꾼다.

```text
python -B extension/skills/install-extension-skills/current/scripts/manage_extension_skills.py --agent codex --catalog
python -B extension/skills/install-extension-skills/current/scripts/manage_extension_skills.py --agent codex
```

두 번째 명령은 전체 계획만 출력한다. 한 종을 선택하려면 `--skill <이름>`을 붙인다. 실제 설치 요청이 있을 때만 버전과 대상을 대조한 동일 명령에 `--apply --plan-id <ID>`를 붙인다. 적용 후 재조회하여 current와 영수증 해시를 확인한다. native는 프로젝트 Git 관리 진입으로 설치기가 교체하지 않는다. newer는 유지하고 conflict는 덮어쓰지 않는다. 복구가 필요하면 대상과 이전 상태를 확인한다.

소유 프로젝트에 연결된 Core 공개 CLI만 사용한다. 다른 프로젝트의 스킬을 처음 복사하거나 변경을 선별 도입한 뒤에는 이곳의 정본·버전과 테스트만 유지한다. 자동 동기화와 개인 폴더 배포는 하지 않는다. 기존 개인 설치본의 삭제·이동은 별도 이전 범위다.

Codex에서 쇼츠·신작 조사·채널 코치·게시 설명은 기존 제작 번들의 실행본을 사용한다. native 진입은 프로젝트 Git 이력에서 복원하고 제작 번들의 파일 해시를 검사한다. 게임 순위는 이 설치기로 관리한다. 동일 작업을 개인 설치본이나 플러그인으로 반복하지 않는다.
