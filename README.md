# LSC Learning Resources — Wagtail site

A small, internal-only Wagtail CMS site for hosting your team's learning resources (PDFs, photos, videos) categorized by grade level, subject, type, and duration. Modeled loosely on JPL's edu resources page, but kept minimal.

This README is written for someone who has never installed a Python project before. Follow it top to bottom and you will end up with the site running on your Mac at <http://127.0.0.1:8000/>.

---

## 0. What you'll have when you're done

A complete, internal-only learning resources website. Specifically:

**The library**
- A login page — every page on the site requires a session. There is no public surface area.
- A home page with grade-level cards: **K–2, 3–5, 6–8, 9–12, Higher Education** (matches JPL's structure).
- A `/resources/` catalog with filters by grade level, subject, resource type (lesson plan / activity / slide deck / video / worksheet / reading / assessment), duration, free-form tags, and keyword search.
- Resource pages that hold rich text, embedded YouTube/Vimeo videos, uploaded videos, inline images, inline documents, and a separate "Attached files" list for PDFs and other downloads.

**Admin tools**
- The Wagtail admin at `/admin/` for adding resources, uploading files, and managing user accounts.
- A **Settings → Branding** panel where any superuser can change the site name, upload a logo and favicon, pick a theme preset (Minimal / Warm / Forest / Dark), set a custom accent color, and edit the footer text — all without touching code.

**Usage analytics**
- A dashboard at `/admin/analytics/` showing uploads, downloads, page views, unique users, daily activity charts, top resources, top contributors, top consumers, and a country / city breakdown derived from IP addresses.
- An auth audit panel logging every login, logout, failed login attempt, and account lockout with user, IP, and location.

**Security**
- Account lockout after 5 failed logins (1 hour cooldown).
- 12-character minimum password with similarity / common-password / numeric checks.
- Session timeouts (8 hours dev, 4 hours production).
- Production-only HTTPS enforcement, HSTS, secure cookies, strict Content-Security-Policy, Permissions-Policy, and other modern security headers.
- Dependabot + a weekly `pip-audit` GitHub Actions workflow that opens an issue if a CVE shows up in any dependency.

**Mobile + sharing**
- Fully responsive — header collapses to a hamburger on phones, layouts reflow, touch targets are sized properly.
- A **Share** button on every resource page that opens the OS share sheet (AirDrop / Messages / Mail / WhatsApp / Slack / Teams) on supported devices, with a Copy-link / Email / X / LinkedIn / Facebook / WhatsApp dropdown as a fallback.

---

## 1. Install the tools you need (one-time setup)

Open the **Terminal** app (⌘+Space, type "Terminal", press Enter).

### 1a. Install Homebrew (if you don't already have it)

Paste this line into Terminal and press Enter:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

It will ask for your Mac password. Type it (you won't see the cursor move — that's normal) and press Enter.

When it finishes, it will tell you to run two extra commands to "add Homebrew to your PATH". Copy and paste those exact two commands and run them.

Verify:

```bash
brew --version
```

You should see something like `Homebrew 4.x.x`.

### 1b. Install Python

```bash
brew install python@3.12
```

Verify:

```bash
python3 --version
```

You should see `Python 3.12.x`.

---

## 2. Open the project folder in Terminal

```bash
cd "/Users/mishaelsedas/Documents/LSC Learning Resources/Learning Resources Website/lsc_resources"
```

(That's a copy-paste command — the quotes matter because the path has spaces in it.)

You can double-check you're in the right place by running `ls`. You should see `manage.py`, `requirements.txt`, and folders called `home`, `resources`, etc.

---

## 3. Create a "virtual environment" for the project

A virtual environment is just a private folder where this project's Python libraries live, so they don't conflict with anything else on your Mac.

```bash
python3 -m venv venv
source venv/bin/activate
```

After the second command your prompt should now start with `(venv)` — that means the environment is active. **You'll need to run `source venv/bin/activate` again any time you open a fresh Terminal window.**

---

## 4. Install the project's libraries

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This downloads Wagtail, Django, and the other libraries the project needs. It takes a minute or two.

---

## 5. Set up the database

Wagtail stores everything (pages, users, uploaded files' metadata) in a database. For local development we use SQLite, which is just a file called `db.sqlite3`.

```bash
python manage.py makemigrations
python manage.py migrate
```

You'll see a long list of `Applying ...` lines. That's good.

---

## 6. Create your admin account

```bash
python manage.py createsuperuser
```

It will ask for:

- **Username** — what you'll log in with (e.g., `misha`)
- **Email address** — your work email
- **Password** — pick a strong one. It must be **at least 12 characters**, not too similar to your username/email, not all numeric, and not on the common-passwords list. You won't see the cursor move while typing — that's normal.

---

## 7. Bootstrap the home page and starter categories

This single command seeds the grade levels (K–2, 3–5, 6–8, 9–12, Higher Education), creates a starter set of subjects, resource types, and durations, and replaces Wagtail's default placeholder homepage with the LSC home page.

```bash
python manage.py bootstrap_site
```

You only run this once.

---

## 8. Start the site

```bash
python manage.py runserver
```

Open your browser to **<http://127.0.0.1:8000/>** — you should be redirected to a login page. Log in with the account you created in step 6, and you'll land on the home page.

To stop the server: switch back to Terminal and press **Ctrl+C**.

---

## 9. Daily use — what does what

| URL | What it's for |
| --- | --- |
| `/` | The public-facing site (still requires login) |
| `/resources/` | The browsable catalog with filters |
| `/admin/` | Wagtail admin — where you upload files, create resources, manage users |
| `/admin/analytics/` | Usage dashboard (uploads, downloads, views, locations, sign-in audit) |
| `/admin/` → Settings → Branding | Site name, logo, favicon, theme, accent color, footer |
| `/admin/login/` | The login screen (where unauthenticated users land) |
| `/django-admin/` | Low-level Django admin (rarely needed) |

### Adding a resource

1. Go to `/admin/`.
2. In the left sidebar, click **Pages → LSC Learning Resources → Resources**.
3. Click **+ Add child page → Resource page**.
4. Fill in the title, intro, cover image, grade levels, subject, type, duration, and tags.
5. In the **body**, you can add rich text, images, embedded YouTube/Vimeo videos, uploaded videos, and inline documents.
6. At the bottom, in **Attached files**, click **+ Add documents** to attach PDFs or other files.
7. Click **Publish** in the bottom-right.

### Tracking usage (analytics)

Once people start using the site, click **Analytics** in the Wagtail admin sidebar (or visit `/admin/analytics/`). You'll see:

- **Top-line counts** — uploads, downloads (PDFs), resource page views, unique signed-in users, and unique IPs over a selectable window (7 / 30 / 90 / 365 days, or all-time).
- **Daily activity chart** — line graph of uploads / downloads / views by day.
- **Most popular resources** — by views + downloads combined.
- **Top contributors** — who's uploading the most.
- **Most active users** — who's downloading and viewing the most.
- **Geographic breakdown** — country and city, derived from IP addresses via a free lookup service (ip-api.com). Internal-network IPs are labeled "Internal network".
- **Recent activity feed** — last 25 events with user, resource, and location.

Locations resolve in batches. If you see a yellow banner saying "N IPs not yet resolved," click **Resolve locations** to look them up (takes about 30 seconds for 40 IPs). For a hands-off setup, schedule the management command instead:

```bash
python manage.py resolve_ip_locations --limit 200
```

#### What gets tracked

| Action | What it captures |
| --- | --- |
| **Upload** | Logged automatically when someone adds a Document, Image, or uploaded video to the library — captures user, time, IP. |
| **Download** | Logged when someone fetches a PDF (or any file added through Documents). Captures user, time, IP, user agent. |
| **View** | Logged when someone opens an individual resource page. Used as a proxy for image/video consumption since those are served as direct file URLs from storage. |

No tracking pixels, cookies, or third-party services run in users' browsers — everything is server-side.

### Phones and tablets

The site is fully responsive — same URL works in any browser, any screen size:

- The header collapses to a hamburger menu under 768 pixels of width.
- Hero, grid, and meta-grid layouts adapt down to a single column on phones.
- Touch targets (links, filters, buttons) are sized at least 44×44 px.
- The Wagtail userbar (the small floating overlay editors see) is hidden on phones so it doesn't get in the way of the share button.
- Apple-touch-icon, theme-color, and mobile-web-app meta tags are set, so when someone "Adds to Home Screen" on iOS or Android the icon is your favicon and the standalone view looks tidy.

### Sharing a resource

Every resource page has a **Share** button next to the title. The behavior depends on the device:

| Device | What happens when you tap Share |
| --- | --- |
| **Phone or tablet** with a modern browser (iOS Safari, Chrome on Android, etc.) | The OS share sheet opens immediately — pick from AirDrop, Messages, Mail, WhatsApp, Slack, Teams, or any installed app you're signed into. This uses the [Web Share API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Share_API). |
| **Desktop browser** that doesn't support the Web Share API | A small dropdown opens with: Copy link, Email, X / Twitter, LinkedIn, Facebook, WhatsApp. |
| **Desktop Chrome/Edge** (which now do support Web Share) | Same as mobile — the OS share sheet opens. |

Copy link uses the Clipboard API and shows a "Link copied" confirmation toast.

Note that even though the share targets include public networks (Twitter, etc.), the destination page still requires login — outsiders following the link will see the sign-in screen, not the resource. The share buttons are most useful for sharing the URL with teammates over email, Slack, Teams, or AirDrop.

### Branding the site (logo, theme, name)

Go to **Settings (gear icon) → Branding** in the Wagtail admin. You can change:

| Field | What it does |
| --- | --- |
| **Site name** | Shown in browser tabs and as fallback when no logo is uploaded |
| **Tagline** | Subheading on the home-page hero |
| **Logo** | Replaces the text logo in the header. SVG or transparent PNG, ~200×40 pixels |
| **Favicon** | Browser-tab icon. Square 256×256 PNG works best |
| **Theme preset** | Coordinated color palette — Minimal, Warm, Forest, or Dark |
| **Accent color** | Optional hex code (e.g. `#1f6feb`) to override the preset's accent |
| **Footer text** | Plain text shown at the bottom of every page |

Changes take effect on the next page load — no restart required. The chosen theme is applied as CSS custom properties on every page, so it cascades through the whole site.

### Inviting teammates

Go to `/admin/` → **Settings (gear icon) → Users → Add a user**.

Pick the **Editors** group so they can create and publish resources but can't change site-wide settings.

---

## 10. Troubleshooting

**"command not found: brew"** — the PATH commands in step 1a weren't run. Re-read what `brew install` printed and run the two `eval ...` commands.

**"command not found: python3"** — re-open Terminal after installing Python 3.12, or run `brew link python@3.12`.

**"ModuleNotFoundError: No module named 'wagtail'"** (or `axes`, `csp`, etc.) — your virtualenv isn't activated. Run `source venv/bin/activate` (you should see `(venv)` in the prompt) and try again.

**Server won't start, says "address already in use"** — another `runserver` is still running. Either close that Terminal or run on a different port: `python manage.py runserver 8001`.

**"DisallowedHost"** — you tried to load the site from a domain that isn't `127.0.0.1` or `localhost`. For local dev that shouldn't happen; if it does, edit `lsc_resources/settings/dev.py` and add the hostname to `ALLOWED_HOSTS`.

**"Account is locked"** when trying to log in — `django-axes` locked you out after 5 failed attempts. Either wait 1 hour or, if you're at the Terminal, clear it manually:

```bash
python manage.py axes_reset_username your-username
```

To clear all lockouts:

```bash
python manage.py axes_reset
```

**Forgot your password** — reset it from the Terminal:

```bash
python manage.py changepassword your-username
```

**"This password is too short" / "too similar" / "too common"** — minimum 12 characters, not similar to your name/email, not all numeric, not on the common-passwords list. Try a passphrase like "blue-cactus-melon-9".

**Migrations error after pulling new code** — see the **"Updating the code over time"** section below.

**Analytics dashboard says "no events"** — events are recorded as people use the site. Upload a file, open a resource page, log out and back in, then refresh `/admin/analytics/` to see them appear.

---

## 11. Security & keeping the site safe

This project ships with a defensive baseline so you don't have to remember every Django/Wagtail security knob. The full reference is in **[SECURITY.md](./SECURITY.md)** — short version:

**What's already on:**

- **Login lockout** — five failed logins lock the account/IP for an hour (`django-axes`).
- **Strong passwords** — minimum 12 characters, can't be too similar to your name, can't be all numbers, can't be a common password.
- **Session timeout** — 8 hours locally, 4 hours in production. Cookies are `HttpOnly` + `SameSite=Lax`.
- **HTTPS enforcement, HSTS, secure cookies** — turned on automatically when you run with the production settings.
- **Strict Content-Security-Policy** in production — blocks injected scripts.
- **Auth audit log** — every login, logout, failed attempt, and lockout is recorded with user, IP, and location, visible on the **Analytics → Security** dashboard.
- **Login required for the entire site** — there is no public surface area; even the home page requires a session.

**Recommended next steps** (covered in `SECURITY.md` with copy-paste settings):

1. Enable **two-factor authentication** on the admin via `wagtail-2fa`.
2. Restrict access to your **VPN or office IP range** if the team has one.
3. Forward security logs to **CloudWatch / a SIEM** in production.

### Keeping dependencies up to date

Two automation files live in `.github/` and turn on the moment this repo is pushed to GitHub:

- **`.github/dependabot.yml`** — opens a pull request every Monday morning when any dependency has a newer version. Security fixes open within hours of CVE disclosure.
- **`.github/workflows/security.yml`** — runs `pip-audit` weekly (and on every PR that touches `requirements.txt`). On scheduled runs, a failure auto-files a GitHub issue tagged `security`.

When Dependabot opens a PR:

1. Open the PR — it links to the changelog.
2. If CI passes, click **Merge**.
3. Pull main locally, run `python manage.py migrate` if the changelog mentions migrations, and restart your container.

You can also run the same checks on your laptop any time:

```bash
source venv/bin/activate
./scripts/check_security.sh
```

This runs `pip-audit`, lists outdated packages, and runs Django's built-in `check --deploy` for production-readiness warnings.

### What to do when something looks wrong

If the **Analytics → Security** panel shows unexpected failed logins, lockouts, or sign-ins from unfamiliar locations, see the "Incident response" section of `SECURITY.md`. The short version: deactivate the suspicious user, rotate `DJANGO_SECRET_KEY` (which logs everyone out), export the `analytics_authevent` table for forensics, and notify your team.

---

## 12. Putting the code on GitHub (recommended)

The auto-update tooling (Dependabot, weekly vulnerability scans) only runs once the code lives in a GitHub repo. If you're starting from scratch and have never used GitHub before, follow **[GITHUB_SETUP.md](./GITHUB_SETUP.md)** — it walks you through creating the account, pushing this project as a private repo, and cloning it on another Mac.

## 13. Updating the code over time

Whenever you (or someone else) makes changes to the project — pulling a Dependabot PR, adding a new app, editing a model — the same three commands bring your local copy up to date:

```bash
source venv/bin/activate              # 1. Activate your venv (if it isn't already)
pip install -r requirements.txt       # 2. Pick up any new/upgraded libraries
python manage.py migrate              # 3. Apply database changes
python manage.py runserver            # 4. Start the site again
```

If you also see template / CSS / JS changes and you're running with the production settings, run:

```bash
python manage.py collectstatic --noinput
```

to refresh the deployed static files.

**On a production server**, the same flow applies — `pip install`, `migrate`, `collectstatic`, then restart the gunicorn / container. The Lightsail / App Runner / Beanstalk recipes in `AWS_DEPLOYMENT.md` all describe how to trigger that restart for the platform you picked.

---

## 14. Going to production on AWS

When you're ready to put this in front of the team for real, see **[AWS_DEPLOYMENT.md](./AWS_DEPLOYMENT.md)**. Short version: the cleanest path is **AWS Lightsail Containers** (cheapest, simplest) or **Elastic Beanstalk** (more knobs to turn). Media files go in **S3** and the database goes in **RDS Postgres**.

---

## Project layout (for your reference)

```
lsc_resources/
├── manage.py                       # the command you run for everything
├── requirements.txt                # Python libraries to install
├── README.md                       # this file (install + usage guide)
├── SECURITY.md                     # security policy + maintenance SOP
├── AWS_DEPLOYMENT.md               # production deployment notes
├── .env.example                    # copy to .env and fill in real values
├── .gitignore
│
├── lsc_resources/                  # project settings package
│   ├── settings/
│   │   ├── base.py                 # settings shared by every environment
│   │   ├── dev.py                  # local development overrides
│   │   └── production.py           # AWS production overrides (CSP, S3, etc.)
│   ├── urls.py                     # URL routing
│   ├── wsgi.py                     # used by gunicorn / Beanstalk
│   └── asgi.py                     # async entry point (rarely used)
│
├── home/                           # HomePage app
│   └── models.py                   # HomePage model with hero + featured grids
│
├── resources/                      # the catalog itself
│   ├── models.py                   # ResourcePage, ResourceIndexPage, GradeLevel,
│   │                               #   Subject, ResourceType, Duration, Tags
│   ├── middleware.py               # forces the whole site to require login
│   ├── templatetags/               # query-string helpers for filter links
│   ├── templates/resources/        # detail page, index, resource card
│   └── management/commands/
│       └── bootstrap_site.py       # seeds taxonomies + creates HomePage
│
├── search/                         # site-wide keyword search
│
├── analytics/                      # usage tracking
│   ├── models.py                   # MediaEvent, IPLocation, AuthEvent
│   ├── middleware.py               # thread-local current request
│   ├── services.py                 # event recording + IP resolution
│   ├── signals.py                  # upload + auth signal handlers
│   ├── views.py                    # /admin/analytics/ dashboard
│   ├── views_serve.py              # download-tracking wrapper for documents
│   ├── wagtail_hooks.py            # adds 'Analytics' to the admin sidebar
│   ├── templates/analytics/
│   │   └── dashboard.html          # the dashboard itself (Chart.js)
│   └── management/commands/
│       └── resolve_ip_locations.py # batch IP → location resolver
│
├── branding/                       # admin-editable site branding
│   └── models.py                   # BrandingSettings + 4 theme presets
│
├── templates/
│   ├── base.html                   # site shell (header, nav, footer, theme, share)
│   ├── 404.html / 500.html
│   └── includes/
│       └── share_buttons.html      # reusable Share button + dropdown
│
├── static/
│   ├── css/lsc.css                 # the entire stylesheet (incl. mobile)
│   └── js/lsc.js                   # hamburger nav + Web Share + clipboard
│
├── scripts/
│   └── check_security.sh           # on-demand pip-audit + outdated check
│
└── .github/                        # active once pushed to GitHub
    ├── dependabot.yml              # weekly dependency PRs
    └── workflows/
        └── security.yml            # weekly pip-audit run
```

### Quick reference — where each feature lives

| Feature | Code |
| --- | --- |
| Login required for the whole site | `resources/middleware.py` |
| Account lockout / strong passwords | `lsc_resources/settings/base.py` (django-axes + AUTH_PASSWORD_VALIDATORS) |
| Resource model + filters | `resources/models.py` |
| Analytics tracking + dashboard | `analytics/` |
| Auth audit log | `analytics/signals.py` + dashboard panel |
| Admin-editable branding | `branding/models.py` |
| Theme presets (Minimal / Warm / Forest / Dark) | `branding/models.py` THEME_PRESETS dict |
| Mobile responsive CSS | `static/css/lsc.css` (the `@media` blocks at the bottom) |
| Share button + Web Share API | `templates/includes/share_buttons.html` + `static/js/lsc.js` |
| Production CSP + Permissions-Policy | `lsc_resources/settings/production.py` |
| Dependency auto-updates | `.github/dependabot.yml` |
| Vulnerability scanner | `scripts/check_security.sh` + `.github/workflows/security.yml` |
