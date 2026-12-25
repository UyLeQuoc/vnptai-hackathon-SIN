#!/bin/sh
# Publishes the prototype at https://second-thought-vn.vercel.app.
# Only the page and the rule engine go online; nothing else in the repository does.
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d); site="$work/second-thought"; mkdir -p "$site/engine"
cp -R prototype/*.html prototype/*.css prototype/*.js prototype/vercel.json prototype/fonts "$site/"
cp engine/engine.js "$site/engine/"
sed -i.bak 's#\.\./engine/engine\.js#engine/engine.js#' "$site/index.html" && rm "$site/index.html.bak"
cd "$site"
vercel link --project second-thought --yes
vercel deploy --prod --yes
