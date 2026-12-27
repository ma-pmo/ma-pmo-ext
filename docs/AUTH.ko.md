# API 인증

**[English](AUTH.md) | 한국어**

API는 설치 직후 데모와 대시보드가 바로 동작하도록 인증이 **꺼진** 상태로 배포됩니다. 다른 사람이
API에 접근할 수 있게 되기 전에, 특히 승인 API를 열기 전에 반드시 켜세요.

설치 하나를 여러 팀이나 고객사가 함께 쓰려면 [MULTI-TEAM.ko.md](MULTI-TEAM.ko.md)부터 보세요.
워크스페이스, 로그인, 예산, 사용량, 보관 기간, 라이선스를 순서대로 정리해 두었습니다.

## 모드

| `MA_PMO_AUTH_MODE` | 호출자 | 용도 |
|---|---|---|
| `off` (기본값) | 모든 역할을 가진 익명 사용자 | 로컬 개발, 데모 |
| `api_key` | `MA_PMO_API_KEYS`에 등록된 키의 주인 | 소규모 팀, 스크립트, CI, MCP 클라이언트 |
| `oidc` | 조직의 ID 공급자(IdP)에 로그인한 사람 | SSO가 있는 조직 (Keycloak, Google, Entra ID, Okta 등) |
| `custom` | 직접 만든 인증기가 돌려주는 사용자 | JWT, 인증 프록시, 그 밖의 방식 |

설정이 잘못되면 API가 실수로 열린 채 돌지 않고, 시작할 때 명확한 오류를 내고 멈춥니다.

## 읽기 전용 데모

`MA_PMO_READ_ONLY=true`를 켜면 어떤 모드든 공개 데모가 됩니다. 관리자 키를 보내도 모든 호출자가
`viewer`이고, 무언가를 바꾸는 요청(승인, 에이전트·시나리오 실행, 긴급 정지, 정책, 예산, 역할, RAID 수정,
워크플로 초안, 웹훅)은 모두 `403`입니다. 아무것도 저장하지 않는 `POST /templates/validate`와
`POST /workflows/validate`만 열려 있습니다. `/system`과 `/auth/whoami`가 `read_only`를 알려 주고,
대시보드에는 **읽기 전용 데모** 배지가 뜹니다. 공개 데모가 이렇게 돕니다: [deploy/demo](../deploy/demo/README.ko.md).

## 역할

| 역할 | 할 수 있는 일 |
|---|---|
| `viewer` | 모든 조회(`GET`) |
| `operator` | 조회, 에이전트·시나리오 실행, 워크플로 초안 저장, 웹훅 전송(`POST`) |
| `approver` | 조회, HITL 결정 승인·반려(`POST /approvals/{id}`), 워크플로 버전 게시(`POST /workflows/{id}/versions/{v}/publish`), 모델 추천 결정(`POST /recommendations/{id}/approve\|reject`) |
| `admin` | 연동 테스트 전송, LLM 예산 변경(`PUT /budgets/{kind}`)을 포함한 모든 것 |

모든 역할은 조회할 수 있습니다. 키 하나에 역할을 여러 개 줄 수 있습니다: `operator+approver`.
`/health`, `/docs`, `/redoc`, `/openapi.json`, CORS 사전 요청은 항상 공개입니다.

인증이 켜져 있으면 **결정에 기록되는 승인자는 인증된 사용자**입니다. 요청 본문의 `approver` 값은
무시되므로 다른 사람 이름으로 승인할 수 없습니다.

## API 키

```bash
openssl rand -hex 24          # 사람이나 시스템마다 키 하나씩 생성
```

```bash
MA_PMO_AUTH_MODE=api_key
MA_PMO_API_KEYS=alice:approver:<키1>,ci-bot:operator:<키2>,dash:viewer+approver:<키3>
```

