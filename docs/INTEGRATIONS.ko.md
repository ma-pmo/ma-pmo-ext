# 연동(Integrations)

**[English](INTEGRATIONS.md) | 한국어**

> 영문 문서가 기준이며, 이 문서는 한국어 번역본입니다.

MA-PMO는 팀이 이미 쓰는 도구와 작은 플러그인 형태로 연결됩니다.
코드 수정 없이 **환경 변수만으로** 켜고 끌 수 있습니다.

| 이름 | 종류 | 하는 일 |
|---|---|---|
| `slack` | 알림(notifier) | 승인 요청, 고위험 리스크, 게이트 미통과, 보고서 생성을 Slack 채널로 보냄 |
| `webhook` | 알림(notifier) | 모든 이벤트를 JSON으로 원하는 URL에 POST (n8n, Zapier, Make, 자체 서비스) |
| `jira` | 데이터(tracker) | 데모 데이터 대신 Jira Cloud의 실제 프로젝트·이슈를 에이전트가 읽음 |

- **알림(notifier)**: 이벤트를 받아 바깥으로 보냅니다. 여러 개를 동시에 켤 수 있습니다.
- **데이터(tracker)**: 에이전트가 포트폴리오 정보를 읽어오는 곳입니다. 한 번에 하나만 쓰며, 없으면 기본 데모 포트폴리오를 씁니다.
- 연동은 **실패해도 멈추지 않습니다**: Slack이 장애이거나 URL이 틀려도 오류만 기록하고 에이전트는 계속 동작합니다.
- 알림은 **백그라운드에서** 보내므로 느리거나 응답 없는 웹훅이 에이전트 실행을 붙잡지 않습니다(시도마다 최대 `MA_PMO_INTEGRATION_TIMEOUT`, 기본 5초는 기다림). 연속 3번 실패한 알림은 60초 동안 건너뜁니다(로그의 `integration_paused`). 죽은 엔드포인트를 이벤트마다 기다리지 않기 위해서입니다.

## 빠른 시작

```bash
# .env
MA_PMO_INTEGRATIONS=slack,jira
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/T000/B000/XXXX
JIRA_BASE_URL=https://your-team.atlassian.net
JIRA_EMAIL=you@company.com
JIRA_API_TOKEN=...
JIRA_PROJECT_KEYS=PAY,DATA
```

API를 다시 시작한 뒤 확인·테스트합니다.

```bash
curl localhost:8000/integrations              # 켜짐/설정 완료 여부 (비밀값은 표시 안 함)
curl -X POST localhost:8000/integrations/slack/test   # 테스트 메시지 전송
```

## 이벤트 종류

