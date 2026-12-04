"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { I18nProvider, useI18n } from "../../../components/i18n";
import { AppHeader, Button, Card, ConfirmProvider, Dot, ErrorNote, Input, useSession } from "../../../components/ui";
import { supabase } from "../../../lib/supabase";

function normalizeUrl(u) {
  u = u.trim();
  if (!/^https?:\/\//i.test(u)) u = "https://" + u;
  return new URL(u).toString().replace(/\/$/, "");
}

function Sites() {
  const { t, locale } = useI18n();
  const session = useSession();
  const [sites, setSites] = useState(null);
  const [form, setForm] = useState({ name: "", url: "" });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);

  const load = useCallback(async () => {
    const { data } = await supabase().from("sites")
      .select("id,name,url,created_at,checks(last_status),incidents(status)").order("created_at");
    setSites(data || []);
  }, []);

  useEffect(() => { if (session) { load(); const i = setInterval(load, 30000); return () => clearInterval(i); } }, [session, load]);

  const add = async (e) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try {
      const url = normalizeUrl(form.url);
      const host = new URL(url).hostname;
      const sb = supabase();
      const { data: site, error } = await sb.from("sites")
        .insert({ owner_id: session.user.id, name: form.name || host, url }).select().single();
      if (error) throw error;
      const checks = [{ site_id: site.id, kind: "page", name: "Home page", config: { url }, interval_seconds: 300 }];
      if (url.startsWith("https://")) checks.push({ site_id: site.id, kind: "ssl", name: "SSL certificate", config: { host }, interval_seconds: 3600 });
      checks.push({ site_id: site.id, kind: "browser", name: "Home page (browser)", config: { url }, interval_seconds: 900 });
      for (const c of checks) await sb.from("checks").insert(c);
      await sb.from("notification_channels").insert({ site_id: site.id, kind: "email", target: session.user.email, locale });
      setForm({ name: "", url: "" });
      await load();
    } catch (e2) { setErr(e2.code === "P0001" || /plan_limit/.test(e2.message || "") ? e2 : (e2.message || t.app.error)); }
    setBusy(false);
  };

  if (!session) return null;
  return (
    <>
      <AppHeader />
      <main className="mx-auto max-w-[1180px] overflow-x-hidden px-4 py-8 sm:px-5 sm:py-10">
        <h1 className="mb-8 text-3xl font-medium tracking-tight">{t.app.sites}</h1>
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]">
          <div className="min-w-0 space-y-3">
            {sites?.length === 0 && <div className="card p-8 text-center text-sm text-muted">{t.app.empty}</div>}
            {sites?.map((s) => {
              const failing = s.checks.some((c) => c.last_status === "failing");
              const pending = s.checks.every((c) => c.last_status === "unknown");
              const st = failing ? "failing" : pending ? "unknown" : "ok";
              const open = s.incidents.filter((i) => i.status === "open").length;
              return (
                <Link key={s.id} href={`/dashboard/site/${s.id}`} className="card flex items-center justify-between gap-4 p-5 hover:border-line-strong">
                  <div className="flex min-w-0 items-center gap-3">
                    <Dot status={st} />
                    <div className="min-w-0">
                      <p className="truncate font-medium">{s.name}</p>
                      <p className="truncate font-mono text-xs text-faint" dir="ltr">{s.url}</p>
                    </div>
                  </div>
                  <div className="shrink-0 text-end text-sm">
                    <p className={failing ? "text-bad" : "text-muted"}>{t.app.status[st]}</p>
                    <p className="text-xs text-faint">{s.checks.length} {t.app.checks.toLowerCase()} · {open} {t.app.incidents.toLowerCase()}</p>
                  </div>
                </Link>
              );
            })}
          </div>
          <div className="space-y-4">
          <Card title={t.app.addSite}>
            <form onSubmit={add} className="space-y-3">
              <Input placeholder={t.app.siteName} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              <Input required dir="ltr" placeholder="https://example.com" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} />
              <ErrorNote err={err} />
              <Button type="submit" disabled={busy} className="w-full">{busy ? t.app.adding : t.app.add}</Button>
            </form>
          </Card>
          </div>
        </div>
      </main>
    </>
  );
}

export default function Page() {
  return <I18nProvider><ConfirmProvider><Sites /></ConfirmProvider></I18nProvider>;
}
