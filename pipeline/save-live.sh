#!/bin/sh
# Replaces the "live" branch with the folder's files as one commit, so the repository does not grow with every refresh.
set -e
cd "$1"; rm -rf .git; git init -q -b live
git config user.name 'github-actions[bot]'; git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
echo "This branch is rewritten by the refresh jobs. The page reads it. Nothing here is edited by hand." > README.md
git add -A; git commit -q -m "$2, $(date -u +%Y-%m-%dT%H:%MZ)"
git push -q -f "https://x-access-token:${TOKEN}@github.com/${GITHUB_REPOSITORY}" live
