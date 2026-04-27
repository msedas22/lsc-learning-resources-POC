# GitHub setup — first push and how to install from the repo

This guide walks you through creating a GitHub account, putting this project into a private repo on it, and (later) installing the project on another Mac by cloning that repo. It's written for someone who has never used Git or GitHub before.

You only do **Part 1** and **Part 2** once. **Part 3** is the recipe for installing the project from GitHub on any new computer.

---

## Part 1 — Create a GitHub account (5 minutes)

1. Open <https://github.com> in your browser.
2. Click **Sign up** (top right).
3. Use your work email address.
4. Pick a username. This shows up in URLs and PRs, so go semi-professional — `mishasedas`, `msedas-lsc`, etc. Whatever you pick is permanent-ish; you can change it later but URLs will break.
5. Pick a strong password (12+ characters).
6. Check your email and click the verification link GitHub sends.
7. When GitHub asks "What's your role?" / "How many people will work with you?" — answer truthfully or skip; the answers don't matter.
8. On the plan page, choose **Free**. The free plan includes unlimited private repos and the Dependabot + Actions features this project relies on.

Optional but recommended: turn on two-factor authentication. **Settings → Password and authentication → Two-factor authentication → Enable**.

---

## Part 2 — Push this project to a private repo on your account

We're going to use the **GitHub CLI** (a small tool called `gh`) because it handles authentication automatically. The alternative is fiddling with personal access tokens, which is annoying.

### 2a. Install Git and the GitHub CLI

```bash
brew install git gh
```

Verify:

```bash
git --version
gh --version
```

### 2b. Tell Git who you are (one-time, per machine)

```bash
git config --global user.name "Misha Sedas"
git config --global user.email "msedas01@gmail.com"
```

