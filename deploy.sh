#!/bin/sh
# Build, test and (re)start the wall's server without docker compose. Your own settings go into deploy.env.
set -e
cd "$(dirname "$0")"
DATA=$PWD/data RUN_AS=1000:1000 TZ=America/Denver DOCKER_ARGS=
[ -f deploy.env ] && . ./deploy.env
docker build -q -t flightwall .
docker run --rm --user 0 -v "$PWD":/srv:ro flightwall python -W ignore -m unittest tests.test_wall
docker rm -f flightwall 2>/dev/null || true
# shellcheck disable=SC2086
eval docker run -d --name flightwall -p 8770:8770 --restart unless-stopped --user "$RUN_AS" -e TZ="$TZ" -v "\"$DATA\"":/data "$DOCKER_ARGS" flightwall
