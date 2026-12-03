# Staging + customer demo server (167.235.250.53)

One small server (Ubuntu 24.04, 4 GB) runs two separate things:

| | What | Address |
|---|---|---|
| **Staging** | A full copy of OnControl to try changes before production, and the place for any penetration test. Self-hosted Supabase (database, auth, REST, storage) + OnControl API + browser worker, in Docker. Its own database and keys: nothing is shared with production. | https://staging-api.oncontrol.app · https://staging-db.oncontrol.app · web: https://staging.oncontrol.app (Vercel preview of the `staging` branch) |
| **Customer demo** | "Atlas Supply", a small fake store watched by **production** OnControl, that you break on purpose (`oc-demo`) to show detection, alerts and repairs live. | https://demo.oncontrol.app |

## First install (on the server, over SSH)

The repository is private: the server reads it with a read-only **deploy key**
(`ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519 -C oncontrol-server`, then add `~/.ssh/id_ed25519.pub` in
GitHub → repository → Settings → Deploy keys, without write access).

```bash
git clone git@github.com:kdjkhedidja-ux/OnControl.git ~/oncontrol && cd ~/oncontrol
git checkout staging
sudo bash deploy/demo/setup.sh       # demo store (2–3 min)
sudo bash deploy/staging/setup.sh    # staging (10–15 min the first time: images and builds)
```

Both scripts are safe to run again (to update, or after DNS is ready for TLS). The DNS records
`demo`, `staging-api`, `staging-db` (A → 167.235.250.53, DNS only) and `staging` (CNAME → Vercel) must exist.

Secrets are generated on the server and never leave it: `/opt/oncontrol-staging/supabase/.env` and
`/opt/oncontrol-staging/staging.env` (root only). The staging script prints the three **public** values the
staging website needs.

## Update staging after a change

```bash
git push origin <your-branch>:staging       # Vercel rebuilds staging.oncontrol.app
ssh server 'cd ~/oncontrol && git pull && sudo bash deploy/staging/setup.sh'   # API + worker + new migrations
```

Migrations run in order and are recorded in `staging_meta.migrations`, so each runs once.

## Customer demo

1. In production OnControl, the site **Demo server**: URL `https://demo.oncontrol.app`, checks on
   `/` (page + browser) and `/api/health` (API). A journey can sign in with `demo@atlas.test` / `demo1234`.
2. Connect the server with the signed command from the dashboard (`curl -fsSL https://oncontrol.app/bootstrap.sh | bash -s <TOKEN>`).
3. In front of the customer:

| `sudo oc-demo break …` | What they see | OnControl repair action |
|---|---|---|
| `php` | store answers 502 | `restart_php_fpm` |
| `db` | pages fail, `/api/health` → db down | `restart_mysql` |
| `page` | bad deploy: home page 500 | `restore_demo_site` |
| `slow` | health takes 6 s | `restore_demo_site` |
| `disk` | disk at 92 % | `clean_demo_fill` |

`sudo oc-demo status` shows the state; `sudo oc-demo fix` repairs everything by hand.

## Notes
- Staging uses the same rules as production (Chromium sandbox mandatory, signed installer, limits).
  An AppArmor profile (`oncontrol-chromium`) lets the containerised Chromium create its sandbox on Ubuntu 24.04.
- Never put the production Telegram bot token in staging: its webhook would move to staging.
- Optional staging keys in `staging.env`: `ANTHROPIC_API_KEY`, `RESEND_API_KEY`, Stripe **test** keys.
- Supabase Studio is not started (smaller, less exposed). For SQL: `docker exec -it supabase-db psql -U postgres`.
