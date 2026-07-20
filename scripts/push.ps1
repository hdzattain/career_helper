# Push career_helper to github.com/hdzattain/career_helper using your token.
# Run from the repo root in PowerShell:   ./scripts/push.ps1
# Uses the Windows user env var `claude_gh_auth_token` (user 70924).
$ErrorActionPreference = "Stop"
$token = $env:claude_gh_auth_token
if (-not $token) { Write-Error "claude_gh_auth_token not set in environment"; exit 1 }
$repo = "https://github.com/hdzattain/career_helper.git"
$auth = "https://x-access-token:$token@github.com/hdzattain/career_helper.git"

if (-not (Test-Path ".git")) { git init; git branch -M main }
git add -A
if (git status --porcelain) {
  git -c user.name="hdzattain" -c user.email="huangdezhen1997@gmail.com" commit -m "feat: career_helper MVP — memory/resume/interview/channels/agent + architecture poster"
} else { Write-Host "nothing to commit, pushing existing HEAD" }
if (git remote | Select-String "origin") { git remote set-url origin $auth } else { git remote add origin $auth }
git push -u origin main
git remote set-url origin $repo   # scrub token from .git/config
Write-Host "Pushed to $repo"
