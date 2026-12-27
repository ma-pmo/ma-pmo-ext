<p align="center">
  <img src="docs/assets/logo.png" alt="MA-PMO 로고: 체크 표시를 둘러싸고 손을 잡은 7명의 웃는 에이전트" width="160">
</p>

<h1 align="center">MA-PMO — Multi-Agent Project Management Office</h1>

<p align="center"><i>PMO를 대신 굴려주는 7명의 작은 AI 에이전트 — 중요한 결정은 꼭 사람에게 물어봐요.</i></p>

<p align="center"><a href="https://huggingface.co/spaces/ma-pmo/demo"><b>▶ 라이브 데모 보기</b></a> · 읽기 전용, 설치 없이</p>

<p align="center"><a href="README.md">English</a> | <b>한국어</b> | <a href="README.zh.md">简体中文</a> | <a href="README.ja.md">日本語</a></p>

[![CI](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml/badge.svg)](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ma-pmo.svg)](https://pypi.org/project/ma-pmo/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25689774.svg)](https://doi.org/10.5281/zenodo.25689774)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Commercial license available](https://img.shields.io/badge/Commercial_license-available-green.svg)](COMMERCIAL_LICENSE.md)

> 영문 [README.md](README.md)가 기준(main) 문서이며, 이 문서는 한국어 번역·보충 설명입니다. 내용이 다를 경우 영문 문서가 우선합니다.

포트폴리오·프로젝트 관리를 위한 **LLM 기반 감독자–작업자 멀티 에이전트 시스템**입니다. 7개 에이전트(A1~A7)가 일정 수립, 자원 배분, 리스크 조기탐지, 스테이지 게이트 심사, 교훈 검색, 경영 보고를 수행합니다. 에이전트 간 통신은 버전이 붙은 스키마 검증 메시지로 이뤄지고, 고위험 결정은 반드시 사람이 승인합니다.

논문 *MA-PMO* 의 개념증명 시뮬레이션을 실제로 측정 가능한 시스템으로 구현했습니다. 모든 행위를 5축 효율성 지표로 계측해 가설 **H1~H5**를 실측 텔레메트리로 검증할 수 있습니다.

![MA-PMO 데모 — 오늘 결정할 일, 4단계 에이전트 시나리오, 워크플로 그래프 위의 실행, 보고서, 비용, 언어 전환](docs/assets/demo.gif)

## 주요 특징

- **7개 협업 에이전트** — A1 오케스트레이터가 목표를 A2 계획(CPM), A3 자원, A4 리스크, A5 보고, A6 거버넌스, A7 지식(출처 인용을 강제하는 RAG)에 위임합니다. 그다음 A8 감사가 이들의 결정을 서로 대조합니다([docs/REVIEW.ko.md](docs/REVIEW.ko.md)).
- **오프라인 동작** — API 키가 없어도 모든 에이전트가 결정론적 로직으로 폴백해 전체 파이프라인이 end-to-end로 동작합니다. Anthropic 키나 로컬 **Ollama** 모델을 연결하면 LLM 경로로 자동 승급합니다.
- **구조화·감사 가능한 통신** — 자유형 대화 대신 Pydantic `.v1` 메시지 스키마를 쓰고, append-only 로그로 저장합니다.
- **Human-in-the-loop** — 고심각도 리스크, 게이트 실패, 저신뢰 메시지는 승인 큐에서 대기합니다. A4 확신도는 실제 릴리스 이력으로 보정되고, `HITL_RISK_ALPHA`로 사람 없이 확정되는 틀린 경보의 비율을 정한 값 아래로 묶는 검토 기준을 둘 수 있습니다.
- **결정끼리 서로 대조** — 리스크 에이전트와 어긋나는 게이트 통과나 리스크를 빠뜨린 보고서가 조용히 넘어가지 않습니다. builder·전담 검토가 근거와 함께 제약별 판정을 남기고, 확정 게이트가 이의가 있는 결정을 양쪽 근거와 함께 사람에게 보냅니다([평가](docs/REVIEW-EVAL.ko.md)).
- **모든 결정의 기록** — 게이트와 확정 게이트의 결정, 승인, 워크플로 게시, 예산, 정책 변경이 각각 MADR 형식의 기록을 남깁니다. 근거, 선택지, 결과, 결정한 사람과 자문한 사람, 그리고 누구에게 알렸는지 보여 주는 모든 알림 시도가 담깁니다. W3C PROV-JSON으로 내보내거나 결정 기록 화면에서 볼 수 있습니다([docs/REVIEW.ko.md](docs/REVIEW.ko.md#결정-기록), [평가](docs/RECORDS-EVAL.ko.md)).
- **끝까지 챙기는 의무** — 게이트나 승인에 붙은 조건은 채무자와 기한이 있는 약속이 됩니다. 놓치면 채무자, 책임자(A) 순으로 알리고 승인 큐로 되돌립니다. 사실이 빠진 에이전트는 추측하지 않고 사람에게 묻습니다. RACI 역할이 누가 무엇을 결정하는지 정하고, 받은편지함에 각자의 질문과 약속이 모입니다([docs/REVIEW.ko.md](docs/REVIEW.ko.md#약속commitment), [평가](docs/COMMITMENTS-EVAL.ko.md)).
- **거버넌스 가드레일** — 버전이 붙는 정책(off, observe, enforce) 아래 통제 지점마다 점검합니다. 넘기 전에 예외를 띄우는 허용 범위(PRINCE2 예외 관리), 기준 이상은 두 사람이 승인하는 직무 분리, 나가는 것을 제한하는 허용 목록, 입력 점검, 정지 스위치, NIST AI RMF·ISO/IEC 42001·EU AI Act와 연결한 증거 묶음이 있습니다. 평가 전에 정한 기준을 충족한 가드레일만 기본으로 적용합니다([docs/GUARDRAILS.ko.md](docs/GUARDRAILS.ko.md), [평가](docs/GUARDRAILS-EVAL.ko.md)).
- **PMO가 보낼 수 있는 보고서** — 상태·경영진·예외·게이트·종료 보고서. 수치는 계획에서 계산하고(시간 기준 SPI, 예상 완료일, 허용 범위), 직전 보고 이후 변화를 짚으며, LLM 서술은 수치와 대조해 검사합니다. 보고서 화면, API, `ma-pmo report`로 보고 내려받습니다(HTML·Markdown·CSV·JSON, 인쇄로 PDF)([docs/REPORTS.ko.md](docs/REPORTS.ko.md)).
- **측정 가능** — 5축 KPI(시간·자원·전달·리스크·비용), 20개 생애주기 시나리오, 논문용 Markdown을 내보내는 실험 하네스, 공개 Jira 릴리스 2,367개를 출시 2주 전 모습 그대로 재생해 기준선·누수 검사가 된 특징과 함께 재는 벤치마크([docs/BENCHMARK.ko.md](docs/BENCHMARK.ko.md))를 제공합니다.
- **네 언어 지원** — 대시보드, API 응답, 보고서, LLM 출력을 영어, 한국어, 중국어(간체), 일본어로 제공합니다(`?lang=ko`, `Accept-Language`, `MA_PMO_LANG`). 중국어와 일본어 문구는 아직 원어민 검토를 받지 않았습니다. 고칠 곳을 알려 주시면 반영합니다.
- **플러그인 연동** — Slack·웹훅 알림, Jira Cloud·GitHub·Linear 데이터 연결, .ics 자원 캘린더, 직접 만든 연동을 꽂는 플러그인 구조를 지원합니다.
- **우리 조직 데이터로 평가** — 데이터 입력 양식과 줄 단위 검사, 판정이 담긴 H1~H5 보고서(Markdown/HTML), 실험 뼈대 생성(`ma-pmo harness new`)을 제공합니다.
- **MCP 서버** — `ma-pmo mcp`로 AI 어시스턴트에 도구 9개를 제공합니다. 승인은 사람만 합니다.
- **하네스 엔지니어링 교육 과정** — 강의 8개와 자동 채점 실습 6개로 된 [실습 과정](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/learn/README.ko.md)(`ma-pmo learn`).
- **워크스페이스** — 팀이나 고객사를 데이터베이스 수준까지 분리하고(Postgres 행 수준 보안), 워크스페이스마다 역할을 주며, 대시보드에서 워크스페이스와 포트폴리오를 고릅니다. 조직의 ID 공급자로 로그인하고(OIDC) 그룹을 역할에 연결하며, 조직 관리 화면에서 여러 워크스페이스의 멤버, 예산, 정책, 월별 사용량, 감사 기록 보관 기간을 다룹니다([docs/AUTH.ko.md](docs/AUTH.ko.md#oidc-로그인)).
- **보고 고칠 수 있는 워크플로** — 각 워크플로를 병렬 단계 그래프로 그리고 실행 상태를 실시간으로 겹쳐 보여 줍니다. 입력하는 동안 검사하는 편집기, 데모 데이터로 시험 실행, 버전 관리를 지원하며, 초안은 approver가 게시해야 실행됩니다.
- **LLM 비용 관리** — 버전이 있는 가격표로 매긴 모든 호출의 원장, 넘으면 실패 대신 결정론적 방식으로 넘어가는 월·실행 예산, 단계별 빠른 모델, 재생 결과(95% 구간)에 근거해 사람이 승인하는 모델 추천.
- **PMO 업무를 위한 대시보드** — 화면은 오늘, 프로젝트, 에이전트, 기록, 설정 다섯 개입니다. 오늘 화면은 같은 문제에 대한 승인 요청을 묶어서, 데모의 요청 113건이 결정 2건이 됩니다. 결정마다 에이전트가 확인한 것, 의견이 갈린 곳, 답하는 곳이 한 화면에 있습니다([docs/OVERVIEW.ko.md](docs/OVERVIEW.ko.md)). 프로젝트 화면은 일정, 위험, 인력을 보여 주고 태스크가 늦어지면 완료일이 어떻게 되는지 계산합니다. 그 안에 RAID 로그, 인력 부하 히트맵, 정해진 규칙으로 매기고 항목을 모두 보여 주는 건전성 점수, 역할별 화면이 있습니다. 라이트/다크 테마와 모바일 화면을 지원합니다.

## 스크린샷 (한국어 UI)

| 오늘: 요청을 결정으로 묶음 | 결정 하나: 확인한 것, 갈린 의견, 답 |
|---|---|
| ![오늘: 기다리는 결정 두 건. 프로젝트마다 쉬운 말로 쓴 질문과 찬성·반대 에이전트, 다른 사람이 지켜야 할 약속과 재촉 버튼](docs/assets/today-ko.png) | ![문제 화면: 일정·인력·위험 에이전트가 확인한 것, 게이트에 찬성·반대하는 에이전트, 결정하는 상자](docs/assets/case-ko.png) |
| **에이전트: 누가 마지막에 무엇을 말했나, 일 맡기기** | **프로젝트: 일정, 위험, 인력** |
| ![에이전트: 여덟 에이전트의 역할과 최근 결과, 맡길 일과 그 일을 하는 에이전트, 정지 스위치](docs/assets/agents-ko.png) | ![프로젝트: 건전성이 있는 목록과 PROJ-31의 일정, 마일스톤, 태스크, 늦어질 때의 계산](docs/assets/project-ko.png) |
| **건전성 점수: 손이 필요한 것과 그 이유** | **KPI·에이전트** |
| ![개요: 건전성별 프로젝트 수, PMO 개입 필요(지연 프로젝트, 높은 위험, 승인 대기, 놓친 약속), 프로젝트별 건전성 점수와 그 항목](docs/assets/overview-ko.png) | ![5축 KPI·인사이트·차트가 있는 KPI·에이전트 화면](docs/assets/dashboard-ko.png) |
| **RAID 로그: 찾은 항목과 쓴 항목, 그리고 조치** | **인력 부하: 사람마다 주별 부하와 가용 시간** |
| ![RAID 로그: 위험·가정·이슈·의존성. 에이전트가 찾은 항목과 사람이 쓴 항목, 막힌 태스크에 지정한 조치](docs/assets/raid-ko.png) | ![인력 부하 히트맵: 세 사람의 12주. A3가 계획한 뒤 다른 포트폴리오가 시간을 잡아 R-03이 3주 동안 138%](docs/assets/resources-ko.png) |
| **경영진의 첫 화면** | **PM의 첫 화면** |
| ![경영진 화면: 결정을 기다리는 일, 마감을 넘길 프로젝트, 월 예산 대비 AI 비용](docs/assets/overview-executive-ko.png) | ![PM 화면: PROJ-31의 건전성, 예상 완료일이 마감을 넘은 마일스톤, 열린 RAID 항목과 조치](docs/assets/overview-pm-ko.png) |
| **에이전트 협업 트레이스** | |
| ![4단계 시나리오 트레이스](docs/assets/scenario-trace-ko.png) | |
| **평가 (판정·확신도 보정·검색 품질)** | **Human-in-the-loop 승인** |
| ![가설 판정·확신도 보정·A7 검색 품질이 있는 평가 화면](docs/assets/evaluation-ko.png) | ![고위험 결정 승인 큐](docs/assets/approvals-ko.png) |
| **20개 생애주기 시나리오** | **연동과 플랫폼 상태** |
| ![카테고리 탭이 있는 시나리오 목록](docs/assets/scenarios-ko.png) | ![연동과 플랫폼 기능(인증·추적·검색·캘린더·MCP) 상태 화면](docs/assets/integrations-ko.png) |
| **실행 상태를 겹친 워크플로와 버전** | **워크플로 편집기 (입력하며 검사)** |
| ![끝난 실행으로 색칠한 워크플로 그래프, 단계 표, 게시할 초안이 있는 버전 표](docs/assets/workflows-ko.png) | ![단계, 모델 등급, 잠긴 필수 단계, 바로 바뀌는 그래프가 있는 워크플로 편집기](docs/assets/workflow-editor-ko.png) |
| **비용과 예산** | **재생으로 만든 모델 추천** |
| ![비용, 호출 수, 토큰, 월·실행 예산이 있는 비용 화면](docs/assets/costs-ko.png) | ![표준 모델과 빠른 모델을 95% 구간으로 비교하고 승인·거절하는 재생 결과](docs/assets/recommendations-ko.png) |
| **사람을 기다리는 이의 제기된 결정** | **실행 게시판: 읽기 범위, 판정, 확정** |
| ![검토 대기로 보류된 게이트와 담당 에이전트·전담 검토자의 이의, A4 리스크 경보 인용](docs/assets/review-ko.png) | ![단계별 읽기 범위·게시물·판정과 확정·보류된 결정이 보이는 실행 게시판](docs/assets/run-board-ko.png) |
| **보고서: 직전 보고 이후 변화, 수치, 내려받기** | **결정 기록** |
| ![보고서 화면: 상태·경영진 보고서 목록, 직전 보고 이후 변화가 있는 주간 상태 보고서, 내려받기 버튼](docs/assets/reports-ko.png) | ![결정 기록: 종류·상태별 결정 목록과, 근거·선택지·자문한 사람·알림·PROV-JSON 내려받기가 있는 기록 하나](docs/assets/decisions-ko.png) |
| **받은편지함: 에이전트 질문과 약속** | **역할(RACI)** |
| ![날짜로 답할 에이전트 질문과, 기한이 지나 보고된 약속이 있는 받은편지함](docs/assets/inbox-ko.png) | ![결정 종류와 프로젝트별 실행·책임·자문·통보를 보여 주는 역할 지도](docs/assets/roles-ko.png) |
| **정책: 정지 스위치, 가드레일 모드, 허용 범위** | **가드레일 기록: 가드레일이 찾은 것** |
| ![정지 스위치, 가드레일별 모드, 워크스페이스 허용 범위가 있는 정책 화면](docs/assets/policy-ko.png) | ![찾은 것만 거른 가드레일 기록: 허용 범위 예외, 관찰 모드에서 본 숨은 지시문과 가린 개인정보](docs/assets/guardrails-ko.png) |
| **조직 관리: 모든 워크스페이스, 멤버, 역할이 오는 곳** | |
| ![조직 관리 화면: 워크스페이스마다 멤버, 관리자, 이번 달 지출과 한도, 정책 버전, 상태, 한 워크스페이스의 멤버, 역할이 오는 곳](docs/assets/org-ko.png) | |

비용 화면 스크린샷의 금액, 보고서 이력, 역할, 약속, 가드레일 결과는 [docs/capture_seed.py](docs/capture_seed.py)로 만든 예시 데이터입니다. 라이트·다크 테마는 OS 설정을 따릅니다.

## 빠른 시작

### PyPI 설치 (API + 에이전트 + CLI)

```bash
pip install ma-pmo
ma-pmo init-db                 # SQLite 스키마 생성 + 데모 포트폴리오 로드
ma-pmo serve                   # API http://127.0.0.1:8000 (Swagger UI: /docs)
ma-pmo eval                    # H1~H5 검증 요약 (API 키 불필요)
```

1.0부터 메이저 버전 안의 업그레이드는 API, 명령, 설정을 지킵니다([docs/STABILITY.ko.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/STABILITY.ko.md)).

### 소스에서 실행 (Next.js 대시보드 포함)

```bash
git clone https://github.com/ma-pmo/ma-pmo-ext.git && cd ma-pmo-ext
make dev          # 의존성 설치 + .env 생성
make db-init      # SQLite 스키마 + 픽스처 로드
make test         # 테스트
make api          # FastAPI http://localhost:8000/docs
make web          # 대시보드 http://localhost:3000
```

**LLM 선택지** (모두 선택 사항 — 없으면 결정론적 폴백으로 동작):

| 모드 | 설정 |
|---|---|
| 오프라인 | 설정 불필요 |
| 로컬 Ollama (무료) | `ollama pull llama3.1:8b` 후 `make api-ollama` |
| Anthropic Claude | `.env`에 `ANTHROPIC_API_KEY` 설정 후 `make api` |

도커로는 릴리스마다 올라가는 이미지를 그대로 씁니다.

```bash
docker compose up   # 클론한 폴더에서. 클론 없이는 아래 두 줄
docker run -d -p 8000:8000 -v ma-pmo-data:/app/data ghcr.io/ma-pmo/ma-pmo-api:latest
docker run -d -p 3000:3000 -e MA_PMO_API_BASE=http://localhost:8000 ghcr.io/ma-pmo/ma-pmo-web:latest
```

Docker Compose·Kubernetes 배포는 [deploy/README.ko.md](deploy/README.ko.md)를 참고하세요.

### 연동 (Slack, 웹훅, Jira, GitHub, Linear)

환경 변수만으로 켜고 끕니다. 연동이 실패해도 에이전트는 멈추지 않습니다.

```bash
MA_PMO_INTEGRATIONS=slack,jira       # 트래커: jira | github | linear (하나만)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
JIRA_BASE_URL=https://your-team.atlassian.net  JIRA_EMAIL=...  JIRA_API_TOKEN=...  JIRA_PROJECT_KEYS=PAY,DATA
MA_PMO_CALENDAR_DIR=./calendars     # 사람별 <resource_id>.ics: A3가 회의·휴가를 피해 배정
MA_PMO_RETRIEVER=vector             # A7 벡터 검색 (오프라인, 또는 MA_PMO_EMBEDDING_MODEL=...)
```

`GET /integrations`로 켜진 연동을 확인하고, `POST /integrations/slack/test`로 테스트 메시지를 보낼 수 있습니다. 설정 방법·이벤트 목록·직접 만드는 법은 [docs/INTEGRATIONS.ko.md](docs/INTEGRATIONS.ko.md)를 참고하세요.

### 나만의 에이전트 추가 (플러그인)

작업자 에이전트를 별도 패키지로 만들 수 있습니다. `AgentSpec`을 선언하고 `ma_pmo.agents` entry point에 등록하면 오케스트레이터가 라우팅하고, 기본 에이전트와 같은 감사 로그와 승인 게이트를 거칩니다. 설치된 목록은 `ma-pmo agents`로 봅니다. 안내: [docs/PLUGINS.ko.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/PLUGINS.ko.md), 예제: [examples/agent-plugin](https://github.com/ma-pmo/ma-pmo-ext/tree/main/examples/agent-plugin)

### MCP 서버 (AI 어시스턴트 연결)

```bash
pip install "ma-pmo[mcp]"
claude mcp add ma-pmo -- ma-pmo mcp      # 다른 MCP 클라이언트는 명령 `ma-pmo mcp`
```

포트폴리오 현황, CPM 일정, 리스크, 승인 대기, 시나리오, H1~H5 판정, 과거 교훈의 8개 도구를 제공합니다. 승인은 사람만 합니다. 설정: [docs/MCP.ko.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/MCP.ko.md)

### 에이전트 실행 추적 (OpenTelemetry)

`pip install "ma-pmo[otel]"` 후 `OTEL_ENABLED=true`(Jaeger·Tempo·컬렉터로 보내려면 `OTEL_EXPORTER_OTLP_ENDPOINT`도)를 켜면, 시나리오 실행 하나가 워크플로 → 에이전트 → LLM 호출로 이어진 트레이스 하나가 되고 대체 경로 사용도 표시됩니다. 로컬 Jaeger 설정: [infra/otel](https://github.com/ma-pmo/ma-pmo-ext/blob/main/infra/otel/README.md)

### 인증

로컬에서 쓰기 편하도록 API 인증은 **꺼진** 상태로 시작합니다. 다른 사람이 접근할 수 있게 되기 전에 역할(`viewer`, `operator`, `approver`, `admin`)이 있는 API 키를 켜세요. 그러면 승인 기록에는 인증된 사용자가 남습니다.

```bash
MA_PMO_AUTH_MODE=api_key
MA_PMO_API_KEYS=alice:approver:$(openssl rand -hex 24),ci-bot:operator:$(openssl rand -hex 24)
```

조직의 ID 공급자로 로그인하려면 `MA_PMO_AUTH_MODE=oidc`를 쓰고, 프록시 헤더 같은 다른 방식은 직접 만든 인증기로 붙입니다: [docs/AUTH.ko.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/AUTH.ko.md). 설치 하나를 여러 팀이나 고객사가 함께 쓰는 방법(워크스페이스, 역할, 예산, 사용량, 보관 기간, 맞는 라이선스)은 [docs/MULTI-TEAM.ko.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/MULTI-TEAM.ko.md)에 있습니다.

### 언어 설정

| 위치 | 방법 |
|---|---|
| 대시보드 | 우측 상단 언어 메뉴(선택 기억) 또는 URL에 `?lang=ko`(`zh`, `ja`) |
| API | `?lang=ko`(`zh`, `ja`) 쿼리 파라미터 또는 `Accept-Language` 헤더 |
| CLI·보고서·LLM 출력 기본값 | `MA_PMO_LANG=en`(기본), `ko`, `zh`, `ja` |

에이전트는 요청한 언어로 글을 쓰고, 쓴 글은 그 언어 그대로 저장됩니다. 나중에 언어를 바꿔도 앞선 기록은 번역되지 않습니다. 교육 과정 실습(`ma-pmo learn`)과 논문 실험은 영어와 한국어만 있고, 다른 두 언어에서는 영어로 나옵니다.

### 엔드투엔드 데모

```bash
curl -X POST 'localhost:8000/orchestrate?lang=ko' \
  -H 'content-type: application/json' \
  -d '{"goal": "Q1 포트폴리오 경영 보고 생성"}'
# → A1이 A5로 라우팅 → 상태 취합 → 보고 생성(LLM 또는 폴백) → report.v1 검증 → RCT KPI 기록

curl 'localhost:8000/kpi?axis=time'       # RCT(보고 주기 시간)
curl localhost:8000/approvals              # HITL 대기 큐

# A4 리스크: 이벤트 구동 조기탐지
curl -X POST 'localhost:8000/webhooks/issue?lang=ko' \
  -H 'content-type: application/json' \
  -d '{"project_id": "PROJ-31", "event_type": "issue_updated"}'
curl 'localhost:8000/risks'                # 리스크 등록부

# A2 계획 · A3 자원 · A6 거버넌스 · A7 지식 (결정론적)
curl -X POST localhost:8000/plan
curl -X POST localhost:8000/allocate
curl -X POST 'localhost:8000/gate-review?gate=G2-planning&lang=ko'
curl -G 'localhost:8000/knowledge/search?lang=ko' --data-urlencode 'q=데이터 마이그레이션 지연 리스크'

# 시나리오 (계획 → 수행 → 완료 → 인사이트) + 논문용 Markdown
curl -X POST 'localhost:8000/scenarios/quarterly_review/run?format=markdown&lang=ko'
curl 'localhost:8000/eval?lang=ko'         # H1~H5 JSON
```

> 게이트 ID는 `G1-initiation`, `G2-planning`, `G3-execution`, `G4-closure` 입니다. 이전 버전의 한글 ID(`G2-계획완료` 등)도 그대로 인식합니다.

### 우리 조직 데이터로 평가하기 (템플릿)

```bash
ma-pmo template data ./my-org            # 입력 양식(CSV/JSON) + 작성 안내(영어·한국어) 생성
ma-pmo template validate ./my-org        # 날짜·숫자·ID·순환 참조를 파일·줄 번호와 함께 검사
ma-pmo eval --data ./my-org              # 폴더 안 별도 DB에서 H1~H5 평가
ma-pmo template report --data ./my-org --format html --out report.html   # 판정이 담긴 보고서
ma-pmo harness new risk_focus --hypothesis H3 --repeat 3                  # 새 실험 뼈대 생성
```

HTTP로도 쓸 수 있습니다: `GET /templates/data.zip`, `POST /templates/validate`(zip 본문), `GET /eval/report?format=md|html`.

### 하네스 엔지니어링 배우기 (교육 과정)

믿고 쓸 수 있는 멀티 에이전트 시스템을 만드는 방법을 이 코드베이스로 배우는 강의 8개와, 시작 코드·정답·자동 채점이 있는 실습 6개(알림, 데이터 고치기, 제거 실험, 트래커, MCP 도구, 게이트 보정)입니다. 오프라인, API 키 불필요.

```bash
ma-pmo learn list          # 실습 6개
ma-pmo learn start 1       # 시작 코드를 ./learn/lab1에 복사
ma-pmo learn check 1       # 요구사항별 ✓/✗와 힌트
```

시작: [docs/learn/README.ko.md](https://github.com/ma-pmo/ma-pmo-ext/blob/main/docs/learn/README.ko.md)

## 아키텍처

```
Presentation   Next.js 대시보드 · 시나리오 · HITL 승인 UI (영어/한국어)
Orchestration  A1 Orchestrator · workflows run by one LangGraph executor
Workers        A2 계획 · A3 자원 · A4 리스크 · A5 보고 · A6 거버넌스 · A7 지식
Shared state   Blackboard(PortfolioState) · append-only 메시지 로그
Persistence    기본 SQLite, ma-pmo[postgres]로 Postgres · 마이그레이션 · 실행 기록 · LangGraph 체크포인트
Platform       LLM 게이트웨이(LiteLLM: Anthropic/Ollama) · 로컬 RAG · 구조화 로깅
```

| 에이전트 | 역할 | LLM 필요 여부 |
|---|---|---|
| A1 오케스트레이터 | 목표 분해 → 작업자 라우팅 → 종합 | 선택 (키워드 라우팅 폴백) |
| A2 계획 | CPM 임계경로·예상완료·SPI/슬리피지 | 불필요 |
| A3 자원 | 스킬 매칭 배분·활용률/유휴율·과부하 경보 | 불필요 |
| A4 리스크 | 규칙기반 신호 → 심각도·완화책 → HITL 게이트 | 선택 (규칙기반 폴백) |
| A5 보고 | 경영 보고(`report.v1`) + RCT | 선택 (규칙기반 폴백) |
| A6 거버넌스 | 체크리스트 기반 스테이지 게이트 G1~G4 | 불필요 |
| A7 지식 | 출처 인용을 강제하는 교훈 검색 | 검색 불필요, 종합은 선택 |

## 가설 검증 (H1~H5)

| 가설 | 측정 | 기준선 / 정답 |
|---|---|---|
| H1 보고시간 | A5 실행 시 RCT 전후 | `ma_pmo/fixtures/baselines.json` 수작업 기준 |
| H2 유휴율 | 자원 활용률/유휴율 (A3) | 목표 활용률 |
| H3 리스크 | 규칙기반 탐지 precision/recall/F1 | `ma_pmo/fixtures/risk_ground_truth.json` 레이블 |
| H4 성공률 | A7 지식 ablation (citation 커버리지) | A7 on/off |
| H5 조절효과 | 포트폴리오 복잡성 층화 SPI | 복잡성 중앙값 |
| 확신도 보정 | 에이전트 확신도의 ECE / Brier, HITL 기준값별 효과 | 리스크 레이블, 승인 결정 |

재현 절차 전체는 [docs/PAPER_VALIDATION_GUIDE.ko.md](docs/PAPER_VALIDATION_GUIDE.ko.md), 배치 실험·ablation은 [ma_pmo/harness/README.ko.md](ma_pmo/harness/README.ko.md)를 참고하세요.

### 5축 KPI

| 축 | 지표 | 계측 방법 |
|---|---|---|
| 시간 | 보고 주기 시간(RCT) | 요청 → 완료 타임스탬프 |
| 자원 | 활용률 / 유휴율 | 배분 vs 가용 용량 |
| 전달 | SPI, 슬리피지, 게이트 점수 | CPM + EVM 이벤트 |
| 리스크 | 선행시간(RLT), 탐지 수 | 탐지 시점 vs 예상 발현 |
| 비용 | 토큰, 지연, 승인 지연 | LLM 게이트웨이 사용량 + HITL |

> 원 시뮬레이션이 누락했던 **에이전트 운용 비용**(토큰·지연·핸드오프·승인 지연)까지 포함합니다.

### 논문 ↔ 구현 추적성

| 논문 | 구현 |
|---|---|
| §3.2 에이전트 표 | `ma_pmo/agents/` |
| §3.3 메시지 프로토콜 | `ma_pmo/core/schemas/`, `ma_pmo/core/protocol.py` |
| §3.5 5축 지표 | `ma_pmo/core/kpi.py`, `kpi_event` 테이블 |
| §4 시뮬레이션 → 실측 | `ma_pmo/agents/`, `ma_pmo/core/`, `ma_pmo/eval/` |
| 가설 H1~H5 | `ma_pmo/eval/`, `ma_pmo/harness/` |
| §8 거버넌스(HITL) | `ma_pmo/core/hitl.py`, `ma_pmo/core/executor.py` |

## 디렉토리 구조

```
ma_pmo/            Python 패키지 (PyPI 배포)
  agents/          A1~A7, 에이전트 레지스트리
  sdk/             에이전트 플러그인용 공개 SDK
  api/             FastAPI 앱·라우터
  core/            스키마·프로토콜·KPI·HITL·그래프·i18n·시나리오
  connectors/      이슈트래커(mock)·자원 캘린더(.ics)·지식 스토어
  integrations/    Slack·웹훅·Jira·GitHub·Linear 연동 + 플러그인 레지스트리
  db/              SQLAlchemy 모델·초기화
  eval/  harness/  가설 검증·실험 하네스
  learn/           교육 과정 실습: 시작 코드·정답·자동 채점
  fixtures/        데모 포트폴리오·교훈(영어+한국어)·기준선
apps/web/          Next.js 대시보드 (영어/한국어)
deploy/  infra/    Docker·Kubernetes·선택적 운영 인프라
docs/              논문 검증 가이드·교육 과정(docs/learn)·증거 자료·스크린샷
tests/             pytest
```

## 기여하기

기여를 환영합니다! 개발 환경, 테스트, PR 절차는 [CONTRIBUTING.md](CONTRIBUTING.md)를 참고하고 [행동 강령](CODE_OF_CONDUCT.md)을 지켜주세요. 보안 취약점은 [SECURITY.md](SECURITY.md) 절차에 따라 비공개로 신고해주세요. 변경 내역은 [CHANGELOG.md](CHANGELOG.md)에 있습니다.

## 라이선스

MA-PMO는 **듀얼 라이선스**로 배포됩니다.

| 사용 형태 | 라이선스 | 비용 |
|---|---|---|
| 개인·학술·연구·평가·오픈소스 프로젝트 | [GNU AGPL-3.0-or-later](LICENSE) | 무료 |
| AGPL 의무를 지킬 수 없거나 원치 않는 상업적/독점 사용 (예: 소스 비공개 SaaS, 자사 상용 제품에 탑재, 소스 공개 없이 서비스로 운영) | [상업용 라이선스](COMMERCIAL_LICENSE.md) | 별도 문의 |

AGPL 하에서는 **상업적 목적을 포함해** 자유롭게 사용·수정·재배포할 수 있습니다. 단, 수정본을 배포하거나 **네트워크를 통해 사용자에게 서비스하는 경우(AGPL 제13조)에도** 해당 수정본의 전체 소스코드를 AGPL로 공개해야 합니다. 이 조건이 사업상 어렵다면 상업용 라이선스로 해당 의무 없이 사용할 수 있으며, 기술지원·보증·맞춤 조건을 포함할 수 있습니다.

1.0.1부터는 AGPL 제7조에 따른 [추가 조항](ADDITIONAL_TERMS.md)이 적용됩니다. MA-PMO나 이를 고친 버전을 배포할 때는 저작권 고지와 저작자 표시를 지우지 않고, 수정한 버전은 수정했다고 표시하며, MA-PMO를 자신의 저작물로 내세우지 않아야 합니다.

Copyright © 2026 myeongjin.ji. [NOTICE](NOTICE) 참고.

> 이 섹션은 이해를 돕기 위한 요약이며 법률 자문이 아닙니다. 실제 조건은 [LICENSE](LICENSE) 원문을 따릅니다.

## 상표

"MA-PMO" 명칭과 로고는 myeongjin.ji의 상표입니다. 오픈소스 라이선스는 코드에 적용되며 이름에는 적용되지 않습니다. "MA-PMO로 만든", "MA-PMO 포크"처럼 사실대로 언급하는 것은 자유지만, 상용 제품·서비스 이름으로 쓰려면 허락이 필요합니다. 자세한 내용은 [TRADEMARKS.md](TRADEMARKS.md)를 참고하세요.

## 상업적 이용 및 문의

📧 **[mjinttt@gmail.com](mailto:mjinttt@gmail.com)**

- **상업용 라이선스** — 소스 비공개/SaaS/OEM 사용, 가격 및 조건
- **기업 지원** — 배포, 연동(Jira·캘린더·벡터DB 커넥터), 커스터마이징
- **연구 협업** — 논문 검증(H1~H5), 공동 실험, 인용 관련 문의
- **기타 문의** — 공개 이슈로 다루기 어려운 모든 질문

버그·기능 제안은 다른 사용자도 볼 수 있도록 [GitHub Issues](https://github.com/ma-pmo/ma-pmo-ext/issues)에 남겨주세요. 보안 취약점은 공개 이슈 대신 [SECURITY.md](SECURITY.md) 절차를 따라 비공개로 신고해주세요.

## 참고 연구

에이전트 결정 검토는 *ArcticSwarm: Deferring Early Consensus in Long-Horizon Multi-Agent Research*(Yoon, Liu, Wang, Wu, Xu, Kuang, Hwang, He, Yao, 2026, [arXiv:2609.01870](https://arxiv.org/abs/2609.01870), CC BY 4.0)를 따르며, 프로젝트 관리에 맞게 독립적으로 구현했습니다. 이 논문 저장소의 코드는 포함하지 않습니다. [docs/REVIEW.ko.md](docs/REVIEW.ko.md#참고-연구)를 참고하세요.

## 인용

연구에 MA-PMO를 사용하셨다면 [CITATION.cff](CITATION.cff)(GitHub의 "Cite this repository" 버튼)로, 사용한 버전과 함께 인용해주세요.

```bibtex
@software{ma_pmo,
  author  = {Ji, Myeongjin},
  title   = {{MA-PMO: Multi-Agent Project Management Office}},
  year    = {2026},
  version = {1.0.1},
  doi     = {10.5281/zenodo.25689774},
  url     = {https://github.com/ma-pmo/ma-pmo-ext},
  license = {AGPL-3.0-or-later}
}
```

DOI [10.5281/zenodo.25689774](https://doi.org/10.5281/zenodo.25689774)는 항상 최신 버전으로 연결됩니다. 버전마다 별도의 DOI도 있으며 Zenodo 페이지에 나옵니다. 실제로 실행한 버전을 정확히 가리키려면 그 DOI를 쓰세요(1.0.1: [10.5281/zenodo.25689775](https://doi.org/10.5281/zenodo.25689775)).
