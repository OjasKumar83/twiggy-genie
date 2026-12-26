#!/usr/bin/env bash
# Update one copy to the newest commit of its branch:  bash /srv/twiggy/prod/deploy/deploy.sh prod
set -euo pipefail

main() {
  local name=${1:-}
  [[ $name == prod || $name == demo ]] || { echo "Usage: deploy.sh prod|demo"; exit 1; }
  cd "/srv/twiggy/$name"
  [ -f backend/.env ] || { echo "backend/.env is missing in /srv/twiggy/$name"; exit 1; }
  chmod 600 backend/.env

  echo "==> Getting the newest $name code"
  git pull --ff-only

  echo "==> Backend packages"
  [ -d backend/.venv ] || python3 -m venv backend/.venv
  backend/.venv/bin/pip install -q -r backend/requirements.txt

  echo "==> Building the website"
  (cd frontend && npm ci --no-audit --no-fund --silent && npx vite build --outDir dist.new --emptyOutDir)
  rm -rf frontend/dist.old
  [ ! -d frontend/dist ] || mv frontend/dist frontend/dist.old
  mv frontend/dist.new frontend/dist

  echo "==> Restarting"
  sudo systemctl restart "twiggy@$name"
  sudo cp deploy/Caddyfile /etc/caddy/Caddyfile
  sudo systemctl reload caddy

  local port
  port=$(cut -d= -f2 "/etc/twiggy/$name.port")
  for _ in $(seq 30); do
    if curl -fs "http://127.0.0.1:$port/api/health" >/dev/null; then
      echo "==> $name is running commit $(git log -1 --format='%h %s')"
      exit 0
    fi
    sleep 1
  done
  echo "The app did not start. Its last messages:"
  journalctl -u "twiggy@$name" -n 30 --no-pager
  exit 1
}

# Wrapped in a function so that git pull can replace this file while it runs.
main "$@"
