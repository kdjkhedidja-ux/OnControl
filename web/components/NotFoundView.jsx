"use client";
import Link from "next/link";
import { useEffect } from "react";
import { IconArrowRight } from "@tabler/icons-react";
import { I18nProvider, useI18n } from "./i18n";
import { SiteFooter, SiteNav } from "./Shell";
import { localeHref } from "../lib/locale";
import { NOT_FOUND } from "../content/notFound";

function Inner() {
  const { locale } = useI18n();
  const c = NOT_FOUND[locale] || NOT_FOUND.en;
  useEffect(() => { document.title = c.metaTitle; }, [c.metaTitle]);
  return (
    <div className="min-h-screen">
      <SiteNav />
      <main className="mx-auto flex max-w-[1160px] flex-col items-center px-6 py-20 text-center md:px-10 md:py-28">
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-faint">{c.code}</p>
        <h1 className="mt-4 max-w-3xl text-4xl font-medium tracking-tight md:text-6xl">{c.title}</h1>
        <p className="mt-4 max-w-xl leading-relaxed text-muted">{c.body}</p>
        <Link href={localeHref("/", locale)} className="mt-8 inline-flex items-center gap-2 rounded-full bg-white px-6 py-3 text-sm font-medium text-black hover:bg-white/85">
          {c.home}<IconArrowRight size={16} stroke={1.8} className="rtl:rotate-180" aria-hidden="true" />
        </Link>
        <div className="mt-14 w-full max-w-2xl">
          <p className="text-xs uppercase tracking-wider text-faint">{c.linksTitle}</p>
          <ul className="mt-4 grid gap-2 sm:grid-cols-2">
            {c.links.map((l) => (
              <li key={l.href}>
                <Link href={localeHref(l.href, locale)} className="icard flex items-center justify-between gap-3 rounded-xl border border-line px-4 py-3 text-sm hover:border-line-strong">
                  <span>{l.label}</span>
                  <IconArrowRight size={15} stroke={1.8} className="shrink-0 text-faint rtl:rotate-180" aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}

export default function NotFoundView({ initialLocale = "en" }) {
  return <I18nProvider initialLocale={initialLocale}><Inner /></I18nProvider>;
}
