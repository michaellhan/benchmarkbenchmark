#!/usr/bin/env bash
# Deploys the built site (build/site/) to https://www.michael-han.com/bb/.
# Usage: scripts/deploy.sh [--build]
#   --build  rebuild the static pages first (pipeline/build_site.py; fast, no statistics rerun).
# Copies build/site into michaellhan/michaellhan.github.io (folder bb/) through a blobless, shallow, sparse clone
# that fetches only bb/, commits and pushes; GitHub Pages serves it about a minute later. Then pushes this repo.
# Refuses to run with uncommitted changes in pipeline/ or web/, since the page's cache-busting version is the commit.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$HERE"
git diff --quiet HEAD -- pipeline web docs || { echo "Commit pipeline/, web/ and docs/ first; not deploying."; exit 1; }
if [ "${1:-}" = "--build" ]; then .venv/bin/python pipeline/build_site.py; fi
[ -f build/site/index.html ] || { echo "No build/site; run pipeline/run.py and pipeline/build_site.py first."; exit 1; }
VER="$(git rev-parse --short HEAD)"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
git clone -q --depth 1 --filter=blob:none --sparse https://github.com/michaellhan/michaellhan.github.io.git "$WORK/site"
git -C "$WORK/site" sparse-checkout set --no-cone /bb/
rm -rf "$WORK/site/bb"
mkdir -p "$WORK/site/bb"
cp -R build/site/. "$WORK/site/bb/"
cd "$WORK/site"
git add -A bb
if git diff --cached --quiet; then
  echo "Site already up to date."
else
  git commit -q -m "bb: deploy $VER"
  for i in 1 2 3; do
    git push -q origin HEAD:main && break
    git pull -q --rebase origin main
  done
  echo "Deployed; https://www.michael-han.com/bb/ updates in about a minute."
fi
cd "$HERE"
git push -q origin HEAD 2>/dev/null || true
