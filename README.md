# Waple 업무일지 MCP

개발 중 흩어지는 Git 활동과 사용자가 알려 준 작업 내용을 업무일지 초안으로 정리하고, 검토한 뒤 별도 도구로 제출하는 Python 커넥터입니다.

## 커넥터와 업무일지 초안 시연

![MCP 커넥터의 연결 상태와 도구 4개가 표시된 기존 시연 화면](assets/demo-tools.png)

기존 시연에서 연결 상태와 도구 4개 표시를 보여주는 화면입니다. 로컬 경로는 가렸습니다.

![MCP 커넥터가 검토용 업무일지 초안을 보여주는 기존 시연 화면](assets/demo-draft.png)

기존 시연의 초안 화면입니다. 사용자가 제출 전에 확인하는 흐름을 보여줍니다.

2026년 6~7월 팀 프로젝트에서 Git commit/status 수집, `chat_tasklog`의 입력 타입 방어와 토큰 집계, FastMCP 전환, stdio·Streamable HTTP 인증 경계 및 관련 회귀 케이스를 구현했습니다. 초기 AI Report에서는 팀의 FastAPI 파이프라인에서 Anthropic SDK 호출과 코멘트 생성을 보완했습니다. 원격 연동과 브랜치 통합은 팀 작업이었습니다.

```text
로컬 stdio ── 로컬 인증 설정 ──┐
                               ├─ FastMCP ── 기록 수집·초안 ── 사용자 검토 ── 별도 제출
Streamable HTTP ── 요청 헤더 ──┘
```

| 도구 | 역할 |
|---|---|
| `waple_login` | 로컬 키 검증·설정 또는 HTTP 요청 헤더 키 검증 |
| `tasklog` | 로컬 Git과 활동 기록에서 초안 생성. W1 합성 검증에서 HTTP `tasklog` 경로는 호스트 로컬 수집 전에 반환 |
| `chat_tasklog` | 호출자가 넘긴 활동·파일 등을 정리해 초안을 표시하고 임시 보관 |
| `submit_worklog` | 쓰기 권한과 기존 일지 확인 흐름을 거쳐 초안 또는 메모 등록 시도 |

검토는 사용자 흐름입니다. [구조와 인증 경계](docs/architecture.md)에 서버가 검사하는 조건과 W1의 직접 메모 관찰을 정리했습니다.

### 전체 시연 영상

- [로컬 개발 시연 영상](assets/demo-local-sanitized.mp4) · 3분 50.600초 전체, 무음·가림 사본. 팀 프로젝트 당시 업무일지 요청, 도구 호출, 초안과 사용자 검토 흐름을 보여줍니다.
- [Waple 업무일지 시연 영상](assets/demo-waple-sanitized.mp4) · 1분 42.633초 전체, 무음·가림 사본. 프로젝트 당시 업무일지 화면을 보여줍니다. 현재 운영 상태와 서버 저장 여부는 별도 확인이 필요합니다.

## 기술 사례

- [초기 AI Report 코멘트](docs/cases/ai-report-comments.md) · SDK 연동, 형식·비교 기준, 미집계 및 fallback.
- [업무일지 수집과 전송 방식](docs/cases/mcp-collection-transport-auth.md) · Git 기록, 입력 타입, 토큰 집계, 사용자별 초안 스코프.
- [12월 격리 합성 계약](docs/cases/mock-contract-hardening.md) · 사용자 승인과 Codex 지원 아래 등록 응답 판정과 후속 쓰기 경계를 검증한 별도 보강.

## W8-B 선택 격리 검증

| 대상 | 최종 기록 |
|---|---|
| 공개 기준 선택 pytest | 20/20 · 종료 코드 0 |
| 12월 별도 W4 합성 Mock | 55/55 · 종료 코드 0 |
| W4 guideline 직접 실행 | 3/3 · 종료 코드 0 |

세 최종 실행에서 기록된 가드 차단 이벤트는 0건입니다. 최초 공개 실행의 종료 코드 91과 별도 W4 첫 시도의 1 PASS / 54 FAIL은 [검증 범위](docs/validation.md)에 남겼습니다. 전체 132개 재실행, 실제 API 저장·SDK 사용자 격리·운영·신규 설치·CI는 이번 선택 시험 범위 밖입니다.

## 검증과 로컬 확인

역사 기록은 70 passed / 1 skipped입니다. W1 기준 사본의 고유 pytest 77개는 정순·역순 각각 통과했습니다. 12월 W2 별도 격리 후보에서는 동일 Mock 55개를 10 PASS / 45 FAIL에서 55 PASS / 0 FAIL로 확인했고, 기존 77개와 합친 고유 통합은 132개였습니다. W4는 기존 fixture 한 파일을 보완했습니다. 직접 실행과 어댑터 결과는 [검증 범위](docs/validation.md)에 구분했습니다.

로컬에서는 README의 상대 링크와 소스의 도구 정의, `.env.example`의 변수 이름부터 읽을 수 있습니다. Python 3.11 기준으로 실행 없이 문법만 확인하려면 후보 폴더에서 다음을 실행합니다.

```powershell
python -I -S -B -c "import ast,pathlib; ast.parse(pathlib.Path('server.py').read_text(encoding='utf-8-sig'))"
```

이 명령은 소스를 import하거나 서버·API를 호출하지 않습니다. 선택 소스는 [검증 범위](docs/validation.md)와 함께 읽어 주세요. [한계](docs/limitations.md) · [개인 기여 상세](docs/personal-contributions.md)
