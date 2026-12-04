"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { I18nProvider, useI18n } from "./i18n";
import { Button, Input, LangSwitch, Logo, PasswordInput } from "./ui";
import { localeHref } from "../lib/locale";
import { supabase } from "../lib/supabase";
import { IconArrowLeft } from "@tabler/icons-react";

function LoginForm() {
  const { t, locale } = useI18n();
  const router = useRouter();
  const [mode, setMode] = useState("signin");
  const [form, setForm] = useState({ email: "", password: "", name: "" });
  const [consent, setConsent] = useState(false);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (typeof window !== "undefined" && window.location.hash.includes("signup")) setMode("signup");
    supabase().auth.getSession().then(({ data }) => { if (data.session) router.replace("/dashboard"); });
  }, [router]);

  useEffect(() => { setConsent(false); }, [mode]);

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setMsg(null);
    const sb = supabase();
    if (mode === "forgot") {
      const { error } = await sb.auth.resetPasswordForEmail(form.email, { redirectTo: `${window.location.origin}/reset` });
      setBusy(false);
      // Same answer whether or not the address has an account, so the form can't be used to discover users
      if (error && error.status === 429) return setMsg({ bad: true, text: t.auth.tooMany });
      return setMsg({ bad: false, text: t.auth.resetSent });
    }
    const { data, error } = mode === "signin"
      ? await sb.auth.signInWithPassword({ email: form.email, password: form.password })
      : await sb.auth.signUp({ email: form.email, password: form.password,
          options: { data: { full_name: form.name, locale }, emailRedirectTo: `${window.location.origin}/dashboard` } });
    setBusy(false);
    if (error) return setMsg({ bad: true, text: error.message });
    if (data.session) router.replace("/dashboard");
    else setMsg({ bad: false, text: t.auth.checkEmail });
  };

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex items-center justify-between px-6 py-5">
        <Logo href={localeHref("/", locale)} /><LangSwitch />
      </header>
      <main className="flex flex-1 items-center justify-center px-5 pb-20">
        <form onSubmit={submit} className="card w-full max-w-sm space-y-4 p-7">
          <div className="mb-2">
            <h1 className="text-2xl font-medium tracking-tight">{mode === "signin" ? t.auth.welcome : mode === "forgot" ? t.auth.forgotTitle : t.auth.create}</h1>
            {mode === "forgot" && <p className="mt-2 text-sm text-muted">{t.auth.forgotHelp}</p>}
          </div>
          {mode === "signup" && <Input placeholder={t.auth.name} value={form.name} onChange={set("name")} autoComplete="name" />}
          <Input type="email" required placeholder={t.auth.email} value={form.email} onChange={set("email")} autoComplete="email" />
          {mode !== "forgot" && (
            <PasswordInput required minLength={8} placeholder={t.auth.password} value={form.password} onChange={set("password")}
              autoComplete={mode === "signin" ? "current-password" : "new-password"} />
          )}
          {mode === "signin" && (
            <p className="-mt-1 text-end text-xs">
              <button type="button" className="text-muted hover:text-fg" onClick={() => { setMode("forgot"); setMsg(null); }}>{t.auth.forgot}</button>
            </p>
          )}
          {mode === "signup" && (
            <label className="flex items-start gap-2 text-xs leading-relaxed text-muted">
              <input type="checkbox" required checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-4 w-4 shrink-0 accent-white" />
              <span>
                {t.auth.agreeTo}{" "}
                <Link href={localeHref("/terms", locale)} className="text-fg underline underline-offset-2 hover:no-underline">{t.auth.terms}</Link>{" "}
                {t.auth.and}{" "}
                <Link href={localeHref("/privacy", locale)} className="text-fg underline underline-offset-2 hover:no-underline">{t.auth.privacy}</Link>.
              </span>
            </label>
          )}
          {msg && <p className={`text-sm ${msg.bad ? "text-bad" : "text-ok"}`}>{msg.text}</p>}
          <Button type="submit" disabled={busy} className="w-full">{mode === "signin" ? t.auth.signin : mode === "forgot" ? t.auth.sendReset : t.auth.signup}</Button>
          {mode !== "signup" && (
            <p className="text-center text-xs text-faint">
              <Link href={localeHref("/terms", locale)} className="hover:text-muted">{t.auth.terms}</Link>{" · "}
              <Link href={localeHref("/privacy", locale)} className="hover:text-muted">{t.auth.privacy}</Link>
            </p>
          )}
          {mode === "forgot" ? (
            <p className="text-center text-sm">
              <button type="button" className="text-fg underline-offset-4 hover:underline" onClick={() => { setMode("signin"); setMsg(null); }}>{t.auth.backToSignin}</button>
            </p>
          ) : (
          <p className="text-center text-sm text-muted">
            {mode === "signin" ? t.auth.noAccount : t.auth.haveAccount}{" "}
            <button type="button" className="text-fg underline-offset-4 hover:underline"
              onClick={() => { setMode(mode === "signin" ? "signup" : "signin"); setMsg(null); }}>
              {mode === "signin" ? t.auth.signup : t.auth.signin}
            </button>
          </p>
          )}
          <p className="text-center text-xs"><Link href={localeHref("/", locale)} className="inline-flex items-center gap-1.5 text-faint hover:text-muted"><IconArrowLeft size={14} stroke={1.8} className="rtl:rotate-180" aria-hidden="true" />{t.auth.back}</Link></p>
        </form>
      </main>
    </div>
  );
}

export default function LoginView({ initialLocale = "en" }) {
  return <I18nProvider initialLocale={initialLocale}><LoginForm /></I18nProvider>;
}
