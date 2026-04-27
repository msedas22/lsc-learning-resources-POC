#!/usr/bin/env bash
# scripts/check_security.sh
#
# Local on-demand security check. Runs pip-audit (CVE scanner) against the
# installed dependencies and prints any package that has a newer release.
#
# Usage:
#   ./scripts/check_security.sh
#
# Run this from the project root, with your virtualenv activated.

set -euo pipefail

# Locate the project root from this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  echo "⚠  No virtualenv active. Activate it first:"
  echo "    source venv/bin/activate"
  exit 1
fi

echo
echo "=========================================="
echo " 1. Vulnerability scan (pip-audit)"
echo "=========================================="
if ! command -v pip-audit >/dev/null; then
  echo "Installing pip-audit..."
  pip install --quiet pip-audit
fi

if pip-audit -r requirements.txt; then
  echo "  ✓ No known vulnerabilities."
else
  echo
  echo "  ⚠  pip-audit reported vulnerabilities. Bump the affected"
  echo "     packages in requirements.txt and re-run:"
  echo "       pip install -r requirements.txt --upgrade"
  echo "       ./scripts/check_security.sh"
fi

echo
echo "=========================================="
echo " 2. Outdated dependencies (informational)"
echo "=========================================="
pip list --outdated --format=columns || true

echo
echo "=========================================="
echo " 3. Django security check"
echo "=========================================="
python manage.py check --deploy --fail-level WARNING || {
  echo
  echo "  ⚠  Django flagged production-readiness warnings."
  echo "     This is expected when running with the dev settings; review"
  echo "     above to confirm none are real issues for your environment."
}

echo
echo "Done."