항목 형식은 `이름:역할+역할:키`이며, `워크스페이스/역할`로 쓴 역할은 그 워크스페이스에서만
적용됩니다([워크스페이스](#워크스페이스) 참고). 키는 16자 이상이고 서로 달라야 합니다. 둘 중 한 헤더로
보냅니다.

```bash
curl -H "Authorization: Bearer <키>" localhost:8000/kpi
curl -H "X-API-Key: <키>" localhost:8000/auth/whoami     # 내가 누구이고 어떤 역할인지
```

키를 바꿀 때는 새 항목을 추가하고, 클라이언트를 새 키로 바꾼 뒤, 옛 항목을 지우고 API를 다시
시작하세요.

## 대시보드

대시보드(`apps/web`)의 `NEXT_PUBLIC_API_KEY`에 `viewer` 역할(대시보드에서 승인한다면 `approver`도)
키를 넣으세요. 이 키는 대시보드를 여는 누구에게나 보이므로 대시보드는 내부망이나 SSO 프록시 뒤에
두세요. 대시보드의 일반 링크(HTML 보고서, 양식 다운로드)는 헤더를 보낼 수 없으니 같은 프록시를
통해 여세요.

## 워크스페이스

모든 요청은 워크스페이스 하나 안에서 실행됩니다. `X-Workspace` 헤더로 고르고, 없으면
`MA_PMO_WORKSPACE`(기본 `default`)를 씁니다. 모든 데이터가 자동으로 그 워크스페이스로 걸러지고, 다른
워크스페이스의 id는 찾을 수 없습니다.

그 워크스페이스에서 할 수 있는 일은 세 가지를 합친 것입니다.

| 출처 | 예 | 적용 범위 |
|---|---|---|
| 키의 일반 역할 | `ci-bot:operator:<키>` | 모든 워크스페이스 |
| 키의 `워크스페이스/역할` | `bob:acme/viewer+acme/approver:<키>` | `acme`에서만 |
| 데이터베이스 멤버십 | `ma-pmo workspace grant acme bob approver` | `acme`에서만 |

워크스페이스에 역할이 하나도 없으면 없는 워크스페이스와 똑같이 404를 받으므로, 다른 사람은 어떤
워크스페이스가 있는지 알 수 없습니다. Postgres에서는 데이터베이스도 행 수준 보안으로 같은 분리를
강제합니다([deploy/README.ko.md](../deploy/README.ko.md#postgres-역할) 참고). 승인하려면 그 승인이 속한 워크스페이스에서 `approver`가 필요합니다.
일반 역할은 모든 워크스페이스를 맡겨도 되는 사람과 시스템에만 주세요.

```bash
ma-pmo workspace create acme --name "Acme"
ma-pmo workspace grant acme bob approver     # bob = 키 이름 또는 인증기의 subject
ma-pmo workspace members acme
ma-pmo workspace revoke acme bob approver
curl -H "X-API-Key: <bob의 키>" -H "X-Workspace: acme" localhost:8000/approvals
```

### 조직 관리 화면

대시보드의 **관리 → 조직 관리**(`/org`)는 모든 워크스페이스를 한곳에 모읍니다. 저장된 멤버와 관리자,
이번 달 지출과 월 한도, 적용 중인 정책 버전, 정지 스위치를 보여 줍니다. 버튼으로 워크스페이스의 멤버를
열거나, 그 워크스페이스로 바꿔 비용 또는 정책 화면에서 예산과 정책을 고칩니다. 아래 카드는 역할이 어디서
오는지 보여 줍니다. 인증 모드, OIDC라면 발급자와 그룹마다 주는 역할, API 키라면 키마다 이름과 역할을
보여 줍니다(키 자체는 보여 주지 않음).

| 할 일 | 할 수 있는 사람 |
|---|---|
| 모든 워크스페이스 보기, 새로 만들기, 역할이 오는 곳 보기 | 조직 관리자: 워크스페이스 없이 `admin`인 사람(일반 역할, 또는 `admin`에 연결된 OIDC 그룹) |
| 한 워크스페이스의 멤버 부여와 회수 | 조직 관리자, 또는 그 워크스페이스에서 `admin`인 사람 |

워크스페이스 관리자는 그곳에서 자기 `admin` 역할을 스스로 지울 수 없습니다(다른 관리자에게
부탁하세요). 그래서 저장된 마지막 관리자를 실수로 잃지 않습니다. 부여와 회수는 모두 그 워크스페이스의
결정 기록에 `membership` 기록으로, 누가 했는지와 함께 남습니다. 같은 일을 API로:

```bash
curl -H "X-API-Key: <관리자 키>" localhost:8000/org/workspaces
curl -H "X-API-Key: <관리자 키>" -H "content-type: application/json" \
     -d '{"principal": "ana@example.com", "role": "approver"}' localhost:8000/org/workspaces/acme/members
curl -X DELETE -H "X-API-Key: <관리자 키>" \
     "localhost:8000/org/workspaces/acme/members?member=ana@example.com&role=approver"
```

### 사용량과 비용

같은 화면의 **사용량과 비용** 카드는 조직 관리자에게 워크스페이스마다 LLM 호출에 쓴 돈을 월별로(최근 3, 6,
12개월) 실행 수, 토큰과 함께 보여 줍니다. 월 위에 마우스를 올리면 실행, 호출, 실행 밖 지출이 나옵니다.
드라이런과 리플레이의 지출은 따로 세므로 이 숫자는 실제 실행의 비용입니다. 가격을 모르는 호출은 0으로
세지 않고 "가격 모름"으로 셉니다. **CSV**는 워크스페이스와 월마다 한 줄씩 내려받아 스프레드시트나
부서별 비용 배분에 씁니다.

```bash
curl -H "X-API-Key: <관리자 키>" "localhost:8000/org/usage?months=6"
curl -H "X-API-Key: <관리자 키>" "localhost:8000/org/usage?months=12&format=csv" > usage.csv
```

### 보관 기간

워크스페이스마다 양이 많은 감사 기록을 얼마나 보관할지 정합니다. 대상은 가드레일 기록(`guardrail_checks`),
알림 기록(`communications`), 비용 장부(`llm_calls`, 지난 달의 요약과 예산 계산도 함께 사라짐)입니다.
기본값은 아무것도 지우지 않는 것입니다. 기간을 정하지 않은 종류는 계속 보관합니다. 기간은 최소 180일이라
가드레일 기록은 적어도 6개월을 덮습니다(EU AI Act는 고위험 시스템 배포자에게 로그를 적어도 그만큼
보관하라고 합니다, 제26조 6항. 최소선일 뿐 법률 조언이 아닙니다). 결정 기록, 승인, 정책 버전, 실행
기록은 지우지 않습니다.

기간은 워크스페이스 정책의 일부라서 관리자만 정할 수 있고, 정할 때마다 새 정책 버전이 생깁니다. 지우는
일은 누군가 따로 실행하는 단계입니다. 조직 관리 화면의 **보관 기간** 카드가 기간이 지난 기록 수를
보여 주고 확인을 받은 뒤 지우며, 지울 때마다 결정 기록에 건수와 함께 `retention` 기록이 남습니다.

```bash
curl -X PUT -H "X-API-Key: <관리자 키>" -H "X-Workspace: acme" -H "content-type: application/json" \
     -d '{"periods": {"guardrail_checks": 365, "communications": 180}}' localhost:8000/retention
curl -X POST -H "X-API-Key: <관리자 키>" -H "X-Workspace: acme" localhost:8000/retention/apply              # 세기만 함
curl -X POST -H "X-API-Key: <관리자 키>" -H "X-Workspace: acme" "localhost:8000/retention/apply?dry_run=false"
ma-pmo retention show --all
ma-pmo retention apply --all          # 세기만 함
ma-pmo retention apply --all --yes    # 실제로 지움, 예: 매일 밤 cron
```

`GET /workspaces`는 호출자가 들어갈 수 있는 워크스페이스와 각 워크스페이스에서의 역할을 돌려줍니다.
인증은 필요하지만 `X-Workspace`는 필요 없습니다. `GET /portfolios`는 요청한 워크스페이스의
포트폴리오 목록입니다. 대시보드는 두 API로 화면 위쪽의 워크스페이스·포트폴리오 선택 상자를 채우고,
고른 워크스페이스를 `X-Workspace`로 보냅니다.

## OIDC 로그인

`MA_PMO_AUTH_MODE=oidc`이면 사람들이 조직의 ID 공급자에서 대시보드에 로그인하고, 그곳의 그룹이 역할을
정합니다. 먼저 추가 패키지를 설치하세요: `pip install 'ma-pmo[oidc]'` (Docker 이미지에는 들어 있습니다).

```bash
MA_PMO_AUTH_MODE=oidc
MA_PMO_OIDC_ISSUER=https://sso.example.com/realms/pmo      # 공급자의 issuer URL
MA_PMO_OIDC_AUDIENCE=ma-pmo-dashboard                       # 대시보드의 client id
MA_PMO_OIDC_ROLE_MAP=pmo-admins=admin,pmo-staff=viewer+operator,acme-approvers=acme/approver
# MA_PMO_OIDC_GROUPS_CLAIM=groups        # 점 경로도 됩니다: realm_access.roles
# MA_PMO_OIDC_SUBJECT_CLAIM=email        # 기록과 멤버십에서 사람을 가리키는 값
# MA_PMO_OIDC_SCOPE=openid email profile
```

동작 방식:

- **대시보드**는 `GET /auth/config`(공개, 비밀 없음)에서 issuer와 client id를 읽고 **로그인** 카드를
  보여 줍니다. 공개 클라이언트로 PKCE를 쓰는 authorization code 흐름이라 대시보드에 client secret이
  없습니다. ID 토큰은 그 탭의 `sessionStorage`에만 두고 `Authorization: Bearer`로 보냅니다. 토큰이
  만료되면 공급자가 준 refresh 토큰을 쓰고, 없으면 다시 로그인하게 합니다.
- **API**는 모든 토큰을 직접 확인합니다. issuer가 공개한 키 묶음의 키로 서명됐는지(RS*, PS*, ES*,
  EdDSA만, HS*나 `none`은 거부), `iss`가 issuer와 같은지, `aud`에 client id가 있는지, 만료되지
  않았는지(시계 오차 60초 허용). 토큰이 새 키를 가리키면 키 묶음을 다시 읽으므로 키를 바꿔도 재시작이
  필요 없습니다. 잘못된 토큰이나 연결되지 않는 공급자는 `401`이고, `500`은 나지 않습니다.
- **역할**은 `MA_PMO_OIDC_ROLE_MAP`에서 옵니다. `group=role+role` 형식이고, 한 워크스페이스에만 줄
  때는 `workspace/role`로 씁니다. API 키와 똑같습니다. Keycloak의 전체 그룹 경로(`/pmo-admins`)도
  이름만 쓴 것과 같게 맞춥니다. 맵에 없는 그룹은 아무 역할도 주지 않습니다. `ma-pmo workspace grant
  acme ana@example.com approver`로 저장한 멤버십은 그 위에 더해집니다. 어디에도 역할이 없는 사람은
  "로그인은 됐지만 권한 없음" 카드를 보고 로그아웃할 수 있습니다.
- **기록**은 subject 클레임(기본 `email`)으로 사람을 남깁니다. 승인, 결정, 감사 기록에는 로그인한
  사람이 남고, 요청 본문에 적은 이름은 쓰지 않습니다.

공급자에 대시보드를 공개 클라이언트(secret 없음)로 등록하세요. redirect URI는
`https://<대시보드>/auth/callback`, web origin은 `https://<대시보드>`, PKCE는 S256, 로그아웃 뒤 돌아올
URI는 `https://<대시보드>/`입니다. 공급자가 ID 토큰에 그룹을 넣게 하세요. Keycloak에서는 클라이언트에
*Group Membership* 매퍼를 추가하고 *Full group path*는 끄고 *Add to ID token*은 켭니다. ID 토큰에
그룹을 넣지 않는 공급자(예: Google)도 쓸 수 있습니다. 그때는 역할 맵에 자리만 채우는 그룹을 두고,
사람마다 `ma-pmo workspace grant`로 권한을 줍니다.

2026-12-14에 한 컴퓨터에서 공급자 두 곳과 이 변경의 API, 대시보드로 시험했습니다:

| | Keycloak 24.0.5 | node `oidc-provider` 8.8.1 |
|---|---|---|
| ID 토큰 알고리즘 | RS256 | ES256 |
| 로그인, 보던 화면으로 돌아오기, 공급자에서 로그아웃 | 통과 | 통과 |
| `pmo-staff` + `acme-approvers`: 모든 곳에서 viewer+operator, `acme`에서만 approver, `default`에서 승인은 거부(403) | 통과 | 통과 |
| `pmo-admins`: admin, 승인 기록에는 본문에 적은 이름이 아니라 로그인한 이메일 | (안 함) | 통과 |
| 맵에 있는 그룹 없음: 어느 워크스페이스에도 권한 없음, 로그아웃이 있는 "권한 없음" 카드 | 통과 | (안 함) |
| 서명을 바꾼 토큰 거부(401) | (단위 테스트) | 통과 |

단위 테스트(`tests/test_oidc.py`)는 여기에 더해 다른 audience나 issuer, 만료됐거나 `exp`가 없는 토큰,
위조한 서명, HS256 토큰, 키 교체, 연결되지 않는 공급자를 확인합니다.

## 직접 만든 인증기

```python
# my_company/auth.py
from ma_pmo.api.auth import Principal

class GatewayAuth:
    """API 앞의 인증 프록시가 넣어 준 사용자 헤더를 신뢰합니다."""

    def authenticate(self, request):
        user = request.headers.get("x-forwarded-user")
        if not user:
            return None
        roles = {"viewer", "approver"} if user.endswith("@pmo.example.com") else {"viewer"}
        return Principal(user, frozenset(roles))

def factory(settings):
    return GatewayAuth()
```

```bash
MA_PMO_AUTH_MODE=custom
MA_PMO_AUTHENTICATOR=my_company.auth:factory
```

전달된 헤더는 API가 *오직* 그 프록시를 통해서만 접근 가능할 때만 신뢰하세요.

`Principal(subject, roles)`의 역할은 모든 워크스페이스에 적용됩니다. 한 워크스페이스에서만 줄 역할은
`memberships={"acme": frozenset({"approver"})}`로 넘기세요. `subject`의 데이터베이스 멤버십이 그 위에
더해집니다. 역할이 하나도 없는 주체는 접근할 수 없습니다.

## 코드 위치

- `ma_pmo/api/auth.py` — `AuthMiddleware`, `required_role()`(경로별 정책), `Principal`,
  `ApiKeyAuthenticator`, `build_authenticator()`.
- 핸들러에서 호출자가 필요하면 `principal: CurrentPrincipal`로 받습니다.
- 테스트: `tests/test_auth.py`.
