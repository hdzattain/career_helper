#!/usr/bin/env bash
# Push career_helper to github.com/hdzattain/career_helper using a token.
# Run from repo root:   bash scripts/push.sh
# Token from $claude_gh_auth_token (or $GH_TOKEN).
set -euo pipefail
TOKEN="${claude_gh_auth_token:-${GH_TOKEN:-}}"
[ -z "$TOKEN" ] && { echo "ERROR: set claude_gh_auth_token or GH_TOKEN"; exit 1; }
REPO="https://github.com/hdzattain/career_helper.git"
AUTH="https://x-access-token:${TOKEN}@github.com/hdzattain/career_helper.git"

[ -d .git ] || { git init; git branch -M main; }
git add -A
git -c user.name="hdzattain" -c user.email="huangdezhen1997@gmail.com" \
    commit -m "feat: career_helper MVP — memory/resume/interview/channels/agent + architecture poster" || true
git remote | grep -q origin && git remote set-url origin "$AUTH" || git remote add origin "$AUTH"
git push -u origin main
git remote set-url origin "$REPO"   # scrub token from .git/config
echo "Pushed to $REPO"
