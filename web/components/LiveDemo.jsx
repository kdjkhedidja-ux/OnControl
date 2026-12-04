"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import {
  IconAlertTriangle, IconArrowRight, IconBell, IconBrandDiscord, IconBrandSlack, IconBrandTelegram, IconCircleCheckFilled,
  IconExternalLink, IconMail, IconPlayerPlayFilled, IconServer2, IconSparkles, IconWebhook,
} from "@tabler/icons-react";
import { DEMO } from "../content/demo";
import { I18nProvider, useI18n } from "./i18n";
import { SiteFooter, SiteNav } from "./Shell";
import { usePageMeta } from "./usePageMeta";

const DEMO_API = process.env.NEXT_PUBLIC_DEMO_API_URL || "https://staging-api.oncontrol.app";
const CYCLE_MS = 12 * 60 * 1000;
const CHANNEL_ICON = { email: IconMail, telegram: IconBrandTelegram, slack: IconBrandSlack, discord: IconBrandDiscord, webhook: IconWebhook };

function ago(iso, locale, now) {
  if (!iso) return "—";
  const s = Math.round((new Date(iso).getTime() - now) / 1000);
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
  const a = Math.abs(s);
  if (a < 60) return rtf.format(s, "second");
  if (a < 3600) return rtf.format(Math.round(s / 60), "minute");
  return rtf.format(Math.round(s / 3600), "hour");
}
const clock = (ms) => `${Math.floor(ms / 60000)}:${String(Math.floor((ms % 60000) / 1000)).padStart(2, "0")}`;
const span = (a, b) => { const s = Math.max(1, Math.round((new Date(b) - new Date(a)) / 1000)); return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")} s`; };
const fill = (tpl, v) => tpl.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? "");

/** Where the latest incident is in its life: 0 watching … 5 back online. */
function stage(d) {
  const inc = d.incidents[0];
  if (!inc) return { at: 0, inc: null };
  const since = (e) => e.created_at >= inc.started_at;
  const ev = d.events.filter(since);
  const act = d.actions.find((a) => a.incident_id === inc.id);
  let at = 1;
  if (ev.some((e) => e.event === "alert.sent")) at = 2;
  if (inc.ai_diagnosis || act || ev.some((e) => e.event.startsWith("remediation."))) at = Math.max(at, 3);
  if (act && act.status === "executed") at = 4;
  if (inc.status === "resolved") at = 5;
  const fresh = inc.status !== "resolved" || Date.now() - new Date(inc.resolved_at).getTime() < 5 * 60 * 1000;
  return { at: fresh ? at : 0, inc, act, done: inc.status === "resolved" };
}

function Dot({ s }) {
  const c = s === "ok" ? "bg-emerald-400" : s === "failing" ? "bg-red-500 animate-pulse" : "bg-neutral-500";
  return <span className={`inline-block h-2.5 w-2.5 shrink-0 rounded-full ${c}`} aria-hidden="true" />;
}

function Bars({ h }) {
  return (
    <div className="mt-2 flex h-5 gap-[2px]" dir="ltr" aria-hidden="true">
      {Array.from({ length: 30 - h.length }).map((_, i) => <span key={`e${i}`} className="flex-1 rounded-[2px] bg-white/[.06]" />)}
      {h.map((ok, i) => <span key={i} className={`flex-1 rounded-[2px] ${ok ? "bg-emerald-400/80" : "bg-red-500"}`} />)}
    </div>
  );
}

function Card({ title, icon: Icon, children, className = "" }) {
  return (
    <section className={`card icard p-5 ${className}`}>
      <h2 className="mb-4 flex items-center gap-2 text-sm font-medium text-muted">{Icon && <Icon size={16} stroke={1.6} aria-hidden="true" />}{title}</h2>
      {children}
    </section>
  );
}

