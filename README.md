# Waple 업무일지 MCP

Git 활동과 사용자가 제공한 작업 내용을 업무일지 초안으로 모으고, 사용자가 검토한 뒤 별도 도구로 제출하는 Python·FastMCP 커넥터입니다.

**2026년 6~7월 팀 프로젝트.** 저는 Git commit/status 수집, `chat_tasklog`의 입력 타입 방어와 토큰 집계, FastMCP 전환, stdio·Streamable HTTP 지원, HTTP 요청 헤더 인증과 키별 초안 캐시 범위, 관련 회귀 케이스에 기여했습니다. 원격 연동·브랜치 통합·배포는 팀 작업이었습니다. [개인 기여 상세](docs/personal-contributions.md)

**커넥터 기술 스택** · Python, FastMCP, requests, python-dotenv, Pydantic, pytest. 초기 팀 AI Report는 별도 FastAPI 파이프라인이었으며, 저는 Anthropic SDK 호출과 코멘트 생성을 보완했습니다. [AI Report 코멘트 사례](docs/cases/ai-report-comments.md)

## 시연

당시 시연의 전체 영상 두 편을 무음·가림 처리한 사본입니다. 아래 링크에서 **영상 파일을 열거나 다운로드**할 수 있습니다.

- [로컬 개발 시연 영상](assets/demo-local-sanitized.mp4) · 3분 50.600초. 도구 호출, 초안 표시, 사용자 검토 흐름
- [Waple 업무일지 시연 영상](assets/demo-waple-sanitized.mp4) · 1분 42.633초. 당시 업무일지 화면

![커넥터 연결 상태와 등록된 도구 네 개를 보여주는 당시 시연 화면](assets/demo-tools.png)

![사용자가 제출 전에 검토하는 업무일지 초안 화면](assets/demo-draft.png)

## 업무일지 작성 흐름

**인증 → 기록 수집 또는 입력 → 초안 표시 → 사용자 검토 → 별도 제출**

| 도구 | 역할 |
| --- | --- |
| `waple_login` | 로컬 키를 검증·설정하거나 HTTP 요청 헤더 키를 검증 |
| `tasklog` | 로컬 Git과 활동 기록에서 초안 생성 |
| `chat_tasklog` | 호출자가 제공한 활동·파일을 정리해 초안 표시 및 임시 보관 |
| `submit_worklog` | 쓰기 권한과 기존 일지 확인 흐름을 거쳐 초안 또는 메모 등록 시도 |

검토는 사용자 흐름입니다. 서버의 인증·쓰기 조건과 합성 시험에서 직접 메모 제출이 Mock POST에 도달한 기록은 [구조와 인증 경계](docs/architecture.md)에 있습니다.

## 핵심 기술 사례

### 날짜별 기록 수집과 전송 방식별 인증

흩어진 작성 재료를 모으기 위해 Git commit/status를 날짜별 저장소 활동으로 수집하고 호출자가 제공한 작업 내용과 출처를 구분했습니다. Git 자료는 개인 author별 집계를 전제로 하지 않습니다. 로컬 stdio는 로컬 키 설정을 쓰고, Streamable HTTP는 요청 헤더 키를 사용해 초안 캐시 범위를 나눕니다. 공개 소스상 HTTP 인증은 로컬 환경 키를 대체 값으로 쓰지 않습니다. 이전 합성 시험에서 확인한 로컬 수집 전 조기 반환 범위는 HTTP `tasklog` 경로입니다. [수집·전송·인증 사례](docs/cases/mcp-collection-transport-auth.md)

### 12월 합성 응답 계약 개선

등록 응답을 넓게 해석하면 실패를 성공으로 처리할 수 있습니다. 사용자 승인과 Codex 지원으로 별도 격리 후보에서 **HTTP 2xx, JSON 객체, `status`가 boolean `true`**를 모두 충족할 때만 합성 성공으로 판정했습니다. 인증 또는 조회 실패 뒤의 쓰기를 차단했고, 합성 조회 실패 시 Mock POST는 0회였습니다. 당시 동일 Mock 55개가 10 PASS / 45 FAIL에서 55 PASS / 0 FAIL로 바뀌었습니다. 공개판에는 `bool(status)` 판정이 남아 있습니다. [합성 응답 계약 사례](docs/cases/mock-contract-hardening.md)

## 검증 범위와 소스

- **선택 공개판** · 기존 최종 격리 실행에서 초안 정리와 줄별 입력 pytest 20/20.
- **12월 별도 후보** · 기존 최종 격리 실행에서 합성 API Mock pytest 55/55, guideline 직접 확인 3/3. [별도 후보 구성](validation_candidate/README.md)

기존 검증 환경은 Python 3.11과 MCP 1.26.0입니다. 전체 132개 기록, 최초 실패와 최종 실행 조건은 [검증 기록](docs/validation.md)에 있습니다. 실제 API 저장, MCP SDK 사용자 격리, 현재 운영, 신규 설치, 배포 및 CI는 미검증입니다. 시연은 당시 화면과 흐름을 보여줍니다. [한계와 확인 범위](docs/limitations.md)

[커넥터 소스](server.py) · [의존성 목록](requirements.txt)
