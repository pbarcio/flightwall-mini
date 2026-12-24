#!/bin/sh
# Build, test and (re)start the wall's server without docker compose. Your own settings go into deploy.env.
#   ./deploy.sh        the version in this folder. If it doesn't come up, the one before goes on.
#   ./deploy.sh back   the version before
set -e
cd "$(dirname "$0")"
DATA=$PWD/data RUN_AS=1000:1000 TZ=America/Denver NAME=flightwall PORT=8770 DOCKER_ARGS=
# shellcheck disable=SC1091
[ -f deploy.env ] && . ./deploy.env

works() {       # within 45 seconds it has to draw pictures and answer
  for _ in $(seq 45); do
    sleep 1
    docker exec "$NAME" python -c "import urllib.request as u; [u.urlopen('http://127.0.0.1:8770' + p, timeout=4) for p in ('/healthz', '/api/status', '/')]" 2>/dev/null && return 0
  done
  return 1
}
id() { docker image inspect -f '{{.Id}}' "$1" 2>/dev/null || true; }

if [ "$1" = back ]; then
  [ "$(id "$NAME:previous")" ] || { echo "There is no version before this one."; exit 1; }
  docker tag "$NAME:previous" "$NAME:new"
else
  docker build -q -t "$NAME:new" .
  docker run --rm --user 0 -v "$PWD":/srv:ro "$NAME:new" python -W ignore -m unittest tests.test_wall
fi

OLD=$(docker inspect -f '{{.Image}}' "$NAME" 2>/dev/null || true)
if [ "$OLD" ]; then
  docker rm -f "$NAME-old" >/dev/null 2>&1 || true
  docker stop "$NAME" >/dev/null
  docker rename "$NAME" "$NAME-old"
fi
docker tag "$NAME:new" "$NAME:latest"
# shellcheck disable=SC2086
if eval docker run -d --name "$NAME" -p "$PORT:8770" --restart unless-stopped --user "$RUN_AS" -e TZ="$TZ" -v "\"$DATA\"":/data "$DOCKER_ARGS" "$NAME" && works; then
  [ -z "$OLD" ] || docker rm "$NAME-old" >/dev/null
  [ -z "$OLD" ] || [ "$OLD" = "$(id "$NAME:latest")" ] || docker tag "$OLD" "$NAME:previous"
  echo "It works."
  exit 0
fi
echo "The new version doesn't come up:"
docker logs --tail 20 "$NAME" 2>&1 || true
docker rm -f "$NAME" >/dev/null 2>&1 || true
[ "$OLD" ] || exit 1
docker tag "$OLD" "$NAME:latest"
docker rename "$NAME-old" "$NAME"
docker start "$NAME" >/dev/null
works && echo "The version before is on again." || echo "The version before doesn't answer either. Look at: docker logs $NAME"
exit 1
