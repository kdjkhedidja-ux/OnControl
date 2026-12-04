"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { I18nProvider, LOCALES, useI18n } from "../../../../../components/i18n";
import { AppHeader, Button, Card, ConfirmProvider, Dot, Dropdown, ErrorNote, Input, LangMenu, PasswordInput, timeAgo, useConfirm, useSession } from "../../../../../components/ui";
import { API_URL, supabase } from "../../../../../lib/supabase";
import { IconAlertTriangle, IconApi, IconArrowLeft, IconBrowser, IconRoute, IconPhoto, IconCopy, IconCheck, IconCornerDownRight, IconHash, IconMail, IconMessage,
  IconMessageCircle, IconSend, IconSparkles, IconWebhook, IconX } from "@tabler/icons-react";

const MODES = ["monitor", "approve", "auto"];

function Screenshot({ siteId, checkId, t }) {
  const [url, setUrl] = useState(null);
  const [state, setState] = useState("idle");
  const toggle = async () => {
    if (url) return setUrl(null);
    setState("loading");
    const { data } = await supabase().storage.from("screenshots").createSignedUrl(`${siteId}/${checkId}/last.jpg`, 300);
    if (data?.signedUrl) { setUrl(`${data.signedUrl}&t=${Date.now()}`); setState("idle"); } else setState("none");
  };
  return (
    <div className="mt-2">
      <button type="button" onClick={toggle} disabled={state === "none"}
        className="inline-flex items-center gap-1.5 rounded-full border border-line px-3 py-1 text-xs text-muted hover:text-fg disabled:opacity-50">
        <IconPhoto size={14} stroke={1.6} aria-hidden="true" />
        {state === "none" ? t.app.noScreenshot : url ? t.app.hideScreenshot : t.app.showScreenshot}
      </button>
      {url && <a href={url} target="_blank" rel="noreferrer"><img src={url} alt={t.app.showScreenshot}
        className="mt-2 w-full rounded-lg border border-line" /></a>}
    </div>
  );
}

const slugify = (x) => (x || "").toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);

/** The status page address as one button: a tap copies it, with a short confirmation. */
function CopyLink({ url, t }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(url); } catch {
      const el = document.createElement("textarea"); el.value = url; document.body.appendChild(el); el.select();
      document.execCommand("copy"); el.remove();
    }
    setCopied(true); setTimeout(() => setCopied(false), 1800);
  };
  return (
    <button type="button" onClick={copy} aria-label={t.app.statusPage.copy}
      className={`flex w-full items-center justify-between gap-2 rounded-xl border px-3.5 py-2.5 text-start transition-colors ${copied ? "border-ok/50 bg-ok/10" : "border-line bg-white/[.03] hover:border-line-strong"}`}>
      <span className="min-w-0 truncate font-mono text-xs text-muted" dir="ltr">{url}</span>
      <span className={`inline-flex shrink-0 items-center gap-1.5 text-xs ${copied ? "text-ok" : "text-fg"}`}>
        {copied ? <IconCheck size={15} stroke={2} aria-hidden="true" /> : <IconCopy size={15} stroke={1.7} aria-hidden="true" />}
        {copied ? t.app.statusPage.copied : t.app.statusPage.copy}
      </span>
    </button>
  );
}