function Inner() {
  const { locale } = useI18n();
  usePageMeta("demo");
  const t = DEMO[locale] || DEMO.en;
  const [d, setD] = useState(null);
  const [err, setErr] = useState(false);
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    let alive = true;
    const load = async () => {
      try {
        const r = await fetch(`${DEMO_API}/public/demo`, { cache: "no-store" });
        if (!r.ok) throw new Error(String(r.status));
        const j = await r.json();
        if (alive) { setD(j); setErr(false); }
      } catch { if (alive) setErr(true); }
    };
    load();
    const poll = setInterval(load, 5000), tick = setInterval(() => setNow(Date.now()), 1000);
    return () => { alive = false; clearInterval(poll); clearInterval(tick); };
  }, []);

  const st = useMemo(() => (d ? stage(d) : null), [d]);
  const failing = d?.checks.some((c) => c.last_status === "failing");
  const alerts = (d?.events || []).filter((e) => e.event === "alert.sent").slice(0, 6);
  const nextIn = d?.incidents[0] ? new Date(d.incidents[0].started_at).getTime() + CYCLE_MS - now : null;

  return (
    <div className="min-h-screen">
      <SiteNav />
      <main className="mx-auto max-w-[1240px] px-6 py-12 md:px-10">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-2 rounded-full border border-red-500/40 bg-red-500/10 px-3 py-1 text-xs font-medium uppercase tracking-[0.15em] text-red-300">
            <span className="h-2 w-2 animate-pulse rounded-full bg-red-500" aria-hidden="true" />{t.badge}
          </span>
          {d && <span className="text-xs text-faint">{fill(t.updated, { t: ago(d.now, locale, now) })}</span>}
        </div>
        <h1 className="mt-5 max-w-3xl text-[clamp(2rem,4.4vw,3.4rem)] font-medium leading-[1.05] tracking-[-0.035em]">{t.title}</h1>
        <p className="mt-4 max-w-2xl text-muted">{t.sub}</p>
        <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3 text-sm">
          <a href="https://demo.oncontrol.app" target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 text-fg underline-offset-4 hover:underline">
            {t.store}<IconExternalLink size={14} stroke={1.8} aria-hidden="true" />
          </a>
          {nextIn !== null && <span className="text-muted" dir="auto">{nextIn > 0 ? fill(t.next, { t: clock(nextIn) }) : t.soon}</span>}
        </div>

        {err && !d && (
          <div className="card mt-10 p-6 text-muted">
            <p>{t.unavailable}</p>
            <a href="/demo/oncontrol-demo-desktop.mp4" className="mt-3 inline-flex items-center gap-1.5 text-fg underline-offset-4 hover:underline">
              <IconPlayerPlayFilled size={13} aria-hidden="true" />{t.video}
            </a>
          </div>
        )}

        {d && (
          <>
            <div role="status" className={`mt-10 flex items-start gap-3 rounded-2xl border px-5 py-4 ${failing ? "border-red-500/40 bg-red-500/10" : "border-emerald-500/30 bg-emerald-500/[.08]"}`}>
              {failing ? <IconAlertTriangle size={22} className="mt-0.5 text-red-400" aria-hidden="true" /> : <IconCircleCheckFilled size={22} className="mt-0.5 text-emerald-400" aria-hidden="true" />}
              <div><p className="font-medium">{failing ? t.down : t.allOk}</p><p className="text-sm text-muted">{failing ? t.downSub : t.allOkSub}</p></div>
            </div>

            <section className="card mt-6 p-5" aria-label={t.flow}>
              <h2 className="mb-5 text-sm font-medium text-muted">{t.flow}</h2>
              <ol className="grid grid-cols-2 gap-2 sm:grid-cols-3 sm:gap-3 lg:grid-cols-6">
                {t.steps.map((label, i) => {
                  const done = st.at > 0 && i < st.at, cur = st.at > 0 ? i === st.at : i === 0;
                  return (
                    <li key={i} className={`rounded-xl border p-3 text-sm transition-colors ${cur ? (st.at === 5 ? "border-emerald-400/60 bg-emerald-400/10" : i === 0 ? "border-line-strong bg-white/[.04]" : "border-amber-400/60 bg-amber-400/10") : done ? "border-emerald-500/30 bg-emerald-500/[.06]" : "border-line opacity-60"}`}>
                      <span className="text-xs text-faint">{i + 1}</span>
                      <p className="mt-1 font-medium leading-snug">{label}</p>
                      {cur && <p className="mt-1 text-xs text-muted">{t.stepNow}</p>}
                    </li>
                  );
                })}
              </ol>
              <p className="mt-4 text-sm text-muted">
                {st.inc ? <>{t.lastIncident}: <bdi className="text-fg">{st.inc.title}</bdi> · {ago(st.inc.started_at, locale, now)} · {st.done ? fill(t.resolvedIn, { t: span(st.inc.started_at, st.inc.resolved_at) }) : t.ongoing}</> : t.noIncident}
              </p>
            </section>

            <div className="mt-6 grid gap-6 lg:grid-cols-3">
              <Card title={t.server} icon={IconServer2}>
                {d.agent ? (
                  <div className="space-y-2 text-sm">
                    <p className="flex items-center gap-2 font-medium"><Dot s={d.agent.status === "online" ? "ok" : "failing"} />{d.agent.status === "online" ? t.connected : t.offline}</p>
                    <p className="text-muted" dir="ltr">{d.agent.hostname}</p>
                    <p className="text-faint">{fill(t.heartbeat, { t: ago(d.agent.last_seen_at, locale, now) })} · {fill(t.version, { v: d.agent.version })}</p>
                  </div>
                ) : <p className="text-sm text-muted">{t.offline}</p>}
              </Card>

              <Card title={t.checks} className="lg:col-span-2">
                <ul className="grid gap-4 sm:grid-cols-2">
                  {d.checks.map((c, i) => (
                    <li key={i} className="min-w-0">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <span className="flex min-w-0 items-center gap-2"><Dot s={c.last_status} /><bdi className="truncate font-medium">{c.name}</bdi></span>
                        <span className="shrink-0 text-xs text-faint">{t.kinds[c.kind] || c.kind}</span>
                      </div>
                      <p className="mt-1 truncate text-xs text-muted" dir="auto">{c.last_status === "ok" ? t.ok : c.last_status === "failing" ? t.failing : t.unknown}{c.detail ? ` · ${c.detail}` : ""}{c.latency_ms ? ` · ${c.latency_ms} ms` : ""}</p>
                      <Bars h={c.history} />
                    </li>
                  ))}
                </ul>
              </Card>
            </div>

            <div className="mt-6 grid gap-6 lg:grid-cols-2">
              <Card title={t.alerts} icon={IconBell}>
                {alerts.length ? (
                  <ul className="space-y-3">
                    {alerts.map((a, i) => {
                      const Icon = CHANNEL_ICON[a.details?.channel] || IconBell;
                      return (
                        <li key={i} className="rounded-xl border border-line bg-white/[.02] p-3.5">
                          <div className="flex items-center justify-between gap-3 text-xs text-faint">
                            <span className="inline-flex items-center gap-1.5"><Icon size={14} stroke={1.6} aria-hidden="true" />{a.details?.channel}</span>
                            <span>{ago(a.created_at, locale, now)}</span>
                          </div>
                          <p className="mt-1.5 text-sm font-medium" dir="auto">{a.details?.subject}</p>
                          {a.details?.body && <p className="mt-1 line-clamp-3 whitespace-pre-line text-xs text-muted" dir="auto">{a.details.body.replace(a.details.subject, "").trim()}</p>}
                        </li>
                      );
                    })}
                  </ul>
                ) : <p className="text-sm text-muted">{t.noAlerts}</p>}
              </Card>

              <Card title={t.ai} icon={IconSparkles}>
                {st.inc?.ai_diagnosis && (
                  <div className="mb-4">
                    <p className="text-xs uppercase tracking-[0.12em] text-faint">{t.diagnosis}</p>
                    <p className="mt-1 whitespace-pre-line text-sm" dir="auto">{st.inc.ai_diagnosis}</p>
                  </div>
                )}
                {d.actions.length ? (
                  <ul className="space-y-3">
                    {d.actions.slice(0, 3).map((a, i) => (
                      <li key={i} className="rounded-xl border border-line bg-white/[.02] p-3.5 text-sm">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <code className="rounded bg-white/[.06] px-1.5 py-0.5 text-xs" dir="ltr">{a.action_id}</code>
                          <span className={`text-xs ${a.status === "executed" ? "text-emerald-400" : a.status === "failed" ? "text-red-400" : "text-amber-300"}`}>{t.status[a.status] || a.status} · {ago(a.executed_at || a.requested_at, locale, now)}</span>
                        </div>
                        {a.reason && <p className="mt-2 text-muted" dir="auto"><span className="text-faint">{t.why}: </span>{a.reason}</p>}
                        {a.output && <pre className="mt-2 max-h-24 overflow-auto rounded-lg bg-black/40 p-2 text-[11px] text-faint" dir="ltr">{a.output}</pre>}
                      </li>
                    ))}
                  </ul>
                ) : !st.inc?.ai_diagnosis && <p className="text-sm text-muted">{t.noAction}</p>}
              </Card>
            </div>

            <Card title={t.activity} className="mt-6">
              <ol className="space-y-2 text-sm">
                {d.events.slice(0, 14).map((e, i) => (
                  <li key={i} className="flex items-baseline justify-between gap-4 border-b border-line pb-2 last:border-0">
                    <span dir="auto">{fill(t.events[e.event] || e.event, { check: e.details?.check || "", action: e.details?.action || "", channel: e.details?.channel || "" })}</span>
                    <span className="shrink-0 text-xs text-faint">{ago(e.created_at, locale, now)}</span>
                  </li>
                ))}
              </ol>
            </Card>
            <p className="mt-4 text-xs text-faint">{t.note}</p>
          </>
        )}

        <div className="mt-12 flex flex-wrap items-center gap-4">
          <Link href="/login#signup" className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-2.5 text-sm font-medium text-black hover:bg-white/90">
            {t.cta}<IconArrowRight size={16} className="rtl:rotate-180" aria-hidden="true" />
          </Link>
          <Link href="/product" className="text-sm text-muted hover:text-fg">{t.how}</Link>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}

export default function LiveDemo() {
  return <I18nProvider><Inner /></I18nProvider>;
}
