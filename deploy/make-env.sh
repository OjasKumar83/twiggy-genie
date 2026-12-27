#!/usr/bin/env bash
# Create backend/.env for one copy:  bash /srv/twiggy/prod/deploy/make-env.sh prod
# Asks for the secrets without showing them. Nothing is sent anywhere or kept in the shell history.
set -euo pipefail
name=${1:-}
case $name in
  # Both copies share one NVIDIA key. Together, bursts included, they stay under 40 requests a minute.
  prod) host=twiggy.13-205-14-246.sslip.io port=8001 rate=24 ;;
  demo) host=twiggy-demo.13-205-14-246.sslip.io port=8002 rate=3 ;;
  *) echo "Usage: make-env.sh prod|demo"; exit 1 ;;
esac
file=${ENV_FILE:-/srv/twiggy/$name/backend/.env}
if [ -f "$file" ]; then echo "$file already exists. Delete it first if you want to start again."; exit 1; fi

read -rsp "Postgres password for the user twiggy (typing stays hidden): " password; echo
[ -n "$password" ] || { echo "The password is needed."; exit 1; }
models=""
for provider in NVIDIA GEMINI GROQ SARVAM CLOUDFLARE; do
  read -rsp "$provider API key (press Enter to skip): " key; echo
  [ -n "$key" ] || continue
  models+="LLM__${provider}__KEY=$key"$'\n'
  if [ $provider = CLOUDFLARE ]; then
    read -rp "Cloudflare account id: " account
    models+="LLM__CLOUDFLARE__URL=https://api.cloudflare.com/client/v4/accounts/$account/ai/v1"$'\n'
  fi
done
[ -n "$models" ] || { echo "Genie needs at least one API key."; exit 1; }
# Both copies share these keys, so the demo copy gets a small part of each limit.
if [ "$name" = demo ]; then
  models+="LLM__GEMINI__PER_MINUTE=2"$'\n'"LLM__GROQ__PER_MINUTE=1"$'\n'"LLM__GROQ__PER_DAY=20"$'\n'
  models+="LLM__CLOUDFLARE__PER_DAY=50"$'\n'
fi
# The same ranking as in .env.example.
models+=$(grep '^LLM_MODELS__' "$(dirname "$0")/../backend/.env.example")
# A password may hold characters such as @ or / that would break the database address.
password=$(printf %s "$password" | python3 -c 'import sys, urllib.parse as u; print(u.quote(sys.stdin.read(), safe=""))')

umask 077
cat >"$file" <<EOF
DATABASE_URL=postgresql+psycopg://twiggy:$password@localhost/twiggy_$name
JWT_SECRET=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
PUBLIC_BASE_URL=https://$host
CORS_ORIGINS=https://$host
MCP_INTERNAL_URL=http://127.0.0.1:$port/mcp
LLM__NVIDIA__PER_MINUTE=$rate
$models
EOF
echo "Saved $file. Only your user can read it. backend/.env.example lists every other setting you can add."
