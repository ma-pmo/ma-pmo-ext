# MA-PMO 패키징 & 배포 가이드

**[English](README.md) | 한국어**

> 영문 문서가 기준이며, 이 문서는 한국어 번역본입니다.


모듈화된 멀티 에이전트 시스템을 **① 로컬 → ② Docker Compose(전달 가능) → ③ Kubernetes(Pod)** 로
단계적으로 배포한다. LLM 은 로컬 **Ollama**(무료) 또는 Anthropic 중 선택.

## 구성 요소 (모듈)

| 모듈 | 이미지 | 역할 |
|---|---|---|
| API | `ghcr.io/ma-pmo/ma-pmo-api` (직접 빌드: `ma-pmo/api`) | FastAPI + LangGraph 오케스트레이션(A1~A7) + KPI + eval |
| Web | `ghcr.io/ma-pmo/ma-pmo-web` (직접 빌드: `ma-pmo/web`) | Next.js 대시보드·시나리오·HITL 승인 UI |
| Postgres | `postgres:16` | 업무 데이터(선택; 기본 SQLite 볼륨) |
| Ollama | `ollama/ollama` | 로컬 LLM (선택; 무료 추론) |

---

## ① 로컬 실행

```bash
make dev && make db-init
make ollama-check          # Ollama 모델 확인
make api-ollama            # Ollama 로 LLM 경로 실측 (API 키 불필요)
make web                   # 대시보드
```

---

## 공개 이미지

GitHub 릴리스마다 두 이미지를 GitHub Container Registry에 amd64와 arm64용으로 올립니다.
`ghcr.io/ma-pmo/ma-pmo-api`와 `ghcr.io/ma-pmo/ma-pmo-web`이고, 태그는 버전(`X.Y.Z`),
마이너 버전(`X.Y`), `latest`입니다. 운영에서는 버전을 고정하세요.

```bash
docker run -d --name ma-pmo-api -p 8000:8000 -v ma-pmo-data:/app/data ghcr.io/ma-pmo/ma-pmo-api:latest
docker run -d --name ma-pmo-web -p 3000:3000 -e MA_PMO_API_BASE=http://localhost:8000 ghcr.io/ma-pmo/ma-pmo-web:latest
```

- `MA_PMO_API_BASE`: **브라우저가** 부르는 API 주소입니다. 웹 컨테이너가 시작할 때 읽습니다.
  없으면 이미지에 들어 있는 주소(`http://localhost:8000`)를 씁니다.
- `MA_PMO_API_KEY`: API를 `MA_PMO_AUTH_MODE=api_key`로 돌릴 때만 씁니다. 대시보드를 여는
  사람은 누구나 볼 수 있으니 조회자나 승인자 키를 쓰세요.
- `MA_PMO_SOURCE_URL`: 수정한 버전을 운영할 때 **두 컨테이너 모두에** 설정합니다. 사용자가 그 소스를 받을 수
  있는 주소이며(AGPL 제13조), 대시보드와 API 문서가 이 주소로 연결합니다.
- API 설정은 `docker-compose.yml`과 같습니다(`LLM_MODEL`, `DB_URL` 등).
- Compose로: `docker compose up`이 이 이미지를 쓴다(아래). 버전을 고정하려면
  `MA_PMO_API_IMAGE=ghcr.io/ma-pmo/ma-pmo-api:X.Y.Z MA_PMO_WEB_IMAGE=ghcr.io/ma-pmo/ma-pmo-web:X.Y.Z`.

---

## ② Docker Compose (전달 가능 형태)

공개 이미지로 전체 스택을 띄운다. API 키도 Ollama도 빌드도 필요 없다. 모델을 정하지 않으면 모든 에이전트가
결정론적 로직으로 오프라인 실행된다.

```bash
docker compose up

# 접속: 대시보드 http://localhost:3000 · API http://localhost:8000/docs
```

- 호스트 Ollama 사용: `LLM_MODEL=ollama_chat/llama3.1:8b LLM_MODEL_FAST=ollama_chat/llama3.1:8b LLM_API_BASE=http://host.docker.internal:11434 docker compose up`
- Anthropic 사용: `ANTHROPIC_API_KEY=sk-... LLM_MODEL=anthropic/claude-sonnet-5 docker compose up`
- Postgres 사용: `DB_URL=postgresql+psycopg://mapmo:mapmo@postgres:5432/mapmo docker compose --profile postgres up`
- 이 체크아웃에서 직접 빌드: `docker compose -f docker-compose.yml -f docker-compose.build.yml up --build`
  (`NEXT_PUBLIC_API_BASE`로 대시보드에 넣을 API 주소를 정한다)

전달: `docker save ma-pmo/api ma-pmo/web | gzip > ma-pmo-images.tar.gz` 로 이미지 번들 배포 가능.

---

## ③ Kubernetes (Pod 배포)

매니페스트: `deploy/k8s/` (namespace → config → postgres → ollama → api → web → ingress).

