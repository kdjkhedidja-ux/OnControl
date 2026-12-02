"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { LOCALES, useI18n } from "./i18n";
import { supabase } from "../lib/supabase";

export function Logo({ href = "/" }) {
  return (
    <Link href={href} className="flex items-center gap-2 font-medium tracking-tight" aria-label="OnControl">
      <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeWidth="2.4" />
        <path d="M5 12h4l2-4 2 8 2-4h4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span>OnControl</span>
    </Link>
  );
}

/** An explicit language change also becomes the language of alerts (account + every alert channel). */
async function saveAlertLanguage(locale) {
  try {
    const sb = supabase();
    const { data } = await sb.auth.getSession();
    const uid = data.session?.user?.id;
    if (!uid) return;
    await sb.from("profiles").update({ locale }).eq("id", uid);
    await sb.from("notification_channels").update({ locale }).not("id", "is", null); // RLS: own sites only
  } catch {}
}

export function LangSwitch() {
  const { locale, setLocale, t } = useI18n();
  return (
    <label className="relative text-sm text-muted">
      <span className="sr-only">{t.nav.language}</span>
      <select value={locale} onChange={(e) => { setLocale(e.target.value); saveAlertLanguage(e.target.value); }}
        className="cursor-pointer appearance-none rounded-full border border-line bg-transparent py-1.5 ps-3 pe-7 hover:text-fg">
        {Object.entries(LOCALES).map(([k, v]) => <option key={k} value={k} className="bg-black">{v.label}</option>)}
      </select>
      <span className="pointer-events-none absolute end-2.5 top-1/2 -translate-y-1/2 text-[10px]">▾</span>
    </label>
  );
}

export function Button({ variant = "primary", className = "", ...p }) {
  const base = "inline-flex items-center justify-center rounded-full px-4 py-2 text-sm font-medium transition-colors disabled:opacity-50";
  const v = variant === "primary" ? "bg-white text-black hover:bg-white/90"
    : variant === "danger" ? "border border-bad/40 text-bad hover:bg-bad/10"
    : "border border-line-strong hover:bg-white hover:text-black";
  return <button className={`${base} ${v} ${className}`} {...p} />;
}

export function Input(p) {
  return <input {...p} className={`w-full rounded-xl border border-line bg-white/[.03] px-3.5 py-2.5 text-sm outline-none placeholder:text-faint focus:border-white/40 ${p.className || ""}`} />;
}

export function Dot({ status }) {
  const c = status === "ok" || status === "online" ? "bg-ok" : status === "failing" || status === "offline" ? "bg-bad" : "bg-white/30";
  return <span className={`inline-block h-2 w-2 shrink-0 rounded-full ${c}`} />;
}

export function Card({ title, action, children, className = "" }) {
  return (
    <section className={`card p-5 ${className}`}>
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between gap-3">
          <h2 className="text-sm font-medium">{title}</h2>{action}
        </div>
      )}
      {children}
    </section>
  );
}

export function timeAgo(iso, locale) {
  if (!iso) return null;
  const s = Math.round((new Date(iso).getTime() - Date.now()) / 1000);
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
  const abs = Math.abs(s);
  if (abs < 60) return rtf.format(s, "second");
  if (abs < 3600) return rtf.format(Math.round(s / 60), "minute");
  if (abs < 86400) return rtf.format(Math.round(s / 3600), "hour");
  return rtf.format(Math.round(s / 86400), "day");
}

/** Redirects to /login when signed out; returns the session when signed in. */
export function useSession() {
  const router = useRouter();
  const [session, setSession] = useState(undefined);
  useEffect(() => {
    const sb = supabase();
    sb.auth.getSession().then(({ data }) => {
      if (!data.session) router.replace("/login"); else setSession(data.session);
    });
    const { data: sub } = sb.auth.onAuthStateChange((_e, s) => { if (!s) router.replace("/login"); else setSession(s); });
    return () => sub.subscription.unsubscribe();
  }, [router]);
  return session;
}

export function AppHeader() {
  const { t } = useI18n();
  const router = useRouter();
  return (
    <header className="border-b border-line">
      <div className="mx-auto flex max-w-[1180px] items-center justify-between gap-3 px-4 py-4 sm:px-5">
        <Logo href="/dashboard" />
        <div className="flex items-center gap-3">
          <LangSwitch />
          <Button variant="ghost" onClick={async () => { await supabase().auth.signOut(); router.replace("/login"); }}>
            {t.app.signout}
          </Button>
        </div>
      </div>
    </header>
  );
}
