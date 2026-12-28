# 구조와 인증 경계

업무일지 커넥터의 주요 구성은 Python, FastMCP, requests, python-dotenv, Pydantic이며 시험 기록은 pytest를 사용합니다. 초기 AI Report의 FastAPI·Anthropic SDK는 별도 팀 파이프라인입니다.

| 경계 | 선택 공개 소스에서 확인한 흐름 |
|---|---|
| 로컬 stdio | `waple_login`으로 로컬 키를 검증·설정하고 `tasklog`에서 로컬 기록을 수집합니다. |
| Streamable HTTP | 요청 헤더에서 키를 추출합니다. HTTP 인증에서 로컬 환경 키 폴백을 사용하지 않습니다. W1 합성 검증에서 HTTP `tasklog`만 호스트 로컬 수집 전에 반환했습니다. |
| 초안 | `chat_tasklog`는 호출자가 제공한 활동·파일 등을 정리하며 키 기반 HTTP 캐시 스코프를 사용합니다. 캐시에서 초안은 성공 분기에서 소비됩니다. |
| 검토 | 화면에 초안을 표시하고 검토를 안내합니다. W1 합성 확인에서는 직접 메모로 `submit_worklog`를 호출했을 때 Mock POST에 도달했습니다. |
| 제출 | 쓰기 권한과 기존 일지 확인 흐름을 거칩니다. 선택 공개 소스에는 제출 응답의 `bool(status)` 판정이 남아 있습니다. |

Git 자료는 날짜별 저장소 활동이며 개인 author 필터를 전제로 하지 않습니다. 호출자 자기보고와 Git 기록은 출처가 다릅니다. 공개판의 줄별 정리, TTL 정리, HTTP `tasklog` 조기 반환은 소스에서 관찰한 기능입니다. 이들의 개인 귀속과 실제 SDK 요청 격리는 확인 범위에 포함되지 않습니다.

[소스](../server.py) · [검증 범위](validation.md)
