# 공개 읽기 전용 데모

**[English](README.md) | 한국어**

바로 가기: **<https://huggingface.co/spaces/ma-pmo/demo>**

가상의 데모 데이터로 도는 대시보드이며 LLM도 키도 쓰지 않습니다. 누구나 둘러볼 수 있지만 아무도 바꿀 수
없습니다. 두 가지 형태가 있습니다. API와 대시보드를 담은 컨테이너 하나(컨테이너를 돌리는 곳 어디서나)와,
거기서 녹화한 정적 사본(아래의 Hugging Face Space)입니다.

## 읽기 전용이 되는 방식

`MA_PMO_READ_ONLY=true` ([docs/AUTH.ko.md](../../docs/AUTH.ko.md#읽기-전용-데모) 참고):

- 인증 모드나 키와 상관없이 모든 호출자가 `viewer`입니다.
- 데이터를 바꾸는 요청은 모두 `403`입니다: 승인, 시나리오·에이전트 실행, 긴급 정지, 정책, 예산,
  역할, RAID 수정, 워크플로 초안, 웹훅.
- 아무것도 저장하지 않는 검사 두 가지만 열려 있습니다 (`POST /templates/validate`, `/workflows/validate`).
- 대시보드에 **읽기 전용 데모** 배지가 뜨고 정지 버튼은 보이지 않습니다.

데이터는 컨테이너 안의 SQLite에 있고 시작할 때마다 다시 채워집니다. 그래서 재시작하면 데모는 언제나
처음 상태로 돌아갑니다.

## 만드는 방식

[`Dockerfile`](Dockerfile)이 저장소를 `MA_PMO_REF`(기본 `main`)에서 내려받아 대시보드를 **정적 파일**로
빌드하고(`MA_PMO_STATIC_EXPORT=1`: HTML과 JavaScript만, Next.js 서버 없음) API를 설치합니다.
[`start.sh`](start.sh)가 [`serve.py`](serve.py)를 `$PORT`(7860)에서 띄웁니다. `serve.py`는 페이지를 내주고
`/api/*`는 앞의 `/api`를 떼고 API로 넘깁니다. 그래서 API는 평소와 같은 경로와 역할 검사를 쓰고, 브라우저는
주소 하나만 씁니다. 그 전에 `start.sh`가 데모 포트폴리오를 넣고 [`seed.py`](seed.py)를 실행합니다. 에이전트가
데모 달력(2026-02-16)으로 주간 현황, 위험, 브리핑, 게이트 검토 워크플로를 돌려서, 오늘 화면에 결정할 일이, 기록 화면에
실행과 결정, 보고서가 생깁니다.

인터넷에 노출되는 Next.js 서버가 없으므로 Next.js 서버 쪽 보안 권고(이미지 최적화, 서버 컴포넌트,
미들웨어)가 데모에는 닿지 않습니다. `/_next/image`는 404입니다.

내 체크아웃으로 직접 돌려 보기:

```bash
docker build -f deploy/demo/Dockerfile --build-context source=. -t ma-pmo/demo .
docker run --rm -p 7860:7860 ma-pmo/demo     # http://localhost:7860
```

메모리는 약 350 MB입니다. 컨테이너 하나를 돌릴 수 있는 곳이면 어디든 됩니다.

## Hugging Face Space (정적)

조직의 Docker Space는 Hugging Face 유료 플랜이 필요하지만 정적 Space는 무료라서, `ma-pmo/demo`의 공개
데모는 정적입니다. 서버가 전혀 돌지 않습니다. [`static/build.sh`](static/build.sh)가 위의 컨테이너를 띄워
정적 대시보드를 꺼내고, [`static/record.mjs`](static/record.mjs)가 모든 페이지를 네 언어로 열어(상세 페이지,
선택 항목, 버튼 포함) 대시보드가 `/api`에서 읽은 응답을 모두 `snapshot.json`에 담습니다. Space에서는
[`static/runtime-config.js`](static/runtime-config.js)가 그 파일로 대시보드의 API 호출에 답합니다. 바꾸는
요청은 읽기 전용 403, 녹화되지 않은 읽기는 그렇다고 알려 주는 404를 받습니다.

```bash
deploy/demo/static/build.sh                      # -> deploy/demo/static/out (Docker, Chrome 필요)
hf upload ma-pmo/demo deploy/demo/static/out . --repo-type space
```

대시보드나 데모 데이터가 바뀌면 두 명령을 다시 돌려 갱신합니다. 컨테이너를 돌릴 수 있는 곳이라면
[Dockerfile](Dockerfile)을 쓰세요. 녹화에서 빠진 읽기까지 모두 동작합니다.
