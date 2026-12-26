# Deployment

One Ubuntu 24.04 server in Mumbai runs two separate copies of Twiggy.

| Copy | Branch | Address | App port | Database |
| --- | --- | --- | --- | --- |
| Live | `prod` | https://twiggy.13-205-14-246.sslip.io | 8001 | `twiggy_prod` |
| Rehearsal | `demo` | https://twiggy-demo.13-205-14-246.sslip.io | 8002 | `twiggy_demo` |

Caddy handles HTTPS, serves the built website, and passes `/api` and `/mcp` to the app. The app and Postgres
listen only inside the server.

## First time

Before you start: the `demo` and `prod` branches are on GitHub, and the server's security group allows HTTP
(80) and HTTPS (443) from anywhere.

1. **Connect to the server.** On your PC, open PowerShell:
   ```
   ssh -i $HOME\.ssh\twiggy-key.pem ubuntu@13.205.14.246
   ```
   Every step below is typed in this window.
2. **Install everything.** Put your repository address at the end:
   ```
   curl -fsSLo setup-server.sh https://raw.githubusercontent.com/<you>/twiggy-genie/prod/deploy/setup-server.sh
   bash setup-server.sh https://github.com/<you>/twiggy-genie.git
   ```
3. **Enter the secrets**, once for each copy: the Postgres password, then a key for each model provider
   you use. Press Enter to skip a provider. Nothing appears while you type or paste a secret:
   ```
   bash /srv/twiggy/prod/deploy/make-env.sh prod
   bash /srv/twiggy/demo/deploy/make-env.sh demo
   ```
4. **Start both copies:**
   ```
   bash /srv/twiggy/prod/deploy/deploy.sh prod
   bash /srv/twiggy/demo/deploy/deploy.sh demo
   ```
   Each should end with `prod is running commit ...` or `demo is running commit ...`.
5. **Open the addresses in the table.** The first visit can take a moment while the certificate is issued.

## Every update

After merging `dev` into `demo` and pushing, run `bash /srv/twiggy/demo/deploy/deploy.sh demo` and check the
rehearsal address. Then merge `demo` into `prod`, push, and run the same command with `prod`.

## Changing a setting

Edit `/srv/twiggy/prod/backend/.env`, then run `sudo systemctl restart twiggy@prod`. `backend/.env.example` explains
every setting. To let another website use the backend, add its address to `CORS_ORIGINS`.
If you change `API_PREFIX` or `MCP_PATH`, also change them in `deploy/Caddyfile` and `deploy/deploy.sh`.

## When something is wrong

| Question | Command |
| --- | --- |
| Is it running? | `systemctl status twiggy@prod` |
| What did the app say? | `journalctl -u twiggy@prod -n 50 --no-pager` |
| Is HTTPS failing? | `journalctl -u caddy -n 50 --no-pager` |
| Go back one release | Revert the merge on GitHub, then run `deploy.sh prod` again |

## Running the tests on Postgres

`TEST_DATABASE_URL` points the test suite at Postgres. Its tables are dropped first, so the suite refuses any
database whose name does not start with `twiggy_test`.
