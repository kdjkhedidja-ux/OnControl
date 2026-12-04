"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { LOCALES, useI18n } from "./i18n";
import { IconCheck, IconEye, IconEyeOff, IconLogout, IconTrash, IconUser, IconWorld } from "@tabler/icons-react";
import { isLocalizablePath, localizedPath, stripLocale } from "../lib/locale";
import { API_URL, supabase } from "../lib/supabase";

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
  } catch {}
}

/** The one dropdown used across the site: a pill/field button with the list anchored under it. */
export function Dropdown({ value, options, onChange, label, small = false, full = false, placeholder = "—", mono = false, mobileIcon = null }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const btn = useRef(null);
  useEffect(() => {
    if (!open) return;
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === "Escape") { setOpen(false); btn.current?.focus(); } };
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("pointerdown", close); document.removeEventListener("keydown", esc); };
  }, [open]);
  const pick = (v) => { setOpen(false); btn.current?.focus(); if (v !== value) onChange(v); };
  const current = options.find((o) => o.value === value);
  const size = small ? "px-3 py-1 text-xs" : "px-4 py-2 text-sm";
  return (
    <div ref={ref} className={`relative ${full ? "w-full" : ""}`}>
      <button ref={btn} type="button" aria-haspopup="listbox" aria-expanded={open} aria-label={label}
        onClick={() => setOpen((o) => !o)}
        className={`rounded-full border border-line-strong font-medium transition-colors hover:bg-white hover:text-black ${size} ${full ? "w-full text-start" : ""} ${mono ? "font-mono" : ""} ${open ? "bg-white text-black" : ""} ${current ? "" : "text-muted"} ${mobileIcon ? "inline-flex items-center" : ""}`}>
        {mobileIcon && <span className="sm:hidden"><mobileIcon.type size={16} stroke={1.7} aria-hidden="true" /></span>}
        <span className={`items-center gap-2.5 ${mobileIcon ? "hidden sm:inline-flex" : "inline-flex"}`} dir={current?.dir || (mono ? "ltr" : undefined)}>
          {current?.icon && <current.icon size={18} stroke={1.6} aria-hidden="true" />}{current ? current.label : placeholder}
        </span>
      </button>
      {open && (
        <ul role="listbox" aria-label={label}
          className={`absolute end-0 top-full z-50 mt-2 max-h-72 overflow-auto rounded-2xl border border-line-strong bg-[#0c0c0e] p-1 shadow-[0_12px_40px_rgb(0_0_0/.6)] ${full ? "start-0" : "min-w-[150px]"}`}>
          {options.map((o) => (
            <li key={o.value} role="option" aria-selected={o.value === value}>
              <button type="button" onClick={() => pick(o.value)} dir={o.dir || (mono ? "ltr" : undefined)}
                className={`flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2 text-start text-sm transition-colors hover:bg-white/10 ${o.value === value ? "text-fg" : "text-muted"} ${mono ? "font-mono" : ""}`}>
                <span className="flex items-center gap-2.5">{o.icon && <o.icon size={18} stroke={1.6} aria-hidden="true" />}{o.label}</span>
                {o.value === value && <IconCheck size={14} stroke={2} aria-hidden="true" />}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const LANG_OPTIONS = Object.entries(LOCALES).map(([k, v]) => ({ value: k, label: v.label, dir: v.dir }));

export function LangMenu({ value, onChange, label, small = false, mobileIcon = null }) {
  return <Dropdown value={value} options={LANG_OPTIONS} onChange={onChange} label={label} small={small} mobileIcon={mobileIcon} />;
}

export function LangSwitch() {
  const { locale, setLocale, t } = useI18n();
  const router = useRouter();
  const pathname = usePathname();

  const change = (next) => {
    setLocale(next);
    saveAlertLanguage(next);
    if (!pathname || !isLocalizablePath(pathname)) return;

    const base = stripLocale(pathname);
    const target = localizedPath(base, next);
    const suffix = typeof window !== "undefined" ? `${window.location.search}${window.location.hash}` : "";
    if (`${target}${suffix}` !== `${pathname}${suffix}`) router.push(`${target}${suffix}`);
  };

  return <LangMenu value={locale} label={t.nav.language} mobileIcon={{ type: IconWorld }} onChange={change} />;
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

/** Password field with a show/hide eye button. */
export function PasswordInput({ className = "", ...p }) {
  const { t } = useI18n();
  const [show, setShow] = useState(false);
  return (
    <div className="relative">
      <Input {...p} type={show ? "text" : "password"} className={`pe-11 [unicode-bidi:plaintext] ${className}`} />
      <button type="button" onClick={() => setShow((v) => !v)} aria-pressed={show}
        aria-label={show ? t.auth.hidePassword : t.auth.showPassword} title={show ? t.auth.hidePassword : t.auth.showPassword}
        className="absolute inset-y-0 end-0 flex w-11 items-center justify-center rounded-e-xl text-faint transition-colors hover:text-fg">
        {show ? <IconEyeOff size={18} stroke={1.6} aria-hidden="true" /> : <IconEye size={18} stroke={1.6} aria-hidden="true" />}
      </button>
    </div>
  );
}

/** Turns database limit errors ("plan_limit:http", hint = the limit) into a sentence with a link to the plans. */
export function ErrorNote({ err, className = "" }) {
  const { t } = useI18n();
  if (!err) return null;
  const text = typeof err === "string" ? err : err.message || t.app.error;
  const m = /plan_limit:(\w+)/.exec(text);
  if (!m) return <p className={`text-sm text-bad ${className}`}>{text}</p>;
  const hint = typeof err === "object" && err.hint ? Number(err.hint) : null;
  const n = m[1] === "interval" && hint ? Math.round(hint / 60) : hint;
  const sentence = (t.app.limits[m[1]] || t.app.error).replace("{n}", n ?? "");
  return (
    <p className={`text-sm text-bad ${className}`}>
      {sentence} <Link href="/dashboard/billing" className="font-medium text-fg underline underline-offset-4">{t.app.limits.upgrade}</Link>
    </p>
  );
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
  return (
    <header className="border-b border-line">
      <div className="mx-auto flex max-w-[1180px] items-center justify-between gap-3 px-4 py-4 sm:px-5">
        <Logo href="/dashboard" />
        <div className="flex items-center gap-3">
          <LangSwitch />
          <ProfileMenu />
        </div>
      </div>
    </header>
  );
}

/** Profile pill: who is signed in, their plan, sign out and account deletion (after a warning). */
export function ProfileMenu() {
  const { t } = useI18n();
  const a = t.app.account;
  const router = useRouter();
  const confirm = useConfirm();
  const [open, setOpen] = useState(false);
  const [user, setUser] = useState(null);
  const [busy, setBusy] = useState(false);
  const ref = useRef(null);
  const btn = useRef(null);
  const [plan, setPlan] = useState("free");
  useEffect(() => {
    supabase().auth.getSession().then(async ({ data }) => {
      const u = data.session?.user || null; setUser(u);
      if (u) { const { data: p } = await supabase().from("profiles").select("plan").eq("id", u.id).single(); if (p?.plan) setPlan(p.plan); }
    });
  }, []);
  useEffect(() => {
    if (!open) return;
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === "Escape") { setOpen(false); btn.current?.focus(); } };
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("pointerdown", close); document.removeEventListener("keydown", esc); };
  }, [open]);
  const email = user?.email || "";
  const name = user?.user_metadata?.full_name || email.split("@")[0] || "";

  const signOut = async () => { await supabase().auth.signOut(); router.replace("/login"); };
  const remove = async () => {
    setOpen(false);
    const ok = confirm ? await confirm(a.warning, { detail: email, danger: true, confirmLabel: a.confirm }) : window.confirm(a.warning);
    if (!ok) return;
    setBusy(true);
    try {
      const { data } = await supabase().auth.getSession();
      const r = await fetch(`${API_URL}/account/delete`, {
        method: "POST", headers: { Authorization: `Bearer ${data.session.access_token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ confirm_email: email }) });
      if (!r.ok) throw new Error();
      await supabase().auth.signOut().catch(() => {});
      window.location.href = "/?account=deleted";
    } catch {
      setBusy(false);
      if (confirm) await confirm(a.failed, { confirmLabel: "OK" }); else window.alert(a.failed);
    }
  };

  return (
    <div ref={ref} className="relative">
      <button ref={btn} type="button" aria-haspopup="menu" aria-expanded={open} aria-label={t.app.profile} disabled={busy}
        onClick={() => setOpen((o) => !o)}
        className={`inline-flex items-center gap-2 rounded-full border border-line-strong px-4 py-2 text-sm font-medium transition-colors hover:bg-white hover:text-black disabled:opacity-50 ${open ? "bg-white text-black" : ""}`}>
        <IconUser size={16} stroke={1.7} aria-hidden="true" />
        <span className="hidden sm:inline">{busy ? a.deleting : t.app.profile}</span>
      </button>
      {open && (
        <div role="menu" className="absolute end-0 top-full z-50 mt-2 w-[260px] rounded-2xl border border-line-strong bg-[#0c0c0e] p-1 shadow-[0_12px_40px_rgb(0_0_0/.6)]">
          <div className="flex items-center gap-3 px-3 py-3">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white/10 text-sm font-medium uppercase">{name.slice(0, 1)}</span>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">{name}</p>
              <p className="truncate text-xs text-faint" dir="ltr">{email}</p>
            </div>
          </div>
          <Link href="/dashboard/billing" role="menuitem" className="mx-3 mb-2 flex items-center justify-between rounded-xl border border-line px-3 py-2 text-xs hover:border-line-strong">
            <span className="text-faint">{t.app.planLink}</span>
            <span className="rounded-full bg-white/10 px-2 py-0.5 font-medium">{t.app.planNames?.[plan] || plan}</span>
          </Link>
          <div className="my-1 h-px bg-line" />
          <button type="button" role="menuitem" onClick={signOut}
            className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-start text-sm text-muted transition-colors hover:bg-white/10 hover:text-fg">
            <IconLogout size={18} stroke={1.6} className="rtl:rotate-180" aria-hidden="true" />{t.app.signout}
          </button>
          <button type="button" role="menuitem" onClick={remove}
            className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-start text-sm text-bad transition-colors hover:bg-bad/10">
            <IconTrash size={18} stroke={1.6} aria-hidden="true" />{a.delete}
          </button>
        </div>
      )}
    </div>
  );
}


/* ---------- Confirmation dialog (replaces window.confirm) ---------- */
const ConfirmCtx = createContext(null);

export function ConfirmProvider({ children }) {
  const { t } = useI18n();
  const [req, setReq] = useState(null); // { message, detail, danger, confirmLabel, resolve }
  const okRef = useRef(null);
  const ask = useCallback((message, opts = {}) => new Promise((resolve) => setReq({ message, ...opts, resolve })), []);
  const done = (v) => { req?.resolve(v); setReq(null); };
  useEffect(() => {
    if (!req) return;
    okRef.current?.focus();
    const esc = (e) => { if (e.key === "Escape") done(false); };
    document.addEventListener("keydown", esc);
    return () => document.removeEventListener("keydown", esc);
  });
  return (
    <ConfirmCtx.Provider value={ask}>
      {children}
      {req && (
        <div className="fixed inset-0 z-[100] flex items-end justify-center bg-black/70 p-4 backdrop-blur-sm sm:items-center"
          onPointerDown={(e) => { if (e.target === e.currentTarget) done(false); }}>
          <div role="alertdialog" aria-modal="true" aria-label={req.message}
            className="w-full max-w-sm rounded-[22px] border border-line-strong bg-[#0c0c0e] p-6 shadow-[0_24px_80px_rgb(0_0_0/.7)]">
            <p className="text-base font-medium leading-snug">{req.message}</p>
            {req.detail && (
              <p className="mt-3 rounded-xl border border-line bg-white/[.03] px-3 py-2 font-mono text-sm text-white/85" dir="ltr">{req.detail}</p>
            )}
            <div className="mt-6 flex gap-2">
              <Button variant="ghost" className="flex-1" onClick={() => done(false)}>{t.app.cancel}</Button>
              <button ref={okRef} type="button" onClick={() => done(true)}
                className={`inline-flex flex-1 items-center justify-center rounded-full px-4 py-2 text-sm font-medium transition-colors ${req.danger ? "bg-bad text-black hover:bg-bad/90" : "bg-white text-black hover:bg-white/90"}`}>
                {req.confirmLabel || t.app.confirm}
              </button>
            </div>
          </div>
        </div>
      )}
    </ConfirmCtx.Provider>
  );
}

export const useConfirm = () => useContext(ConfirmCtx);