(Use the same email you signed up to GitHub with — that's how GitHub recognizes commits as yours.)

### 2c. Log into GitHub from the Terminal

```bash
gh auth login
```

It will ask:

- **What account do you want to log into?** → `GitHub.com`
- **What is your preferred protocol for Git operations?** → `HTTPS`
- **Authenticate Git with your GitHub credentials?** → `Yes`
- **How would you like to authenticate GitHub CLI?** → `Login with a web browser`

It will print an 8-character one-time code, then open <https://github.com/login/device> in your browser. Paste the code, click Authorize, and come back to Terminal. Done.

### 2d. Open the project folder

```bash
cd "/Users/mishaelsedas/Documents/LSC Learning Resources/Learning Resources Website/lsc_resources"
```

### 2e. Initialize Git in this folder (one-time)

```bash
git init -b main
git add .
git status
```

The last command shows you a long list of files staged for commit. Skim it. **Make sure you do NOT see `.env`, `db.sqlite3`, `venv/`, `media/`, or `staticfiles/` in the list** — those should be excluded by `.gitignore`. If you do see any of them, stop and let someone know; otherwise continue:

```bash
git commit -m "Initial commit — Wagtail learning resources site"
```

### 2f. Create the private GitHub repo and push

```bash
gh repo create lsc-learning-resources --private --source=. --push --description "Internal learning resources library — Wagtail CMS"
```

That single command:

1. Creates a new private repo at `https://github.com/<your-username>/lsc-learning-resources`
2. Connects your local folder to it
3. Pushes all the code

When it finishes, run `gh repo view --web` to open it in your browser. You should see your code, this README, the `analytics/` and `branding/` folders — everything.

### 2g. What happens next, automatically

- **Dependabot** activates within a few minutes. It will scan `requirements.txt` and start opening PRs for any outdated package. The first batch of PRs may show up the same day; after that, it's every Monday morning.
- **The security workflow** activates the same way. It will run `pip-audit` weekly. You'll see runs under the **Actions** tab on the repo page.

### 2h. Saving future changes

After this initial push, any time you change something in the project (edit a template, add a feature, etc.):

```bash
cd "/Users/mishaelsedas/Documents/LSC Learning Resources/Learning Resources Website/lsc_resources"
git add .
git commit -m "Short description of what you changed"
git push
```

Three commands. The `git push` sends your changes to GitHub.

---

## Part 3 — Install the project from GitHub on another Mac

Use this when you (or a teammate) need to set up the site on a fresh computer. It replaces steps 1–4 of the main `README.md`.

### 3a. Install the prerequisites

In Terminal on the new Mac:

```bash
# Homebrew (skip if already installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Python, Git, and the GitHub CLI
brew install python@3.12 git gh
```

### 3b. Log in and clone

```bash
gh auth login
```

(Same flow as Part 2c. Each Mac authenticates separately.)

```bash
cd ~/Documents
gh repo clone YOUR-GITHUB-USERNAME/lsc-learning-resources
cd lsc-learning-resources
```

(Replace `YOUR-GITHUB-USERNAME` with your actual GitHub username, e.g. `mishasedas`.)

### 3c. Run the install steps

From inside the cloned folder:

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

python manage.py makemigrations
python manage.py migrate

python manage.py createsuperuser
python manage.py bootstrap_site

python manage.py runserver
```

Open <http://127.0.0.1:8000/>, log in with the superuser you just made, and you're up.

### 3d. Pulling future changes

When someone (you, a teammate, or Dependabot once you've merged its PRs) pushes new code, get those changes onto your Mac:

```bash
cd ~/Documents/lsc-learning-resources
git pull
source venv/bin/activate
pip install -r requirements.txt   # in case any libraries changed
python manage.py migrate          # in case the database schema changed
python manage.py runserver
```

---

## Part 4 — How to handle the PRs Dependabot will open

A "pull request" (PR) is GitHub's term for "I'd like to change these files; please review and merge." Dependabot opens these automatically.

When you get an email saying *"Bump wagtail from 6.3.0 to 6.3.1"*:

1. Click the link in the email — it opens the PR on GitHub.
2. Read the PR description. The first paragraph is a one-liner; below that, there's a "Release notes" section with the full changelog from the package authors.
3. Look at the **Checks** section. The "Security audit" workflow should have a green check. If it does, the new version doesn't introduce any known vulnerabilities.
4. Click the green **Merge pull request** button. Confirm.
5. On your local Mac (or the production server), pull and re-install:

   ```bash
   cd ~/Documents/lsc-learning-resources
   git pull
   source venv/bin/activate
   pip install -r requirements.txt
   python manage.py migrate          # only if there are new migrations
   ```

   Restart `runserver` (or your production process) and you're on the new version.

For a **major** version bump (the first number changes — e.g. Wagtail 6 → Wagtail 7), don't auto-merge. Read the upgrade notes the package authors link from the PR. Test on your laptop first by pulling the PR's branch (`gh pr checkout <number>`), running the site, and clicking around. If it works, merge.

---

## Part 5 — Common issues

**`gh: command not found`** — install it: `brew install gh`. If `brew` itself isn't found, install Homebrew first (Part 3a).

**`fatal: not a git repository`** — you ran a `git` command outside a Git folder. `cd` into the `lsc_resources` (or `lsc-learning-resources` for clones) folder first.

**`Permission denied (publickey)` when pushing** — you didn't go through `gh auth login` (Part 2c) on this machine. Run it now.

**You see `.env` or `db.sqlite3` in `git status`** — `.gitignore` may not have been committed yet. Run `git rm --cached .env db.sqlite3` to un-track them, then commit normally.

**You accidentally committed something secret** (`.env` with passwords, etc.) — talk to someone right away. Files committed to a public repo can be considered leaked even after deletion. For a private repo it's lower stakes; you'll want to rotate any exposed secrets and force-push a rewritten history.

**You want to start over** — delete the GitHub repo (`gh repo delete YOUR-USERNAME/lsc-learning-resources`) and the `.git/` folder in your project (`rm -rf .git`), then redo Part 2.

---

## Reference — useful Git / gh commands

```bash
git status                            # what's changed since the last commit?
git diff                              # show me the actual changes
git log --oneline -20                 # show me the last 20 commits
git pull                              # download new commits from GitHub
git push                              # upload my new commits to GitHub
gh repo view --web                    # open the repo in my browser
gh pr list                            # show open pull requests
gh pr checkout 42                     # check out PR #42 locally to test it
gh pr merge 42 --squash               # merge PR #42
```

You don't need to memorize these. The four you'll use 95% of the time are: `git status`, `git add .`, `git commit -m "..."`, `git push`.
