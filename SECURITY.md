# Security Policy

**English | [한국어](#보안-정책-한국어)**

## Supported versions

| Version | Security fixes |
|---|---|
| latest 1.x minor release | yes |
| earlier 1.x minor releases | no: upgrade within 1.x, which keeps the API, commands and configuration ([docs/STABILITY.md](docs/STABILITY.md)) |
| 0.x | no |

Longer support for an earlier release is available under a [commercial license](COMMERCIAL_LICENSE.md).

## Reporting a vulnerability

If you find a security vulnerability, **do not open a public issue**. Report it privately:

- Use GitHub [Private vulnerability reporting](../../security/advisories/new) (must be enabled in the repository settings).
- If that isn't available, email: **[mjinttt@gmail.com](mailto:mjinttt@gmail.com)**

Including the following speeds up the response:

- Type of vulnerability (e.g. auth bypass, injection, secret exposure) and its impact
- Reproduction steps (minimal repro if possible)
- Affected files / endpoints

## Response process

1. Acknowledge receipt (target: within a few business days)
2. Verify the issue and assess severity
3. Develop a patch and coordinate disclosure timing with the reporter
4. Release the patch and publish a GitHub Security Advisory if needed

## Known caveats

- `.env` may contain secrets such as `ANTHROPIC_API_KEY`. **Never commit it** (already in `.gitignore`).
- API authentication is **off by default** for local development. Turn it on (`MA_PMO_AUTH_MODE=api_key` or `custom`, see [docs/AUTH.md](docs/AUTH.md)) before the API is reachable by anyone else; otherwise anyone who can reach it can resolve approvals.
- Default credentials in `docker-compose.yml` / `deploy/k8s/` (e.g. `mapmo/mapmo`) are local-development examples only and must be changed in production.

---

## 보안 정책 (한국어)

### 지원 버전

| 버전 | 보안 수정 |
|---|---|
| 가장 최근의 1.x 마이너 릴리스 | 예 |
| 이전 1.x 마이너 릴리스 | 아니요. 1.x 안의 업그레이드는 API, 명령, 설정을 지킵니다([docs/STABILITY.ko.md](docs/STABILITY.ko.md)) |
| 0.x | 아니요 |

이전 릴리스를 더 오래 지원받으려면 [상용 라이선스](COMMERCIAL_LICENSE.md#상업용-라이선스-한국어)를 보세요.

### 취약점 신고

보안 취약점을 발견하신 경우 **공개 이슈로 등록하지 말고** 비공개로 신고해주세요.

- GitHub의 [Private vulnerability reporting](../../security/advisories/new) 기능 사용 (저장소 Settings에서 활성화 필요)
- 사용할 수 없다면 이메일: **[mjinttt@gmail.com](mailto:mjinttt@gmail.com)**

취약점 종류와 영향 범위, 재현 절차, 영향을 받는 파일/엔드포인트를 포함해주시면 대응이 빨라집니다.

### 대응 절차

1. 접수 확인 회신 (영업일 기준 며칠 내 목표)
2. 문제 검증 및 심각도 평가
3. 패치 개발 및 신고자와 공개 시점 조율
4. 패치 릴리스 후 필요 시 GitHub Security Advisory 공개

### 알려진 주의사항

- `.env`에는 `ANTHROPIC_API_KEY` 등 시크릿이 들어갈 수 있으니 **절대 커밋하지 마세요** (`.gitignore`에 포함됨).
- API 인증은 로컬 개발을 위해 **기본으로 꺼져** 있습니다. 다른 사람이 API에 접근할 수 있게 되기 전에 켜세요(`MA_PMO_AUTH_MODE=api_key` 또는 `custom`, [docs/AUTH.ko.md](docs/AUTH.ko.md) 참고). 끈 상태에서는 접근 가능한 누구나 승인을 처리할 수 있습니다.
- `docker-compose.yml`/`deploy/k8s/`의 기본 계정정보(`mapmo/mapmo` 등)는 로컬 개발용 예시이며, 운영 환경에서는 반드시 교체해야 합니다.
