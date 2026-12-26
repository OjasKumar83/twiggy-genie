#!/usr/bin/env bash
# Create backend/.env for one copy:  bash /srv/twiggy/prod/deploy/make-env.sh prod
# Asks for the secrets without showing them. Nothing is sent anywhere or kept in the shell history.
set -euo pipefail
name=${1:-}
case $name in
  # Both copies share one NVIDIA key. Together, bursts included, they stay under 40 requests a minute.
  prod) host=twiggy.13-205-14-246.sslip.io port=8001 rate=24 backup_rate=8 ;;
  demo) host=twiggy-demo.13-205-14-246.sslip.io port=8002 rate=3 backup_rate=2 ;;
  *) echo "Usage: make-env.sh prod|demo"; exit 1 ;;
esac
file=${ENV_FILE:-/srv/twiggy/$name/backend/.env}
if [ -f "$file" ]; then echo "$file already exists. Delete it first if you want to start again."; exit 1; fi

read -rsp "Postgres password for the user twiggy (typing stays hidden): " password; echo
read -rsp "NVIDIA API key (typing stays hidden): " key; echo
read -rsp "Gemini API key, used when NVIDIA fails (press Enter to skip): " backup; echo
[ -n "$password" ] && [ -n "$key" ] || { echo "The password and the NVIDIA key are needed."; exit 1; }
# A password may hold characters such as @ or / that would break the database address.
password=$(printf %s "$password" | python3 -c 'import sys, urllib.parse as u; print(u.quote(sys.stdin.read(), safe=""))')

umask 077
cat >"$file" <<EOF
DATABASE_URL=postgresql+psycopg://twiggy:$password@localhost/twiggy_$name
JWT_SECRET=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
PUBLIC_BASE_URL=https://$host
CORS_ORIGINS=https://$host
MCP_INTERNAL_URL=http://127.0.0.1:$port/mcp
LLM_API_KEY=$key
LLM_REQUESTS_PER_MINUTE=$rate
LLM_BACKUP_API_KEY=$backup
LLM_BACKUP_REQUESTS_PER_MINUTE=$backup_rate
EOF
echo "Saved $file. Only your user can read it. backend/.env.example lists every other setting you can add."
