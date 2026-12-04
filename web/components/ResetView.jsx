"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { I18nProvider, useI18n } from "./i18n";
import { Button, LangSwitch, Logo, PasswordInput } from "./ui";
import { localeHref } from "../lib/locale";
import { supabase } from "../lib/supabase";

/** Landing page of the "reset password" email: the link signs the user in for recovery, then they set a new password. */
function Reset() {
  const { t, locale } = useI18n();
  const router = useRouter();
  const [state, setState] = useState("checking"); // checking | ready | invalid | saved
  const [pw, setPw] = useState({ a: "", b: "" });
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const sb = supabase();
    const hash = typeof window !== "undefined" ? window.location.hash : "";
    if (hash.includes("error")) { setState("invalid"); return; }
    const { data: sub } = sb.auth.onAuthStateChange((event, session) => {
      if (event === "PASSWORD_RECOVERY" || (session && event === "SIGNED_IN")) setState("ready");
    });
    sb.auth.getSession().then(({ data }) => {
      if (data.session) setState("ready");
      else setTimeout(() => setState((s) => (s === "checking" ? "invalid" : s)), 2500);
    });
    return () => sub.subscription.unsubscribe();
  }, []);

  const save = async (e) => {
    e.preventDefault(); setErr(null);
    if (pw.a !== pw.b) return setErr(t.auth.mismatch);
    setBusy(true);
    const { error } = await supabase().auth.updateUser({ password: pw.a });
    setBusy(false);
    if (error) return setErr(error.message);
    setState("saved");
    setTimeout(() => router.replace("/dashboard"), 1500);
  };

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex items-center justify-between px-6 py-5"><Logo href={localeHref("/", locale)} /><LangSwitch /></header>
      <main className="flex flex-1 items-center justify-center px-5 pb-20">
        <form onSubmit={save} className="card w-full max-w-sm space-y-4 p-7">
          <h1 className="text-2xl font-medium tracking-tight">{t.auth.newTitle}</h1>
          {state === "checking" && <p className="text-sm text-muted">{t.auth.checking}</p>}
          {state === "invalid" && (
            <>
              <p className="text-sm text-bad">{t.auth.linkInvalid}</p>
              <Link href="/login" className="block text-center text-sm text-fg underline-offset-4 hover:underline">{t.auth.askNew}</Link>
            </>
          )}
          {state === "ready" && (
            <>
              <PasswordInput required minLength={8} autoComplete="new-password" placeholder={t.auth.newPassword}
                value={pw.a} onChange={(e) => setPw({ ...pw, a: e.target.value })} />
              <PasswordInput required minLength={8} autoComplete="new-password" placeholder={t.auth.confirmPassword}
                value={pw.b} onChange={(e) => setPw({ ...pw, b: e.target.value })} />
              {err && <p className="text-sm text-bad">{err}</p>}
              <Button type="submit" disabled={busy} className="w-full">{t.auth.savePassword}</Button>
            </>
          )}
          {state === "saved" && <p className="text-sm text-ok">{t.auth.saved}</p>}
        </form>
      </main>
    </div>
  );
}

export default function ResetView({ initialLocale = "en" }) {
  return <I18nProvider initialLocale={initialLocale}><Reset /></I18nProvider>;
}
