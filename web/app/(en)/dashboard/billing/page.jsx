"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { IconArrowLeft } from "@tabler/icons-react";
import { I18nProvider, useI18n } from "../../../../components/i18n";
import { IntervalSwitch, PLAN_TEXT, PlanCards } from "../../../../components/Plans";
import { AppHeader, Button, Card, ConfirmProvider, timeAgo, useSession } from "../../../../components/ui";
import { API_URL, supabase } from "../../../../lib/supabase";

const cat = (c) => (["api", "page", "ssl"].includes(c.kind) ? "http" : c.kind === "browser" ? (c.config?.steps ? "journeys" : "browser") : null);

function Billing() {
  const { t, locale } = useI18n();
  const b = t.app.billing;
  const names = (PLAN_TEXT[locale] || PLAN_TEXT.en).names;
  const session = useSession();
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(null);
  const [msg, setMsg] = useState(null);
  const [wanted, setWanted] = useState(null);
  const [period, setPeriod] = useState("month");

  const load = useCallback(async () => {
    const sb = supabase();
    const [prof, limits, sites, checks] = await Promise.all([
      sb.from("profiles").select("plan,plan_status,plan_renews_at,plan_cancels_at_period_end,plan_interval,stripe_customer_id").eq("id", session.user.id).single(),
      sb.from("plan_limits").select("*").order("sort"),
      sb.from("sites").select("id"),
      sb.from("checks").select("kind,config,enabled"),
    ]);
    const used = { sites: sites.data?.length || 0, http: 0, browser: 0, journeys: 0 };
    for (const c of checks.data || []) { const k = cat(c); if (k && c.enabled) used[k] += 1; }
    setD({ prof: prof.data, limits: limits.data || [], used });
  }, [session]);

  useEffect(() => {
    if (!session) return;
    load();
    const q = new URLSearchParams(window.location.search);
    if (q.get("status") === "success") setMsg({ ok: true, text: b.success });
    if (q.get("status") === "cancelled") setMsg({ ok: false, text: b.cancelled });
    if (q.get("plan")) setWanted(q.get("plan"));
    if (q.get("interval") === "year") setPeriod("year");
    // The webhook may land a few seconds after the redirect: refresh a couple of times
    if (q.get("status") === "success") { const i = setInterval(load, 3000); setTimeout(() => clearInterval(i), 15000); }
  }, [session, load, b.success, b.cancelled]);

  const go = async (path, body, key) => {
    setBusy(key); setMsg(null);
    try {
      const r = await fetch(`${API_URL}${path}`, { method: "POST", headers: { Authorization: `Bearer ${session.access_token}`, "Content-Type": "application/json" },
        body: JSON.stringify(body || {}) });
      const j = await r.json().catch(() => ({}));
      if (!r.ok || !j.url) {
        const d = j.detail;
        const reason = typeof d === "object" && d ? [d.reason, d.code && `code: ${d.code}`].filter(Boolean).join(" — ") : d;
        throw Object.assign(new Error(typeof d === "string" ? d : "error"), { diag: `HTTP ${r.status}${reason ? ` · ${reason}` : ""}` });
      }
      window.location.href = j.url;
    } catch (e) {
      setMsg({ ok: false, text: e.message === "billing not configured" ? b.notReady : b.error, diag: e.diag || `${b.network}: ${e.message}` });
      setBusy(null);
    }
  };

  if (!session || !d) return <AppHeader />;
  const plan = d.prof?.plan || "free";
  const lim = d.limits.find((l) => l.plan === plan) || {};
  const comp = d.prof?.plan_status === "comp";
  const meter = (label, used, max) => (
    <div>
      <div className="flex items-baseline justify-between text-sm"><span className="text-muted">{label}</span><span className="font-mono text-xs">{used} / {max}</span></div>
      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/10">
        <div className={`h-full rounded-full ${used >= max ? "bg-bad" : "bg-ok"}`} style={{ width: `${Math.min(100, max ? (used / max) * 100 : 100)}%` }} />
      </div>
    </div>
  );

  return (
    <>
      <AppHeader />
      <main className="mx-auto max-w-[1180px] px-4 py-8 sm:px-5 sm:py-10">
        <Link href="/dashboard" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-fg"><IconArrowLeft size={16} stroke={1.7} className="rtl:rotate-180" aria-hidden="true" />{t.app.sites}</Link>
        <h1 className="mb-6 mt-4 text-3xl font-medium tracking-tight">{b.title}</h1>
        {msg && (
          <div className={`mb-4 rounded-xl border px-4 py-2 text-sm ${msg.ok ? "border-ok/30 bg-ok/10 text-ok" : "border-bad/30 bg-bad/10 text-bad"}`}>
            <p>{msg.text}</p>
            {msg.diag && <details className="mt-1.5 text-xs text-muted"><summary className="cursor-pointer select-none">{b.details}</summary>
              <p className="mt-1 break-words font-mono text-[11px]" dir="ltr">{msg.diag}</p></details>}
          </div>
        )}
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]">
          <Card title={b.current}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-2xl font-medium">{names[plan]}{d.prof?.plan_interval && <span className="ms-2 align-middle text-xs font-normal text-muted">· {d.prof.plan_interval === "year" ? b.yearly : b.monthly}</span>}</p>
                <p className="mt-1 text-xs text-muted">
                  {comp ? b.comp : d.prof?.plan_status === "past_due" ? b.pastDue
                    : d.prof?.plan_renews_at ? `${d.prof.plan_cancels_at_period_end ? b.ends : b.renews} ${new Date(d.prof.plan_renews_at).toLocaleDateString(locale)}` : b.freeNote}
                </p>
              </div>
              {d.prof?.stripe_customer_id && !comp && (
                <Button variant="ghost" disabled={busy === "portal"} onClick={() => go("/billing/portal", null, "portal")}>{b.manage}</Button>
              )}
            </div>
          </Card>
          <Card title={b.usage}>
            <div className="space-y-3">
              {meter(b.sites, d.used.sites, lim.sites)}
              {meter(b.http, d.used.http, lim.http_checks)}
              {meter(b.browser, d.used.browser, lim.browser_checks)}
              {meter(b.journeys, d.used.journeys, lim.journeys)}
            </div>
          </Card>
        </div>
        <div className="mb-4 mt-10 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-medium">{b.plans}</h2>
          <IntervalSwitch value={period} onChange={setPeriod} locale={locale} />
        </div>
        <PlanCards limits={d.limits} locale={locale} interval={period} current={plan} action={(p, mine) => mine ? (
          <p className="rounded-full border border-ok/40 px-4 py-2 text-center text-sm text-ok">{b.yourPlan}</p>
        ) : p === "free" ? null : (
          <Button className={`w-full ${wanted === p ? "ring-2 ring-ok" : ""}`} variant={p === "pro" || wanted === p ? "primary" : "ghost"}
            disabled={!!busy || comp} onClick={() => go("/billing/checkout", { plan: p, interval: period }, p)}>
            {busy === p ? b.redirecting : `${b.switch} ${names[p]}`}
          </Button>
        )} />
        <p className="mt-6 text-xs leading-relaxed text-faint">{b.legal}</p>
      </main>
    </>
  );
}

export default function Page() {
  return <I18nProvider><ConfirmProvider><Billing /></ConfirmProvider></I18nProvider>;
}
