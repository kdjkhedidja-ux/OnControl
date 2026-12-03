# Demo video ("View demo" on the landing page)

Recorded from the real web app with fake data — no real account or site is touched.

1. `cd web && npx next build && npx next start -p 3100`
2. Put the narration (ElevenLabs, voice "Brian", text in this folder's history) at `/home/claude/demo/voice.mp3`.
3. `python3 record.py desktop && python3 record.py mobile` — Playwright records each scene; `mock.py` fakes Supabase and the API.
4. `python3 edit.py desktop && python3 edit.py mobile` — fits scenes to the narration slots (`SLOTS`), adds the voice.
5. Copy `out/oncontrol-demo-*.mp4` and `out/poster-*.jpg` to `web/public/demo/`.

If the narration changes, update `SLOTS` in `edit.py` (sentence start times) and the `end()` lengths in `record.py`.
