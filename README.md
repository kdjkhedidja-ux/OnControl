# OnControl

Real-time monitoring for websites and servers — API, server and browser checks, email, Telegram, Slack, Discord and webhook alerts, and AI-assisted repair with owner-approved actions.

| Folder | What |
|---|---|
| `web/` | Landing page & (soon) dashboard — Next.js + Tailwind, i18n (en / fr / ar), deployed on Vercel |
| `agent/` | Python prototype of the monitor / server agent |

## Web
```bash
cd web && npm install && npm run dev
```
Add a language: create `web/messages/<code>.json` and register it in `web/components/i18n.jsx`.

> Hero artwork in `web/public/art` comes from the licensed HorizonX "Mosk" kit. Keep this repository **private**; do not redistribute the artwork as standalone files.