| 이벤트 | 발생 시점 |
|---|---|
| `approval.requested` | 메시지가 사람 승인 큐로 들어갈 때 |
| `approval.resolved` | 누군가 승인 또는 반려했을 때 |
| `risk.detected` | A4가 리스크를 `high`/`critical`로 판정했을 때 |
| `gate.failed` | A6 스테이지 게이트 심사가 fail일 때 |
| `report.generated` | A5가 경영 보고서를 만들었을 때 |
| `commitment.violated` | 약속의 기한이 지남: 채무자에게 알림([REVIEW.ko.md](REVIEW.ko.md#약속commitment)) |
| `commitment.escalated` | 계속 미이행: 책임자에게 알림 |
| `commitment.reminder` | 누군가 **재촉**을 누름(`POST /commitments/{id}/remind`): 채무자에게 알림 |
| `decision.reopened` | 계속 미이행: 결정이 승인 큐로 돌아감 |
| `budget.warning` | LLM 비용이 예산의 경고 금액을 넘었을 때([docs/COSTS.ko.md](COSTS.ko.md#예산)) |
| `integration.test` | `POST /integrations/{name}/test` 호출 시 |

보낼 이벤트를 줄이려면 `MA_PMO_NOTIFY_EVENTS=approval.requested,risk.detected`처럼 설정합니다(비우면 전부).
알림 제목은 요청 언어(`?lang=ko`) 또는 `MA_PMO_LANG`을 따르고, 메시지 속 대시보드 링크는 `MA_PMO_PUBLIC_URL`로 정합니다.

## 소통 기록

알림을 보내려 한 모든 시도가 기록되므로, 어떤 결정을 누구에게 알렸는지 나중에 보여줄 수 있습니다
(`GET /communications`, `event`·`status`·`run`·`message`로 거르기).

| 상태 | 언제 |
|---|---|
| `sent` | 알림 채널이 받았을 때 |
| `failed` | 오류가 났을 때. `error`에 이유(예: 연결 거부)가 남습니다 |
| `skipped` | 일부러 보내지 않았을 때. `error`에 이유가 남습니다: `dry run`, `no notifier configured`, `not subscribed (MA_PMO_NOTIFY_EVENTS)`, `paused: failing repeatedly` |

각 행에는 이벤트, 채널(알림 채널 이름, 시도한 채널이 없으면 `-`), 관련 작업, 그리고 메시지·결정 기록·승인·실행과의
연결이 남습니다. 웹훅 URL과 토큰은 저장하지 않습니다. 결정 기록을 id로 조회하면 이 행들이 `informed`에 나옵니다.

## Slack

1. Slack에서 **앱 → Incoming Webhooks → Slack에 추가** → 채널 선택 → URL 복사
   ([공식 안내](https://api.slack.com/messaging/webhooks))
2. `SLACK_WEBHOOK_URL`에 붙여넣고 `MA_PMO_INTEGRATIONS`에 `slack` 추가

메시지는 제목, 상세 내용, 이벤트 종류·프로젝트, "Open MA-PMO" 버튼으로 구성됩니다.

## 범용 웹훅

`MA_PMO_WEBHOOK_URL`을 설정하고 `webhook`을 추가합니다. 형식은 [영문 문서](INTEGRATIONS.md#generic-webhook)의 JSON 예시와 같습니다.

## Jira Cloud

1. <https://id.atlassian.com/manage-profile/security/api-tokens> 에서 API 토큰을 만듭니다.
2. `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEYS`를 설정하고
   `MA_PMO_INTEGRATIONS`에 `jira`를 추가합니다. 프로젝트 키 하나가 MA-PMO 프로젝트 하나가 됩니다.
3. 선택: 스토리 포인트를 공수로 쓰려면 `JIRA_STORY_POINTS_FIELD=customfield_10016`

Jira 데이터 변환 규칙:

| MA-PMO | Jira |
|---|---|
| 태스크 공수(시간) | 최초 예상 시간 → 없으면 스토리 포인트 × 8 → 없으면 8 |
| 태스크 진척률 | 상태 분류: 완료 100%, 진행 중 = 시간 추적 %(없으면 50%), 할 일 0% |
| 선후행 관계 | "is blocked by" 링크 |
| 계획 시작일 | 가장 이른 이슈 생성일 |
| 계획 완료일 / 마감일 | 미완료 이슈의 가장 늦은 기한 / 전체 이슈의 가장 늦은 기한 |
| 상태색 | red: 기한이 지난 미완료 이슈 · amber: 막힌 이슈 · 그 외 green |
| A4 학습 점수기용 태스크 필드 | 상태, 이슈 유형, 우선순위, 담당자, 생성일, 상태 범주가 마지막으로 바뀐 날, 원래 견적 유무 |
| 태스크 실적 시간(비용) | 소요 시간([OVERVIEW.ko.md](OVERVIEW.ko.md#비용)) |

마지막 행은 같은 요청에서 읽고(추가 호출 없음), `MA_PMO_A4_MODEL`을 설정했을 때만 씁니다
([PREDICT-EVAL.ko.md](PREDICT-EVAL.ko.md#모델-쓰기)).

`MA_PMO_SPRINT_MODEL`을 설정하면 프로젝트 화면이 Jira Software Agile API로 프로젝트의 스크럼 보드도
읽습니다. 진행 중인 스프린트의 이슈(`JIRA_STORY_POINTS_FIELD`의 스토리 포인트와, 전에 있었던 스프린트
포함)와, 보드의 최근 닫힌 스프린트 10개에서 스프린트 완료 때까지 해결된 이슈 수입니다. 요청은 3~13번이며
5분 동안 보관합니다([SPRINT-EVAL.ko.md](SPRINT-EVAL.ko.md#모델-쓰기)).

자원 마스터(사람·스킬·가용 시간)는 계속 MA-PMO 데이터베이스를 씁니다.

## GitHub

```bash
MA_PMO_INTEGRATIONS=github
GITHUB_REPOS=acme/api,acme/web     # 저장소 하나가 MA-PMO 프로젝트 하나
GITHUB_TOKEN=github_pat_...        # 공개 저장소는 선택, 읽기 권한이면 충분
```

| MA-PMO | GitHub |
|---|---|
| 태스크 | 이슈(`owner/repo#123`). PR과 "계획 없음"으로 닫힌 이슈는 제외 |
| 공수(시간) | 라벨 `hours:N`, 또는 `points:N` / `sp:N` / `estimate:N` × 8, 없으면 8 |
| 진척률 | 닫힘 100% · 열림 + `in progress`/`doing`/`wip` 라벨 50% · 열림 0% |
| 선후행 관계 | 이슈 본문의 "blocked by #12" 또는 "depends on owner/repo#12" |
| 기한 | 이슈 마일스톤의 기한 |
| 스킬 | 라벨 `skill:<이름>` |

## Linear

```bash
MA_PMO_INTEGRATIONS=linear
LINEAR_API_KEY=lin_api_...         # Settings → Security & access → Personal API keys
LINEAR_TEAM_KEYS=ENG,DATA          # 팀 하나가 MA-PMO 프로젝트 하나
```

| MA-PMO | Linear |
|---|---|
| 태스크 | 이슈(`ENG-42`). 취소된 이슈는 제외 |
| 공수(시간) | 견적(포인트) × 8. 라벨 `hours:N`이 있으면 우선, 없으면 8 |
| 진척률 | 완료 100% · 진행 중 50% · 그 외 0% |
| 선후행 관계 | 해당 이슈를 가리키는 "blocks" 관계 |
| 기한 | 이슈 기한 |
| 스킬 | 라벨 `skill:<이름>` |

Jira·GitHub·Linear는 프로젝트 규칙(시작일, 완료일, 마감일, 상태색, 공수 가중 진척률)을
`ma_pmo/integrations/mapping.py`에서 함께 씁니다. 트래커는 한 번에 하나만 켜세요. 여러 개를 켜면
첫 번째를 쓰고 경고를 남깁니다.

## 자원 캘린더 (.ics)

A3는 회의·휴가·공휴일을 모르면 모든 사람이 매주 비어 있다고 보고 일을 배정합니다. 사람마다 자원 id를
파일 이름으로 한 iCalendar 파일을 폴더에 두고 지정하세요.

```bash
MA_PMO_CALENDAR_DIR=./calendars      # ./calendars/R-01.ics, ./calendars/R-02.ics, ...
```

파일은 어떤 캘린더 앱에서든 내보낼 수 있습니다(Google 캘린더: 설정 → 가져오기 및 내보내기, Outlook:
일정 저장, Apple 캘린더: 파일 → 내보내기). 그러면 A3가 사람별 바쁜 시간을 주간 가용 시간에서 빼고
배정하므로, 과부하가 캘린더에 맞게 드러납니다.

계산 규칙: 월~금만, 하루 최대 8시간까지 계산합니다. 종일 일정은 그날 전체를 막고, "한가함"으로 표시된
일정과 취소된 일정은 무시합니다. 시간은 파일에 적힌 그대로 계산하고(시간대 변환 없음), 반복 일정은 첫
회차만 계산하므로 반복을 펼친 상태로 내보내세요. 파일이 없는 사람은 완전히 비어 있다고 봅니다. 코드:
`ma_pmo/connectors/calendar.py` — 다른 출처를 쓰려면 `busy_hours(resource_id, week)`를 구현하세요.

## 과거 교훈 벡터 검색 (A7)

A7은 기본적으로 단어가 그대로 겹치는 교훈을 찾습니다. 벡터 검색으로 바꾸면 어형 변화와 조사가 붙은
한국어 단어도 찾고, 임베딩 모델을 연결하면 동의어까지 찾습니다.

```bash
MA_PMO_RETRIEVER=vector                          # 오프라인 문자 n-gram 벡터
MA_PMO_EMBEDDING_MODEL=ollama/nomic-embed-text   # 선택: LiteLLM이 지원하는 임베딩 모델
MA_PMO_EMBEDDING_API_BASE=http://localhost:11434 # 선택: 로컬·사내 엔드포인트
ma-pmo eval --retrieval                          # 라벨링된 질의로 recall@1, recall@3, MRR
```

기본 제공 질의 세트(`ma_pmo/fixtures/retrieval_eval.json`, 영어·한국어 14개)에서 오프라인 벡터는
recall@3을 0.857 → 1.0, MRR을 0.774 → 0.964로 올렸고, 향상분은 모두 조사가 붙은 한국어 질의입니다.
임베딩 모델에 연결할 수 없으면 A7은 어휘 검색으로 대체합니다(로그·추적·`--retrieval` 결과에 표시).
출처 인용은 항상 함께 나옵니다. 코드: `ma_pmo/connectors/vectordb.py`.

## 직접 연동 만들기

연동 하나는 `IntegrationSpec` 하나입니다. 어떤 Python 패키지든 `ma_pmo.integrations` entry point로
등록하면 이름으로 켤 수 있습니다. 예시 코드(Microsoft Teams 알림)는
[영문 문서](INTEGRATIONS.md#writing-your-own-integration)를 참고하세요.

- **알림**: `name`과 `send(event)`가 필요합니다. 실패하면 예외를 던지면 됩니다.
- **데이터**: `ma_pmo/connectors/jira_mock.py`와 같은 형태의 `get_portfolio_status(portfolio_id) -> dict`가 필요합니다.
- 기본 연동 코드는 `ma_pmo/integrations/`, 테스트 작성법은 `tests/test_integrations.py`에 있습니다.
