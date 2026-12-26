#!/usr/bin/env bash
# Run once on a new Ubuntu 24.04 server:  bash setup-server.sh https://github.com/<you>/twiggy-genie.git
set -euo pipefail
repo=${1:?Usage: bash setup-server.sh <repository URL>}

echo "==> Installing Caddy, Node and Python tools"
sudo apt-get update -q
sudo apt-get install -yq python3-venv git curl gnupg
# Ubuntu's own Caddy is too old for our Caddyfile, so use Caddy's official repository.
curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/gpg.key |
  sudo gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt |
  sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo chmod o+r /usr/share/keyrings/caddy-stable-archive-keyring.gpg /etc/apt/sources.list.d/caddy-stable.list
sudo apt-get update -q
sudo apt-get install -yq caddy
sudo snap install node --classic --channel=24

echo "==> Adding 2 GB of swap, so building the website cannot run out of memory"
if [ ! -f /swapfile ]; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab
fi

echo "==> Downloading the code"
sudo mkdir -p /srv/twiggy /etc/twiggy
sudo chown "$USER" /srv/twiggy
for name in prod demo; do
  [ -d "/srv/twiggy/$name" ] || git clone --branch "$name" "$repo" "/srv/twiggy/$name"
done
echo "PORT=8001" | sudo tee /etc/twiggy/prod.port
echo "PORT=8002" | sudo tee /etc/twiggy/demo.port

echo "==> Installing the service"
sudo cp /srv/twiggy/prod/deploy/twiggy@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable twiggy@prod twiggy@demo

echo
echo "Done. Next: create backend/.env in /srv/twiggy/prod and /srv/twiggy/demo, then run deploy.sh for each."
