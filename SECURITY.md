# Security policy & maintenance SOP

This site is internal-only, but it still warrants the same care as any production system. This document describes how to keep it patched, what to do when a vulnerability shows up, and how to respond to a suspected compromise.

## Built-in protections (already enabled)

| Threat | Mitigation in this project |
| --- | --- |
| Brute-forcing the login | `django-axes` locks an account/IP after **5 failed logins** for **1 hour** |
| Weak passwords | Minimum **12 characters**, can't be too similar to your name/email, can't be all numeric, can't be in the common-passwords list |
| Session hijack | Session cookie is `HttpOnly`, `SameSite=Lax`, `Secure` in production, and times out after **8 hours** locally / **4 hours** in production |
| CSRF | Django's CSRF middleware on every POST. CSRF cookie is `Secure` + `SameSite=Lax` in production |
| Clickjacking | `X-Frame-Options: DENY` |
| MIME sniffing | `X-Content-Type-Options: nosniff` |
| Mixed-content | `SECURE_SSL_REDIRECT` + HSTS (30 days, preload) in production |
| Cross-site script injection | Strict Content-Security-Policy in production (only same-origin scripts + jsdelivr for Chart.js) |
| Cross-origin info leak | `Cross-Origin-Opener-Policy: same-origin`, `Referrer-Policy: same-origin` |
| Unwanted browser features | `Permissions-Policy` disables geolocation/mic/camera/payment/etc. |
| Anonymous browsing | `LoginRequiredMiddleware` — every page requires authentication |
| Unauthorized uploads | Uploads only happen through `/admin/`, which requires login *and* the upload permissions Wagtail grants by default to **Editors** and **Moderators** |
| Untrusted file types | `WAGTAILDOCS_EXTENSIONS` allow-list (pdf, docx, pptx, xlsx, csv, zip, txt) |

The Wagtail admin sidebar's **Analytics** page surfaces a "Security — sign-in activity" section that shows successful logins, failed attempts, and account lockouts with IP and location.

## Recommended next-step hardening

These are not enabled by default to keep the initial setup simple. Each one is worth turning on once the site is in production:

### 1. Two-factor authentication on the admin

```bash
pip install wagtail-2fa
```

Edit `lsc_resources/settings/base.py`:

```python
INSTALLED_APPS += ["django_otp", "django_otp.plugins.otp_totp", "wagtail_2fa"]
MIDDLEWARE += ["django_otp.middleware.OTPMiddleware", "wagtail_2fa.middleware.VerifyUserMiddleware"]
WAGTAIL_2FA_REQUIRED = True
```

Then run `python manage.py migrate`. On the next admin login, every user gets a one-time QR-code setup screen.

### 2. Restrict the site to your VPN or office IP

If your team uses a VPN or has a fixed office IP range, put the site behind it. In `production.py`:

```python
ALLOWED_IPS = ["198.51.100.0/24", "203.0.113.5"]
MIDDLEWARE = ["lsc_resources.middleware.IPAllowlistMiddleware"] + MIDDLEWARE
```

(You'd write a tiny middleware that rejects requests outside the list with 403.)

### 3. Forward auth events to a SIEM

The `security` and `axes` Python loggers already write structured events to stdout. In AWS, configure CloudWatch Logs to route those streams to an alerting destination — e.g., page someone if more than 20 lockouts happen in 10 minutes.

## Keeping dependencies up to date

### Automatic (recommended)

This repo ships with `.github/dependabot.yml` and `.github/workflows/security.yml`. Once the project is pushed to GitHub, both activate automatically:

- **Dependabot** opens a PR every Monday morning for any dependency that has a new release. Patch + minor bumps are bundled into one PR; major bumps each get their own. **Security updates open within hours of CVE disclosure.**
- **Weekly pip-audit** runs every Monday at 14:00 UTC and fails the build if any installed dependency has a known vulnerability. On scheduled runs (not PRs), a failure files (or comments on) a "Security: pip-audit vulnerabilities detected" GitHub issue.

When Dependabot opens a PR, the workflow you should follow:

1. Read the changelog linked in the PR description.
2. Skim the diff (it's auto-generated; usually just version-string changes).
3. If the test suite passes, **merge the PR**.
4. Pull main locally and run `python manage.py migrate` if the changelog mentions migrations.
5. Restart your production container.

For low-risk patch + minor bumps, you can configure Dependabot to auto-merge after CI passes — not enabled here by default.

### Manual

When you want to check on demand, run:

```bash
./scripts/check_security.sh
```

This runs `pip-audit` against your installed packages and lists every package that has a newer release.

### How often to update

| Type | Cadence |
| --- | --- |
| Wagtail security release | Within **48 hours** of disclosure. Subscribe to the [Wagtail security mailing list](https://groups.google.com/g/wagtail-security). |
| Django security release | Within **48 hours**. The [Django security archive](https://www.djangoproject.com/weblog/categories/security/) is the source of truth. |
| Patch / minor versions of any dependency | **Weekly** (auto, via Dependabot). |
| Major version bumps | Read the changelog, schedule the upgrade, test against staging if you have one. **Quarterly** is a reasonable cadence. |
| Python interpreter | Track the latest stable Python branch supported by Wagtail. Right now: 3.11 or 3.12. |

### What to do when pip-audit reports a CVE

1. Read the advisory (linked from the report).
2. If a fixed version exists, bump `requirements.txt` and merge.
3. If no fix is available yet, evaluate whether the affected code path is actually used. The Wagtail security team is fast — usually a fix is out in 24–72h.
4. Subscribe to the package's release notes or GitHub releases.

## Incident response

If you suspect unauthorized access:

1. **Contain** — go to `/admin/` → **Settings → Users**, and **deactivate** any user account that looks suspicious (don't delete; you'll want the audit trail). Reset every other admin's password from the same screen.
2. **Investigate** — open `/admin/analytics/`. The **Security — sign-in activity** panel shows successful and failed logins by user, IP, and location. Anything from a country you don't expect, or from an IP that's also been failing, is a red flag.
3. **Rotate secrets** — rotate `DJANGO_SECRET_KEY` (forces all sessions to log out) and any AWS access keys.
4. **Preserve evidence** — export the `analytics_authevent` and `analytics_mediaevent` tables (`python manage.py dumpdata analytics > incident.json`).
5. **Notify** — let your team and, depending on the data exposed, your IT/security/legal contacts know.

## Reporting a vulnerability in this project

If you find a security issue in the project itself (rather than an upstream dependency), please open a private GitHub Security Advisory rather than a public issue. The maintainer will respond within five business days.