/** Public status page settings: address, title and which checks visitors see (under friendly names). */
function StatusCard({ site, checks, t, onSaved }) {
  const s = t.app.statusPage;
  const [f, setF] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    setF({
      enabled: site.status_enabled, slug: site.status_slug || slugify(site.name) || "my-site", title: site.status_title || site.name,
      pub: Object.fromEntries(checks.map((c) => [c.id, { on: !!c.public_name, name: c.public_name || c.name }])),
    });
  }, [site.id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!f) return null;
  const url = `https://oncontrol.app/status/${slugify(f.slug)}`;
  const save = async (e) => {
    e.preventDefault(); setBusy(true); setMsg(null);
    const sb = supabase();
    const slug = slugify(f.slug); setF((x) => ({ ...x, slug }));
    const { error } = await sb.from("sites").update({ status_enabled: f.enabled, status_slug: slug, status_title: f.title.trim() || null }).eq("id", site.id);
    if (error) { setBusy(false); return setMsg({ bad: true, text: error.code === "23505" ? s.taken : error.code === "23514" ? s.badSlug : error.message }); }
    for (const c of checks) {
      const p = f.pub[c.id]; const want = p?.on ? (p.name.trim().slice(0, 60) || c.name) : null;
      if (want !== (c.public_name || null)) await sb.from("checks").update({ public_name: want }).eq("id", c.id);
    }
    setBusy(false); setMsg({ bad: false, text: s.saved }); onSaved();
  };
  return (
    <Card title={s.title} action={site.status_enabled && site.status_slug ? (
      <a href={`/status/${site.status_slug}`} target="_blank" rel="noreferrer" className="text-xs text-muted hover:text-fg">{s.open} ↗</a>) : null}>
      <form onSubmit={save} className="space-y-3">
        <p className="text-xs leading-relaxed text-muted">{s.help}</p>
        <label className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-line px-3.5 py-2.5 text-sm">
          {s.enable}
          <input type="checkbox" className="peer sr-only" checked={f.enabled} onChange={(e) => setF({ ...f, enabled: e.target.checked })} />
          <span className="relative h-5 w-9 shrink-0 rounded-full bg-white/15 transition-colors after:absolute after:start-0.5 after:top-0.5 after:h-4 after:w-4 after:rounded-full after:bg-white after:transition-transform peer-checked:bg-ok peer-checked:after:translate-x-4 rtl:peer-checked:after:-translate-x-4" />
        </label>
        <div>
          <p className="mb-1 text-[11px] text-faint">{s.address}</p>
          <div className="flex items-center rounded-xl border border-line bg-white/[.03] text-sm" dir="ltr">
            <span className="ps-3 text-faint">oncontrol.app/status/</span>
            <input value={f.slug} onChange={(e) => setF({ ...f, slug: e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, "-").slice(0, 40) })} required minLength={3} maxLength={40}
              className="min-w-0 flex-1 bg-transparent py-2.5 pe-3 outline-none" aria-label={s.address} />
          </div>
        </div>
        <Input value={f.title} maxLength={80} placeholder={s.pageTitle} onChange={(e) => setF({ ...f, title: e.target.value })} aria-label={s.pageTitle} />
        <div>
          <p className="mb-1.5 text-[11px] text-faint">{s.services}</p>
          <ul className="space-y-1.5">
            {checks.map((c) => {
              const p = f.pub[c.id] || { on: false, name: c.name };
              return (
                <li key={c.id} className="flex items-center gap-2.5">
                  <input type="checkbox" checked={p.on} aria-label={c.name} className="h-4 w-4 shrink-0 accent-white"
                    onChange={(e) => setF({ ...f, pub: { ...f.pub, [c.id]: { ...p, on: e.target.checked } } })} />
                  {p.on ? (
                    <Input value={p.name} maxLength={60} className="py-1.5 text-xs" aria-label={s.publicName}
                      onChange={(e) => setF({ ...f, pub: { ...f.pub, [c.id]: { ...p, name: e.target.value } } })} />
                  ) : <span className="min-w-0 truncate text-xs text-muted">{c.name} <span className="font-mono text-[10px] uppercase text-faint">{c.kind}</span></span>}
                </li>
              );
            })}
          </ul>
          <p className="mt-2 text-[11px] text-faint">{s.privacy}</p>
        </div>
        {msg && <p className={`text-xs ${msg.bad ? "text-bad" : "text-ok"}`}>{msg.text}</p>}
        <Button type="submit" variant="ghost" disabled={busy} className="w-full">{s.save}</Button>
        {f.enabled && site.status_enabled && <CopyLink url={url} t={t} />}
      </form>
    </Card>
  );
}

function StepText({ st, t }) {
  const j = t.app.journey;
  const code = (x) => <bdi dir="ltr" className="rounded-md bg-white/[.06] px-1.5 py-0.5 font-mono text-xs text-fg">{x}</bdi>;
  switch (st.action) {
    case "goto": return <>{j.open} {code(st.url)}</>;
    case "click": return <>{j.click} {code(st.target)}</>;
    case "fill": return <>{j.fill} {code(st.target)}: {code(/^vault:/.test(st.value || "") ? "••••••••" : st.value)}</>;
    case "press": return <>{j.press} {code(st.key)}</>;
    case "expect_text": return <>{j.see} {code(st.text)}</>;
    case "expect_url": return <>{j.url} {code(st.contains)}</>;
    case "wait": return <>{j.wait} {code(`${st.ms} ms`)}</>;
    default: return st.action;
  }
}
const ICON = { email: IconMail, telegram: IconSend, discord: IconMessageCircle, slack: IconHash, webhook: IconWebhook };
const LABEL = { email: "Email", telegram: "Telegram", discord: "Discord", slack: "Slack", webhook: "Webhook" };
const PH = { email: "emailAddr", discord: "discordUrl", slack: "slackUrl", webhook: "webhookUrl" };

