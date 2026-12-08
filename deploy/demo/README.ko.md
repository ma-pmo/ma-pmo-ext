# 공개 읽기 전용 데모

**[English](README.md) | 한국어**

바로 가기: **<https://huggingface.co/spaces/ma-pmo/demo>**

API와 대시보드를 컨테이너 하나에 담았고, 가상의 데모 데이터로 돌며 LLM도 키도 쓰지 않습니다.
누구나 둘러볼 수 있지만 아무도 바꿀 수 없습니다.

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
주소 하나만 씁니다.

인터넷에 노출되는 Next.js 서버가 없으므로 Next.js 서버 쪽 보안 권고(이미지 최적화, 서버 컴포넌트,
미들웨어)가 데모에는 닿지 않습니다. `/_next/image`는 404입니다.

내 체크아웃으로 직접 돌려 보기:

```bash
docker build -f deploy/demo/Dockerfile --build-context source=. -t ma-pmo/demo .
docker run --rm -p 7860:7860 ma-pmo/demo     # http://localhost:7860
```

메모리는 약 350 MB입니다. 컨테이너 하나를 돌릴 수 있는 곳이면 어디든 됩니다.

## Hugging Face Space

Space `ma-pmo/demo`에는 파일 두 개만 있습니다.

| Space 안 | 가져오는 곳 |
|---|---|
| `Dockerfile` | [deploy/demo/Dockerfile](Dockerfile) |
| `README.md` | [deploy/demo/space-README.md](space-README.md) (Space 설정: Docker SDK, 포트 7860) |

`main`에 바뀐 내용이 들어간 뒤 데모를 갱신하려면 Space의 **Settings**에서 **Factory rebuild**를 누르세요.
특정 릴리스에 고정하려면 Space의 `Dockerfile`에서 `ARG MA_PMO_REF=v0.13.0`처럼 바꾸면 됩니다.
