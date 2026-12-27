# 여러 팀이 MA-PMO 함께 쓰기

**[English](MULTI-TEAM.md) | 한국어**

MA-PMO 하나를 설치해 여러 팀, 부서, 고객사가 함께 쓸 수 있습니다. 각자 **워크스페이스**를 하나씩 받습니다.
워크스페이스마다 프로젝트, 승인, 결정 기록, 예산, 정책, 감사 기록이 따로 있고, API가 서로를 갈라 놓으며
Postgres에서는 데이터베이스도 한 번 더 갈라 놓습니다. 이 문서는 조직이 보통 설정하는 순서대로 조각을
모아 둡니다. 자세한 내용은 단계마다 연결한 문서에 있습니다.

| 단계 | 할 일 | 자세히 |
|---|---|---|
| 1 | Postgres에서, 일반 데이터베이스 역할로 실행 | [deploy/README.ko.md](../deploy/README.ko.md#postgres-역할) |
| 2 | 조직의 ID 공급자로 로그인 | [AUTH.ko.md](AUTH.ko.md#oidc-로그인) |
| 3 | 팀마다 워크스페이스를 만들고 역할 주기 | [AUTH.ko.md](AUTH.ko.md#조직-관리-화면) |
| 4 | 워크스페이스마다 예산과 정책 정하기 | [COSTS.ko.md](COSTS.ko.md#예산), [GUARDRAILS.ko.md](GUARDRAILS.ko.md#정책) |
| 5 | 워크스페이스별 사용량 보기, 보관 기간 정하기 | [AUTH.ko.md](AUTH.ko.md#사용량과-비용) |
| 6 | 감사: 증거 묶음, 결정 기록 | [GUARDRAILS.ko.md](GUARDRAILS.ko.md#증거-묶음) |
| 7 | 운영 방식에 맞는 라이선스 확인 | [COMMERCIAL_LICENSE.md](../COMMERCIAL_LICENSE.md#상업용-라이선스-한국어) |

## 1. 데이터베이스와 배포

두 팀 이상이 함께 쓰기 시작하면 기본 SQLite 파일 대신 Postgres를 쓰세요.

- 행 수준 보안(마이그레이션 `0007`)이 워크스페이스를 갈라 놓는 두 번째 장치입니다. API가 슈퍼유저나
  `BYPASSRLS` 역할이 아니라 **데이터베이스를 소유한 일반 역할**로 접속할 때만 작동합니다. Compose 파일과
  `deploy/k8s/20-postgres.yaml`이 이렇게 설정합니다.
  `SELECT rolsuper FROM pg_roles WHERE rolname = current_user`로 확인하세요(`f`여야 합니다).
- Postgres에서는 API 레플리카를 여러 개 돌릴 수 있습니다. 체크포인트가 데이터베이스에 있고, 리스가 실행
  하나를 프로세스 하나에 줍니다. SQLite라면 하나만 돌리세요.
- 업그레이드: 백업하고, 새 버전을 설치하고, 레플리카를 배포하기 전에 `ma-pmo db upgrade`를 한 번 실행합니다.

```bash
DB_URL=postgresql+psycopg://mapmo:<비밀번호>@postgres:5432/mapmo docker compose --profile postgres up
```

## 2. 로그인과 역할

`MA_PMO_AUTH_MODE=oidc`로 두면 사람들이 조직의 ID 공급자(Keycloak, Entra ID, Okta, Google 같은 OpenID
Connect 공급자)로 대시보드에 로그인합니다. 공급자의 그룹을 역할에 연결하는데, 모든 워크스페이스에 줄 수도
있고 한 워크스페이스에만 줄 수도 있습니다.

```bash
MA_PMO_AUTH_MODE=oidc
MA_PMO_OIDC_ISSUER=https://idp.example.com/realms/pmo
MA_PMO_OIDC_AUDIENCE=ma-pmo
MA_PMO_OIDC_ROLE_MAP="pmo-admins=admin,finance=acme/viewer+beta/viewer,acme-leads=acme/approver"
```

역할은 `viewer`, `operator`, `approver`, `admin`입니다. 누가 무엇을 할 수 있는지:

| 누구 | 받는 방법 | 할 수 있는 일 |
|---|---|---|
| 조직 관리자 | 워크스페이스 없는 `admin`(`pmo-admins=admin`) | 모든 워크스페이스에서 모든 일, 워크스페이스 만들기, 전체 사용량 보기 |
| 워크스페이스 관리자 | `acme/admin`, 또는 저장된 멤버십 | 그 워크스페이스의 멤버, 예산, 정책, 보관 기간 |
| 승인자 | `acme/approver` | 그 워크스페이스에서 승인과 반려 |
| 열람자 | `acme/viewer` | 그 워크스페이스 보기 |

워크스페이스 없는 역할은 모든 워크스페이스를 맡겨도 되는 사람과 시스템에만 주세요. `oidc` 모드에서 API는
공급자가 준 토큰만 받고 API 키는 받지 않습니다. 로봇이나 CI 작업이 키로도 API를 써야 한다면 둘 다 받는
[직접 만든 인증기](AUTH.ko.md#직접-만든-인증기)를 쓰세요. 아래 `curl` 예시는 API 키를 씁니다. OIDC라면
대신 `Authorization: Bearer <ID 토큰>`을 보내세요.

## 3. 워크스페이스와 멤버

팀이나 고객사마다 워크스페이스를 하나씩 만듭니다. **관리 → 조직 관리**에서 해도 되고 명령줄에서 해도
됩니다. 여기 저장한 멤버는 로그인이 주는 역할에 더해지고, 부여와 회수는 모두 그 워크스페이스의 결정 기록에
`membership` 기록으로 남습니다.

```bash
ma-pmo workspace create acme --name "Acme"
ma-pmo workspace grant acme ana@example.com approver
ma-pmo workspace members acme
```

워크스페이스에 역할이 없는 사람은 없는 워크스페이스와 똑같은 404를 받습니다. 그래서 팀끼리 서로의
워크스페이스 이름도 알 수 없습니다. 워크스페이스 관리자는 자기 `admin` 역할을 스스로 지울 수 없어서,
마지막 관리자를 실수로 잃지 않습니다.

## 4. 워크스페이스별 예산과 정책

워크스페이스마다 월 예산과 실행당 예산(경고선과 상한, USD)이 따로 있고, 버전이 매겨지는 정책(가드레일 모드,
허용 범위, 정지 스위치, 보관 기간)도 따로 있습니다. 상한을 넘으면 LLM 호출을 멈추고 에이전트는 결정론적
대체 로직으로 계속 일합니다. 그래서 한 팀이 예산을 넘겨도 그 팀의 일이 멈추지 않고, 다른 팀의 예산에도
영향이 없습니다.

```bash
MA_PMO_WORKSPACE=acme ma-pmo budget set month --warn 40 --limit 50
MA_PMO_WORKSPACE=acme ma-pmo budget show
```

정책은 정책 화면(먼저 그 워크스페이스로 바꾸기)에서 고치거나, `X-Workspace: acme`를 붙여 `PUT /policy`로
고칩니다. 고칠 때마다 누가 고쳤는지와 함께 새 버전이 생깁니다.

## 5. 사용량, 비용 배분, 보관 기간

조직 관리 화면의 **사용량과 비용** 카드는 워크스페이스마다 월별 실행, LLM 호출, 토큰, 비용을 보여 줍니다.
CSV는 워크스페이스와 월마다 한 줄이라 부서별 비용 배분에 바로 씁니다.

```bash
curl -H "X-API-Key: <관리자 키>" "localhost:8000/org/usage?months=12&format=csv" > usage.csv
```

워크스페이스마다 가드레일 기록, 알림 기록, 비용 장부를 얼마나 보관할지도 정할 수 있습니다(최소 180일,
기본값은 아무것도 지우지 않음). 지우기는 따로 실행하는 단계입니다. 예를 들어 매일 밤 작업으로:

```bash
ma-pmo retention apply --all --yes
```

## 6. 감사

증거 묶음은 워크스페이스와 기간마다 적용 중인 정책과 그 버전들, 가드레일 결과, 허용 범위 예외, 승인과
그 이유, 실행마다 한 줄을 모으고 NIST AI RMF, ISO/IEC 42001, EU AI Act에 연결합니다. 결정 기록에는 모든
게이트, 승인, 멤버십, 예산, 정책, 보관 기간 변경이 누가 했는지와 함께 남습니다.

```bash
MA_PMO_WORKSPACE=acme ma-pmo evidence --since 2026-11-01 --format md --out acme-pack.md
```

## 7. 라이선스

MA-PMO는 [AGPL-3.0-or-later](../LICENSE)와 별도의 상업용 라이선스로 제공됩니다. 여러 팀에 어떻게
운영하느냐에 따라 맞는 쪽이 달라집니다. 아래는 요약입니다. 실제 조건은 [LICENSE](../LICENSE) 원문과
[COMMERCIAL_LICENSE.md](../COMMERCIAL_LICENSE.md#상업용-라이선스-한국어)를 따르며, 이 문서도 그 문서도
법률 자문이 아닙니다.

| 운영 방식 | 보통 |
|---|---|
| 우리 조직의 팀들에게, 수정 없이 | AGPL, 무료 |
| 우리 조직의 팀들에게, 수정해서 | AGPL, 무료. 수정본을 네트워크로 쓰는 사람이 그 소스를 받을 수 있어야 함(`MA_PMO_SOURCE_URL`을 설정하면 대시보드와 API 문서가 그 주소로 연결) |
| 외부 고객에게, 수정사항·커넥터·연동 코드를 비공개로 두고 | 상업용 라이선스 |
| 호스팅 서비스로, 또는 소스 비공개 제품에 넣어서 | 상업용 라이선스 |
| 계약으로 보증, 면책, 기술지원이 필요할 때 | 상업용 라이선스 |

어느 경우인지 잘 모르겠다면 [COMMERCIAL_LICENSE.md](../COMMERCIAL_LICENSE.md#상업용-라이선스-한국어)에서
문의 방법을 보세요.