function Site() {
  const { id } = useParams();
  const router = useRouter();
  const { t, locale } = useI18n();
  const session = useSession();
  const ask = useConfirm();
  const [d, setD] = useState(null);
  const [install, setInstall] = useState(null);
  const [copied, setCopied] = useState(false);
  const [api, setApi] = useState({ type: "api", name: "", url: "", method: "GET", expected_status: 200, description: "" });
  const [steps, setSteps] = useState(null);
  const [drafting, setDrafting] = useState(false);
  const [chan, setChan] = useState({ kind: "telegram", target: "" });
  const [err, setErr] = useState(null);
  const [fix, setFix] = useState("");
  const [fixMsg, setFixMsg] = useState(null);
  const [alertLang, setAlertLang] = useState(null);
  const [langSaved, setLangSaved] = useState(false);

  const load = useCallback(async () => {
    const sb = supabase();
    const [site, checks, results, incidents, agents, channels, policy, actions, repairs] = await Promise.all([
      sb.from("sites").select("*").eq("id", id).single(),
      sb.from("checks").select("*").eq("site_id", id).order("kind").order("name"),
      sb.from("check_results").select("check_id,detail,created_at").eq("site_id", id).order("created_at", { ascending: false }).limit(200),
      sb.from("incidents").select("*").eq("site_id", id).order("started_at", { ascending: false }).limit(40),
      sb.from("agents").select("*").eq("site_id", id).order("created_at"),
      sb.from("notification_channels").select("*").eq("site_id", id).order("created_at"),
      sb.from("remediation_policies").select("*").eq("site_id", id).single(),
      sb.from("remediation_actions").select("*").eq("site_id", id).order("requested_at", { ascending: false }).limit(10),
      sb.from("journey_repairs").select("*").eq("site_id", id).eq("status", "pending").order("created_at"),
    ]);
    if (site.error) return router.replace("/dashboard");
    const prof = await sb.from("profiles").select("locale").eq("id", (await sb.auth.getUser()).data.user?.id).single();
    if (prof.data) setAlertLang(prof.data.locale);
    const latest = {};
    for (const r of results.data || []) if (!latest[r.check_id]) latest[r.check_id] = r;
    setD({ site: site.data, checks: checks.data || [], latest, incidents: incidents.data || [], agents: agents.data || [],
           channels: channels.data || [], policy: policy.data, actions: (actions.data || []).filter((a) => a.status === "pending_approval"),
           history: (actions.data || []).filter((a) => a.status !== "pending_approval"), repairs: repairs.data || [] });
  }, [id, router]);

  useEffect(() => { if (session) { load(); const i = setInterval(load, 20000); return () => clearInterval(i); } }, [session, load]);

  const decideRepair = async (r, accept) => {
    const sb = supabase();
    if (accept) {
      const c = d.checks.find((x) => x.id === r.check_id);
      if (c?.config?.steps) {
        const steps = [...c.config.steps]; steps[r.step_index] = r.new_step;
        const { error } = await sb.from("checks").update({ config: { ...c.config, steps } }).eq("id", c.id);
        if (error) return setErr(error.message);
      }
    }
    await run(() => sb.from("journey_repairs").update({ status: accept ? "accepted" : "rejected", decided_at: new Date().toISOString() }).eq("id", r.id));
  };
  const run = async (fn) => { setErr(null); const { error } = await fn(); if (error) setErr(/plan_limit/.test(error.message) ? error : error.message); await load(); };

  const connect = async () => {
    setErr(null);
    const r = await fetch(`${API_URL}/sites/${id}/enrollment-token`, {
      method: "POST", headers: { Authorization: `Bearer ${session.access_token}` } });
    if (!r.ok) return setErr(t.app.error);
    setInstall((await r.json()).install);
  };

  const [progress, setProgress] = useState(null);
  const draftJourney = async () => {
    setErr(null); setDrafting(true); setSteps(null); setProgress(t.app.journeyOpening);
    const sb = supabase();
    // test-account values travel in their own field: the AI only ever sees {{login}} / {{password}}
    const secrets = (api.login || api.password) ? { login: api.login || "", password: api.password || "" } : null;
    const { data, error } = await sb.from("journey_drafts").insert({ site_id: id, url: api.url, description: api.description, secrets }).select("id").single();
    if (error) { setErr(error.code === "P0001" ? `${t.app.journeyFailed} (${error.message})` : t.app.journeyFailed); setDrafting(false); setProgress(null); return; }
    const started = Date.now();
    while (Date.now() - started < 300000) {
      await new Promise((r) => setTimeout(r, 2000));
      const { data: d } = await sb.from("journey_drafts").select("status,steps,progress,error").eq("id", data.id).single();
      if (!d) continue;
      if (d.status === "done") { setSteps(d.steps); break; }
      if (d.status === "failed") {
        setErr(`${t.app.journeyFailed} (${d.error})${d.steps?.length ? ` — ${t.app.journeyPartial}` : ""}`);
        if (d.steps?.length) setSteps(d.steps);
        break;
      }
      if (d.progress) setProgress(d.progress);
    }
    setDrafting(false); setProgress(null);
  };

  const addApi = (e) => {
    e.preventDefault();
    if (api.type === "journey") {
      if (!steps?.length) return draftJourney();
      // put the real values back in place of the placeholders; the database moves them into the vault on save
      const real = steps.map((st) => st.action !== "fill" ? st : { ...st,
        value: String(st.value || "").replaceAll("{{login}}", api.login || "{{login}}").replaceAll("{{password}}", api.password || "{{password}}") });
      return run(() => supabase().from("checks").insert({ site_id: id, kind: "browser", name: api.name || api.description.slice(0, 60),
        interval_seconds: 900, config: { url: api.url, steps: real } }))
        .then(() => { setSteps(null); setApi({ ...api, name: "", url: "", description: "", login: "", password: "" }); });
    }
    const row = api.type === "browser"
      ? { site_id: id, kind: "browser", name: api.name || api.url, interval_seconds: 900, config: { url: api.url } }
      : { site_id: id, kind: "api", name: api.name || api.url, interval_seconds: 120,
          config: { url: api.url, method: api.method, expected_status: Number(api.expected_status) || 200 } };
    run(() => supabase().from("checks").insert(row))
      .then(() => setApi({ type: api.type, name: "", url: "", method: "GET", expected_status: 200 }));
  };

  const addChannel = (e) => {
    e.preventDefault();
    run(() => supabase().from("notification_channels").insert({ site_id: id, kind: chan.kind, target: chan.target.trim(), locale }))
      .then(() => setChan({ ...chan, target: "" }));
  };

  const saveAlertLang = async (v) => {
    setAlertLang(v); setLangSaved(false); setErr(null);
    const { error } = await supabase().from("profiles").update({ locale: v }).eq("id", session.user.id);
    if (error) return setErr(error.message);
    setLangSaved(true); setTimeout(() => setLangSaved(false), 2500);
  };

  const connectTelegram = async () => {
    setErr(null);
    const w = window.open("", "_blank");
    const r = await fetch(`${API_URL}/sites/${id}/telegram-link`, {
      method: "POST", headers: { Authorization: `Bearer ${session.access_token}` } });
    if (!r.ok) { w?.close(); return setErr(t.app.error); }
    const { url } = await r.json();
    if (w) w.location.href = url; else window.location.href = url;
  };

  const runFix = async () => {
    if (!fix) return;
    setErr(null); setFixMsg(null);
    const r = await fetch(`${API_URL}/sites/${id}/actions`, {
      method: "POST", headers: { Authorization: `Bearer ${session.access_token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ action_id: fix.split("|")[1], agent_id: fix.split("|")[0] }) });
    if (!r.ok) return setErr(t.app.error);
    setFixMsg(t.app.fixSent); await load();
  };

  const decide = async (a, status) => {
    setErr(null);
    const r = await fetch(`${API_URL}/actions/${a.id}/decision`, {
      method: "POST", headers: { Authorization: `Bearer ${session.access_token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ approve: status === "approved" }) });
    if (!r.ok) setErr(t.app.error);
    await load();
  };

  if (!session || !d) return session ? <AppHeader /> : null;
  const { site } = d;
  const openInc = d.incidents.filter((i) => i.status === "open");

  return (
    <>
      <AppHeader />
      <main className="mx-auto max-w-[1180px] overflow-x-hidden px-4 py-8 sm:px-5 sm:py-10">
        <Link href="/dashboard" className="text-sm text-faint hover:text-muted"><span className="inline-flex items-center gap-1.5"><IconArrowLeft size={14} stroke={1.8} className="rtl:rotate-180" aria-hidden="true" />{t.app.sites}</span></Link>
        <div className="mb-8 mt-3 flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0">
            <h1 className="break-words text-2xl font-medium tracking-tight sm:text-3xl">{site.name}</h1>
            <a href={site.url} target="_blank" rel="noreferrer" className="font-mono text-sm text-faint hover:text-muted" dir="ltr">{site.url}</a>
          </div>
          <Button variant="danger" onClick={async () => (await ask(t.app.confirmDelete, { detail: site.url, danger: true, confirmLabel: t.app.delete })) &&
            supabase().from("sites").delete().eq("id", id).then(() => router.replace("/dashboard"))}>{t.app.delete}</Button>
        </div>
        {err && <div className="mb-4 rounded-xl border border-bad/30 bg-bad/10 px-4 py-2"><ErrorNote err={err} /></div>}

        {d.actions.length > 0 && (
          <Card title={<span className="flex items-center gap-2"><IconAlertTriangle size={18} stroke={1.6} aria-hidden="true" />{t.app.pending}</span>} className="mb-4 border-white/30">
            <ul className="space-y-2">
              {d.actions.map((a) => (
                <li key={a.id} className="flex flex-wrap items-center justify-between gap-3">
                  <span className="min-w-0">
                    <span className="block font-mono text-sm" dir="ltr">{a.action_id}</span>
                    {a.reason && a.reason !== "manual" && <span className="mt-0.5 flex items-start gap-1.5 text-xs text-muted"><IconSparkles size={14} stroke={1.6} className="mt-px shrink-0" aria-hidden="true" />{a.reason}</span>}
                  </span>
                  <span className="flex gap-2">
                    <Button onClick={() => decide(a, "approved")}>{t.app.approve}</Button>
                    <Button variant="ghost" onClick={() => decide(a, "rejected")}>{t.app.reject}</Button>
                  </span>
                </li>
              ))}
            </ul>
          </Card>
        )}

        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
          <div className="min-w-0 space-y-4">
            <Card title={t.app.checks}>
              <ul className="divide-y divide-line">
                {d.checks.map((c) => (
                  <li key={c.id} className="flex items-start gap-3 py-3">
                    <span className="mt-1.5"><Dot status={c.last_status} /></span>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-baseline justify-between gap-2">
                        <span className="min-w-0 truncate text-sm">{c.name}</span>
                        <span className="shrink-0 text-[11px] text-faint">{timeAgo(c.last_checked_at, locale) || t.app.never}</span>
                      </div>
                      <div className="mt-0.5 flex items-baseline justify-between gap-2">
                        <span className="shrink-0 font-mono text-[11px] uppercase text-faint">{c.kind}</span>
                        <span className="min-w-0 truncate font-mono text-xs text-muted" dir="ltr" title={d.latest[c.id]?.detail || ""}>
                          {d.latest[c.id]?.detail || "—"}
                        </span>
                      </div>
                      {d.repairs.filter((r) => r.check_id === c.id).map((r) => (
                        <div key={r.id} className="mt-2.5 rounded-xl border border-line-strong bg-white/[.03] p-3">
                          <p className="flex items-center gap-1.5 text-xs font-medium"><IconSparkles size={14} stroke={1.6} aria-hidden="true" />{t.app.repair.title.replace("{n}", r.step_index + 1)}</p>
                          <div className="mt-2 space-y-1 text-xs leading-6">
                            <p className="text-faint line-through decoration-faint/60"><StepText st={r.old_step} t={t} /></p>
                            <p className="text-fg"><StepText st={r.new_step} t={t} /></p>
                          </div>
                          {r.reason && <p className="mt-1.5 text-[11px] text-muted">{r.reason}</p>}
                          <p className="mt-1.5 text-[11px] text-faint">{t.app.repair.help}</p>
                          <div className="mt-2.5 flex gap-2">
                            <Button className="px-3 py-1 text-xs" onClick={() => decideRepair(r, true)}>{t.app.repair.accept}</Button>
                            <Button variant="ghost" className="px-3 py-1 text-xs" onClick={() => decideRepair(r, false)}>{t.app.repair.reject}</Button>
                          </div>
                        </div>
                      ))}
                    </div>
                    <button type="button" aria-label={t.app.deleteCheck} title={t.app.deleteCheck}
                      className="-me-1 shrink-0 rounded-full px-1.5 py-0.5 text-xs text-faint hover:text-bad"
                      onClick={async () => (await ask(t.app.confirmDeleteCheck, { detail: c.name, danger: true, confirmLabel: t.app.deleteCheck })) && run(() => supabase().from("checks").delete().eq("id", c.id))}><IconX size={14} stroke={1.8} aria-hidden="true" /></button>
                  </li>
                ))}
              </ul>
              <form onSubmit={addApi} className="mt-4 space-y-2 border-t border-line pt-4">
                <Dropdown full value={api.type} label={t.app.checkType} onChange={(v) => setApi({ ...api, type: v })}
                  options={[{ value: "api", label: t.app.typeApi, icon: IconApi }, { value: "browser", label: t.app.typeBrowser, icon: IconBrowser },
                            { value: "journey", label: t.app.typeJourney, icon: IconRoute }]} />
                {api.type === "browser" && <p className="text-xs text-muted">{t.app.browserHelp}</p>}
                {api.type === "journey" && <p className="text-xs text-muted">{t.app.journeyHelp}</p>}
                <div className={`grid gap-2 ${api.type === "api" ? "sm:grid-cols-[1fr_2fr_100px_80px]" : "sm:grid-cols-[1fr_2fr]"}`}>
                  <Input placeholder={t.app.checkName} value={api.name} onChange={(e) => setApi({ ...api, name: e.target.value })} />
                  <Input required dir="ltr" placeholder={api.type === "api" ? `${site.url}/api/health` : site.url} value={api.url}
                    onChange={(e) => { setApi({ ...api, url: e.target.value }); setSteps(null); }} />
                  {api.type === "api" && (
                    <>
                      <Dropdown full value={api.method} label={t.app.method} onChange={(v) => setApi({ ...api, method: v })}
                        options={["GET", "POST", "HEAD", "PUT"].map((m) => ({ value: m, label: m }))} />
                      <Input type="number" aria-label={t.app.expected} value={api.expected_status} onChange={(e) => setApi({ ...api, expected_status: e.target.value })} />
                    </>
                  )}
                </div>
                {api.type === "journey" && (
                  <>
                    <textarea required rows={3} value={api.description} placeholder={t.app.journeyPlaceholder}
                      onChange={(e) => { setApi({ ...api, description: e.target.value }); setSteps(null); }}
                      className="w-full resize-y rounded-xl border border-line bg-white/[.03] px-3.5 py-2.5 text-sm outline-none placeholder:text-faint focus:border-white/40" />
                    <div className="grid gap-2 sm:grid-cols-2">
                      <Input autoComplete="off" value={api.login || ""} placeholder={t.app.journeyLogin} aria-label={t.app.journeyLogin}
                        onChange={(e) => { setApi({ ...api, login: e.target.value }); setSteps(null); }} />
                      <PasswordInput autoComplete="new-password" value={api.password || ""} placeholder={t.app.journeyPassword} aria-label={t.app.journeyPassword}
                        onChange={(e) => { setApi({ ...api, password: e.target.value }); setSteps(null); }} />
                    </div>
                    <p className="text-xs leading-relaxed text-faint">{t.app.journeyAccountHint}</p>
                    {drafting && progress && (
                      <p className="flex items-center gap-2 rounded-xl border border-line px-3 py-2.5 text-xs text-muted">
                        <span className="h-2 w-2 shrink-0 animate-pulse rounded-full bg-fg" /><span className="min-w-0 break-words">{progress}</span>
                      </p>
                    )}
                    {steps && (
                      <div className="rounded-xl border border-line p-3">
                        <p className="mb-2 text-xs text-faint">{t.app.journeySteps}</p>
                        <ol className="space-y-1.5">
                          {steps.map((st, n) => (
                            <li key={n} className="flex items-start justify-between gap-2 text-sm">
                              <span className="flex min-w-0 gap-2"><span className="shrink-0 font-mono text-xs text-faint">{n + 1}.</span>
                                <span className="min-w-0 break-words leading-7">{<StepText st={st} t={t} />}</span></span>
                              <button type="button" aria-label="remove" className="shrink-0 rounded-full p-1 text-faint hover:text-bad"
                                onClick={() => setSteps(steps.filter((_, k) => k !== n))}><IconX size={14} stroke={1.8} aria-hidden="true" /></button>
                            </li>
                          ))}
                        </ol>
                        {steps.some((st) => st.action === "fill") && <p className="mt-3 text-[11px] text-faint">{t.app.journeyTestAccount}</p>}
                      </div>
                    )}
                  </>
                )}
                <Button type="submit" variant="ghost" className="w-full" disabled={drafting}>
                  {api.type === "api" ? t.app.addApi : api.type === "browser" ? t.app.addBrowser
                    : drafting ? t.app.journeyDrafting : steps?.length ? t.app.journeySave : t.app.journeyGenerate}
                </Button>
              </form>
            </Card>

            <Card title={<span className="flex items-center gap-2">{t.app.incidents}
                {d.incidents.some((i) => !i.parent_id) && <span className="rounded-full bg-white/10 px-2 py-0.5 font-mono text-[11px] text-muted">{d.incidents.filter((i) => !i.parent_id).length}</span>}</span>}>
              {d.incidents.length === 0 ? <p className="text-sm text-muted">{t.app.noIncidents}</p> : (
                <ul className="scroll-panel -me-2 max-h-[min(560px,60vh)] space-y-3 overflow-y-auto overscroll-contain pe-2" tabIndex={0} aria-label={t.app.incidents}>
                  {d.incidents.filter((i) => !i.parent_id).map((i) => (
                    <li key={i.id} className="rounded-xl border border-line p-3">
                      <div className="flex items-center justify-between gap-3">
                        <span className="flex min-w-0 items-start gap-2 text-sm break-words"><span className="mt-1.5"><Dot status={i.status === "open" ? "failing" : "ok"} /></span><span className="min-w-0">{i.title}</span></span>
                        <span className="shrink-0 text-xs text-faint">{i.status === "open" ? t.app.open_ : t.app.resolved} · {timeAgo(i.started_at, locale)}</span>
                      </div>
                      {i.status === "open" && d.checks.find((c) => c.id === i.check_id)?.kind === "browser" && <Screenshot siteId={id} checkId={i.check_id} t={t} />}
                      {i.ai_diagnosis && <p className="mt-2 flex items-start gap-1.5 whitespace-pre-line break-words text-xs leading-relaxed text-muted"><IconSparkles size={14} stroke={1.6} className="mt-0.5 shrink-0" aria-hidden="true" /><span className="min-w-0">{i.ai_diagnosis}</span></p>}
                      {d.incidents.some((c) => c.parent_id === i.id) && (
                        <div className="mt-2 border-t border-line pt-2">
                          <p className="mb-1 text-[11px] text-faint">{t.app.alsoAffected}</p>
                          {d.incidents.filter((c) => c.parent_id === i.id).map((c) => (
                            <p key={c.id} className="flex items-center gap-2 text-xs text-muted">
                              <IconCornerDownRight size={14} stroke={1.6} className="shrink-0 rtl:-scale-x-100" aria-hidden="true" /><Dot status={c.status === "open" ? "failing" : "ok"} />{c.title}
                            </p>
                          ))}
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          <div className="min-w-0 space-y-4">
            <Card title={t.app.server}>
              {d.agents.length === 0 && <p className="mb-4 text-sm text-muted">{t.app.noAgent}</p>}
              <ul className="mb-4 space-y-2">
                {d.agents.map((a) => (
                  <li key={a.id} className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-2"><Dot status={a.status} /><span dir="ltr">{a.hostname || a.id.slice(0, 8)}</span></span>
                    <span className="text-xs text-faint">{t.app[a.status === "pending" ? "pendingAgent" : a.status] || a.status}</span>
                  </li>
                ))}
              </ul>
              {(() => {
                // each option is one action on one server, so a fix always goes to the server you picked
                const online = d.agents.filter((a) => a.status === "online");
                const acts = online.flatMap((a) => Object.keys(a.actions || {}).sort().map((k) => ({
                  value: `${a.id}|${k}`, label: online.length > 1 ? `${k} · ${a.hostname || a.id.slice(0, 8)}` : k })));
                return acts.length > 0 && (
                  <div className="mb-4 border-b border-line pb-4">
                    <p className="mb-2 text-xs text-faint">{t.app.runFix}</p>
                    <div className="flex gap-2">
                      <div className="min-w-0 flex-1">
                        <Dropdown full mono value={fix} label={t.app.runFix} onChange={setFix} options={acts} />
                      </div>
                      <Button variant="ghost" disabled={!fix} onClick={async () => (await ask(t.app.runConfirm, { detail: acts.find((o) => o.value === fix)?.label || fix, confirmLabel: t.app.run })) && runFix()}>{t.app.run}</Button>
                    </div>
                    {fixMsg && <p className="mt-2 text-xs text-ok">{fixMsg}</p>}
                  </div>
                );
              })()}
              {install ? (
                <div>
                  <p className="mb-2 text-xs text-muted">{t.app.tokenNote}</p>
                  <div className="flex items-start gap-2 rounded-xl border border-line bg-white/[.03] p-3" dir="ltr">
                    <code className="flex-1 break-all font-mono text-[11px] text-white/85">{install}</code>
                    <button type="button" className="shrink-0 rounded-full border border-line-strong px-2.5 py-0.5 text-xs hover:bg-white hover:text-black"
                      onClick={() => { navigator.clipboard.writeText(install); setCopied(true); setTimeout(() => setCopied(false), 1500); }}>
                      {copied ? t.app.copied : t.app.copy}
                    </button>
                  </div>
                </div>
              ) : <Button variant="ghost" className="w-full" onClick={connect}>{t.app.connect}</Button>}
            </Card>

            <Card title={t.app.ai}>
              <div className="space-y-2">
                {MODES.map((m) => (
                  <label key={m} className={`flex cursor-pointer gap-3 rounded-xl border p-3 ${d.policy?.mode === m ? "border-white/50 bg-white/[.04]" : "border-line"}`}>
                    <input type="radio" name="mode" className="mt-1 accent-white" checked={d.policy?.mode === m}
                      onChange={() => run(() => supabase().from("remediation_policies").update({ mode: m, updated_at: new Date().toISOString() }).eq("site_id", id))} />
                    <span>
                      <span className="block text-sm font-medium">{t.app.modes[m]}</span>
                      <span className="block text-xs text-muted">{t.app.modesHelp[m]}</span>
                    </span>
                  </label>
                ))}
              </div>
              {d.history.length > 0 && (
                <div className="mt-4 border-t border-line pt-3">
                  <p className="mb-2 text-xs text-faint">{t.app.fixHistory}</p>
                  <ul className="space-y-1.5">
                    {d.history.map((a) => (
                      <li key={a.id} className="flex items-center justify-between gap-2 text-xs">
                        <span className="font-mono" dir="ltr">{a.action_id}</span>
                        <span className={a.status === "executed" ? "text-ok" : a.status === "failed" ? "text-bad" : "text-faint"}>
                          {t.app.fixStatus[a.status] || a.status} · {timeAgo(a.requested_at, locale)}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </Card>

            <Card title={t.app.alerts}>
              <ul className="mb-3 space-y-2">
                {d.channels.map((c) => (
                  <li key={c.id} className="flex items-center justify-between gap-2 text-sm">
                    <span className="flex min-w-0 items-center gap-2.5">
                      {(() => { const I = ICON[c.kind] || IconMessage; return <I size={18} stroke={1.6} className="shrink-0 text-muted" aria-hidden="true" />; })()}
                      <span className="truncate" dir="ltr">{c.kind === "email" ? c.target : c.kind === "telegram" ? "Telegram" : `${LABEL[c.kind] || c.kind} · …${c.target.slice(-6)}`}{c.enabled === false ? " (off)" : ""}</span>
                    </span>
                    <button className="shrink-0 rounded-full p-1 text-faint hover:text-bad" aria-label="remove"
                      onClick={() => run(() => supabase().from("notification_channels").delete().eq("id", c.id))}><IconX size={14} stroke={1.8} aria-hidden="true" /></button>
                  </li>
                ))}
              </ul>
              {alertLang && (
                <div className="mb-3 flex items-center justify-between gap-3 border-b border-line pb-3 text-xs text-muted">
                  <span>{t.app.alertLanguage}{langSaved && <IconCheck size={14} stroke={2} className="ms-2 inline text-ok" aria-hidden="true" />}</span>
                  <LangMenu small value={alertLang} label={t.app.alertLanguage} onChange={saveAlertLang} />
                </div>
              )}
              <form onSubmit={addChannel} className="space-y-2">
                <Dropdown full value={chan.kind} label={t.app.alerts} onChange={(v) => setChan({ kind: v, target: "" })}
                  options={["telegram", "email", "discord", "slack", "webhook"].map((k) => ({ value: k, label: LABEL[k], icon: ICON[k] }))} />
                {chan.kind === "telegram" ? (
                  <>
                    <p className="text-xs text-muted">{t.app.telegramHelp}</p>
                    <Button type="button" className="w-full" onClick={connectTelegram}>{t.app.connectTelegram}</Button>
                  </>
                ) : (
                  <>
                    <Input required dir="ltr" placeholder={t.app[PH[chan.kind]]} type={chan.kind === "email" ? "email" : "url"}
                      value={chan.target} onChange={(e) => setChan({ ...chan, target: e.target.value })} />
                    <Button type="submit" variant="ghost" className="w-full">{t.app.addChannel}</Button>
                  </>
                )}
              </form>
            </Card>
            <StatusCard site={d.site} checks={d.checks} t={t} onSaved={load} />
          </div>
        </div>
      </main>
    </>
  );
}

export default function Page() {
  return <I18nProvider><ConfirmProvider><Site /></ConfirmProvider></I18nProvider>;
}
