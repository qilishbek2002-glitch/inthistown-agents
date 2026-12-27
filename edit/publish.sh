#!/bin/bash
# Videolarni ombordagi `videos` bo'limiga yozadi: tarix yig'ilmasligi uchun har safar bitta yangi commit.
set -e
R=$(git rev-parse --show-toplevel); U=$(git -C "$R" remote get-url origin | sed -E 's#^.*[/:]([^/]+/[^/]+)$#\1#; s#\.git$##')
T=$(mktemp -d); cp "$@" "$T/"; cd "$T"; git init -q -b videos .; git add -A
git -c user.name=FRIDAY -c user.email=friday@users.noreply.github.com commit -qm "Videolar $(TZ=Asia/Tashkent date +%F)"
git push -q -f "$(git -C "$R" remote get-url origin)" videos:videos
for f in "$@"; do echo "https://raw.githubusercontent.com/$U/$(git rev-parse HEAD)/$(basename "$f")"; done
