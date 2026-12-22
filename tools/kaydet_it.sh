#!/usr/bin/env bash
# Kullanım: kaydet_it.sh "mesaj" yol...  Değişiklikleri işler ve iter; dal bu arada ilerlediyse üstüne alıp yeniden dener.
set -euo pipefail
mesaj=$1; shift
git config user.name "instagram-bot"
git config user.email "actions@users.noreply.github.com"
git add -A "$@"
git diff --cached --quiet && exit 0
git commit -qm "$mesaj"
for i in 1 2 3 4 5; do
  git push -q origin HEAD && exit 0
  sleep $((i * 3))
  git fetch -q origin "$GITHUB_REF_NAME"
  git rebase -q FETCH_HEAD
done
echo "İtilemedi: $mesaj" >&2
exit 1