```bash
# 1) 이미지: 매니페스트는 공개된 ghcr.io 이미지를 씁니다. 직접 빌드한 이미지를 쓰려면
#    빌드해 push하거나 로드한 뒤 40-api.yaml, 50-web.yaml의 image:를 바꾸세요
#    (kind 예) kind load docker-image ma-pmo/api:latest ma-pmo/web:latest

# 2) 배포
kubectl apply -f deploy/k8s/

# 3) Ollama 모델 pull (클러스터 내 Ollama 사용 시 1회)
kubectl -n ma-pmo exec deploy/ollama -- ollama pull llama3.1:8b

# 4) 상태 확인
kubectl -n ma-pmo get pods,svc,ingress
```

접속: `/etc/hosts` 에 `<ingress-ip> mapmo.local api.mapmo.local` 추가 후 http://mapmo.local

### 주의 사항
- **API 레플리카**: `DB_URL`이 Postgres면 `replicas`를 늘릴 수 있습니다. 체크포인트가 Postgres에 있고, 마이그레이션은 잠금으로
  보호되며, 임대(lease)가 실행 하나를 한 프로세스에만 줍니다. SQLite는 항상 1 레플리카입니다.
- **멈춘 실행**: 프로세스가 죽은 실행은 다음 API 시작 때 `interrupted`로 표시되고, 임대(`MA_PMO_RUN_LEASE_SEC`, 기본 300초)가 끝나면
  `POST /runs/{id}/resume`으로 이어 갈 수 있습니다. 끝난 단계는 재사용하고 메시지·KPI는 두 번 쓰이지 않지만, 재시도된 A4·A5 단계는 리스크·보고서 행을 하나 더 만들 수 있습니다.
- **브라우저가 부르는 API 주소**: `50-web.yaml`의 `MA_PMO_API_BASE`로 정합니다(기본 `http://api.mapmo.local`, 인그레스 호스트). `NEXT_PUBLIC_API_BASE`는 이미지에 들어가는 대체값일 뿐입니다.
- **Ollama 리소스**: llama3.1:8b 는 ~8GB 메모리 필요. GPU 노드 권장. 외부 Ollama 사용 시 `30-ollama.yaml` 생략하고 ConfigMap 의 `LLM_API_BASE` 만 변경.
- **Secret**: Anthropic 사용 시 `ma-pmo-secrets.ANTHROPIC_API_KEY` 채우고 ConfigMap 의 LLM_MODEL/LLM_API_BASE 조정.

---

## 공개 읽기 전용 데모

API와 대시보드를 컨테이너 하나에 담은 읽기 전용 데모(Hugging Face Space): [deploy/demo](demo/README.ko.md).

## 업그레이드

데이터베이스를 백업하고 새 버전을 설치한 뒤 `ma-pmo db upgrade`를 실행합니다(`ma-pmo db status`로
현재·최신 버전 확인). 컨테이너 entrypoint는 시작할 때 자동으로 실행합니다. 0.4 이하 데이터베이스는
데이터를 유지한 채 이어받습니다. 0.5에서 올리면 기존 행은 `default` 워크스페이스로 옮겨집니다. API 복제본이 여러 개면 배포 전에 업그레이드를 한 번만 실행하세요.
1.0부터 메이저 버전 안의 업그레이드는 API, 명령, 설정을 지킵니다. [docs/STABILITY.ko.md](../docs/STABILITY.ko.md)를 보세요.

## Postgres 역할

설치 하나를 여러 팀이 함께 쓴다면 [docs/MULTI-TEAM.ko.md](../docs/MULTI-TEAM.ko.md)도 보세요.

워크스페이스는 두 겹으로 분리됩니다. API가 한 번, Postgres 행 수준 보안(마이그레이션 `0007`)이 한 번
더 막습니다. Postgres는 슈퍼유저와 `BYPASSRLS` 역할에는 행 수준 보안을 적용하지 않으므로, API는
**데이터베이스를 소유한 일반 역할**로 접속해야 합니다. compose 파일과 `k8s/20-postgres.yaml`은 이렇게
되어 있습니다. `postgres`가 관리자이고, 처음 시작할 때 `deploy/postgres/init-app-role.sh`가 `mapmo`를
만듭니다. `SELECT rolsuper FROM pg_roles WHERE rolname = current_user`로 확인하세요(`f`여야 합니다).

이 변경 전에 만든 데이터베이스는 예전 슈퍼유저 `mapmo`가 소유하며, 이 역할은 슈퍼유저를 벗을 수
없습니다. API가 여전히 워크스페이스를 분리하지만 두 번째 방어선은 없습니다. 추가하려면 새 일반 역할로
데이터베이스를 옮기세요(먼저 백업).

```sql
-- 슈퍼유저로 MA-PMO 데이터베이스에서 실행한 뒤 DB_URL을 mapmo_app으로 바꿉니다
CREATE ROLE mapmo_app LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '<new password>';
ALTER DATABASE mapmo OWNER TO mapmo_app;
ALTER SCHEMA public OWNER TO mapmo_app;
DO $$
DECLARE t record;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I OWNER TO mapmo_app', t.tablename);
  END LOOP;
END $$;
```

## 헬스체크 / 스모크

```bash
kubectl -n ma-pmo port-forward svc/api 8000:8000 &
curl localhost:8000/health
curl -X POST localhost:8000/scenarios/quarterly_review/run   # 4단계 협업
curl localhost:8000/eval                                     # H1~H5
```
