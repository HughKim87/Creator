# 후보 manifest와 helper

helper는 Python 표준 라이브러리와 이미 설치된 ffmpeg를 쓴다. 후보 판단/ASR은 에이전트 책임이다. JSON은 UTF-8, 시간은 초/end exclusive, source는 absolute, file은 review root 내부 상대경로다.

```json
{
  "mode": "auto",
  "job_id": "example-job",
  "source": "D:/videos/example.mp4",
  "source_label": "example.mp4",
  "source_duration": 1800.0,
  "actual_listening": "not_run",
  "clips": [{
    "id": "001", "revision": "r1", "title": "한 가지 오해와 답", "category": "설명",
    "reason": "질문과 실제 사례의 답이 함께 있습니다.",
    "quality_pass": true, "effect": "처음의 질문이 답까지 시청을 유도할 수 있다.",
    "upload_title": "이 설정, 정말 효과가 있을까?", "description": "직접 확인한 결과입니다.",
    "hashtags": "#설정 #실험", "history": ["r1 첫 편집"],
    "parts": [{"start": 40, "end": 45}, {"start": 48, "end": 54}],
    "file": "videos/001-r1.mp4", "active": true,
    "caption_status": "aligned", "caption_method": "ASR word timestamps",
    "captions": [{"start": 0.2, "end": 2.3, "text": "원음에서 확인할 문구"}],
    "uncertain": [{"id": "word-1", "start": 0.2, "end": 2.3, "text": "현재 표현", "alternatives": ["다른 표현"], "reason": "원음과 전사가 다름"}]
  }]
}
```

ID는 숫자 문자열이며 제외 후 재사용하지 않는다. parts 합이 preview 길이다. captions/uncertain 시간은 **합성 clip** 기준이다. parts나 불확실 문구가 달라지면 revision을 갱신한다.

caption_status는 `unverified`, `aligned`, `user_confirmed`. unverified는 동기화 자막을 숨기고 최종 gate는 거부한다. uncertain의 빈 배열은 에이전트가 그 근거를 확보한 경우만 쓴다. helper가 숨은 오인식을 발견하지는 않는다.

active=false는 페이지에서 숨기며 선택 기록/파일은 지우지 않는다. file은 revision별 새 MP4 경로로 지정한다. 원본을 file로 지정하지 않는다. symlink 포함 resolved 경로가 root 밖이면 거부한다.

## 실행

위 예시는 핵심 대사가 불확실하여 보류된다. 실제 검증 후에만 uncertain을 비운다. 후보 전용은 mode를 review로 둔다. 자동 제작 또는 직접 지정한 신규 제작 요청에만 auto를 쓴다. quality_pass는 편집 전 재심사를 통과한 건에만 true다. 무대사 영상에는 확인 후 no_speech를 true로 둔다.

```text
python scripts/shorts_review.py previews job.json --root review
python scripts/shorts_review.py final-gate job.json --root review --auto
python scripts/render_shorts.py job.json --root review --auto
python scripts/shorts_review.py gallery job.json --root review
python scripts/shorts_review.py serve --root review --port 0
```

- 후보만 요청하면 previews, gallery, serve만 실행한다. 자동 제작에서는 READY만 렌더하며 HOLD만 있어도 검토 페이지를 만든다. 결과가 없으면 억지로 manifest를 만들지 않는다.
- parts는 재생 순서다. 시간 순서를 바꾸면 클립에 reordered를 true로 둔다. 겹치는 구간은 허용하지 않는다. 합성 좌표의 zooms 배열에 start, end를 지정하면 해당 시간에만 중앙을 10% 확대한다. captions 각 항목의 focus 문자열은 그 대사에서 색으로 강조한다. 강조 가능한 핵심 표현을 골라 기입한다.
- 렌더러는 원본 영상과 오디오 스트림, ffmpeg의 ass 필터와 맑은 고딕을 사용한다. 제목과 자막이 겹치거나 잘리면 문장·줄바꿈·배치를 교정한다. 별도 음향이나 고급 연출, 음량 보정이 필요하면 해당 작업 전용 렌더러에서 필터를 조정하고 같은 원본·미리보기 대조, 출력 검사와 완료 기록을 유지한다. 파일 생성만으로 품질 심사나 ZIP 제작이 끝나지 않는다.
- 미리보기는 작업·원본 경로/크기/수정시각·번호·개정·구간과 파일 SHA-256으로 검증한다. 구형 기록이나 불일치는 새 경로에서 미리보기를 다시 만들고 재확인한다. 원본이나 구버전은 삭제하지 않는다. 최종본은 review/final 아래에 저장하며 갤러리는 해당 편집 기록과 파일 해시가 맞는 완성본을 표시한다. 검증한 결과만 납품 위치로 복사하고 ZIP으로 묶는다.
- 검토 서버는 전용 폴더에서만 실행한다. 개인 원자료와 분석 입력은 밖에 둔다. 임의 포트가 바뀌면 브라우저 저장소도 달라지므로 기존 페이지에서 요청을 내보낸 뒤 전환한다.

## 요청 처리

페이지에서 내려받은 JSON은 선택 clips, 추가 추천 requests.more, 직접 지정 requests.parts, 명시적 선호 feedback을 나눠 읽는다. 선택하지 않은 카드의 일반 메모는 전달되지 않는다. 새 구간과 피드백만 있으면 선택 검사를 실행하지 않는다. 자료 복사·저장 자체로 제작이나 게시를 시작하지 않는다.

수동 선택 또는 핵심 대사 확인 시 위 두 명령의 --auto를 --selection selection.json으로 바꾼다. 사용자에게 직접 받은 번호·문구도 동일한 현재 컷에 대응시킨다. clips 항목에 id, revision, parts, preview_sha256, selected=true, confirmations를 포함한다. 불확실한 각 항목은 별도 자막 한 줄과 start/end/text를 일치시키고 확인에는 같은 id/start/end/text, confirmed=true, 비어 있지 않은 replacement를 쓴다. 명시적 [자막 생략]만 해당 줄을 지운다. 확인이 끝난 항목과 미결 항목은 분리해 실행한다. 수정 메모가 있으면 먼저 새 편집에 반영하고 변경된 발화의 이전 확인을 재사용하지 않는다.
