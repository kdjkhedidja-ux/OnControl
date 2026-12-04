"use client";
import Link from "next/link";
import { IconArrowRight, IconMail } from "@tabler/icons-react";
import { localeHref } from "../lib/locale";
import { I18nProvider, useI18n } from "./i18n";
import { SiteFooter, SiteNav } from "./Shell";

function Paragraphs({ text }) {
  if (!text) return null;
  const list = Array.isArray(text) ? text : [text];
  return list.map((p, i) => <p key={i} className="mt-3 leading-relaxed text-muted">{p}</p>);
}

function Section({ s }) {
  const { locale } = useI18n();
  return (
    <section id={s.id} className="mx-auto max-w-[1160px] scroll-mt-6 px-6 py-10 md:px-10 md:py-14">
      <h2 className="text-2xl font-medium tracking-tight md:text-3xl">{s.title}</h2>
      <Paragraphs text={s.text} />
      {s.note && <p className="mt-4 rounded-xl border border-line bg-white/[.02] px-4 py-3 text-sm leading-relaxed text-faint">{s.note}</p>}
      {s.code && (
        <pre dir="ltr" className="mt-5 overflow-x-auto rounded-xl border border-line bg-white/[.04] p-4 font-mono text-xs leading-relaxed text-muted">{s.code}</pre>
      )}
      {s.list && (
        <ul className="mt-5 grid gap-2.5">
          {s.list.map((item, i) => (
            <li key={i} className="flex gap-3 leading-relaxed text-muted">
              <span className="mt-2.5 h-1 w-1 shrink-0 rounded-full bg-white/40" />
              <span className="min-w-0">{item}</span>
            </li>
          ))}
        </ul>
      )}
      {s.cards && (
        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          {s.cards.map((c, i) => (
            <article key={i} className="icard rounded-2xl border border-line bg-white/[.02] p-5">
              <h3 className="font-medium">{c.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{c.body}</p>
            </article>
          ))}
        </div>
      )}
      {s.faqs && (
        <div className="mt-6 grid gap-2">
          {s.faqs.map((f, i) => (
            <details key={i} className="group rounded-2xl border border-line bg-white/[.015]">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 text-sm font-medium [&::-webkit-details-marker]:hidden">
                {f.q}<span className="text-faint transition-transform group-open:rotate-45" aria-hidden="true">+</span>
              </summary>
              <p className="px-5 pb-5 text-sm leading-relaxed text-muted">{f.a}</p>
            </details>
          ))}
        </div>
      )}
      {s.links && (
        <ul className="mt-6 grid gap-2 sm:grid-cols-2">
          {s.links.map((l, i) => (
            <li key={i}>
              <Link href={localeHref(l.href, locale)} className="icard group flex items-start justify-between gap-3 rounded-xl border border-line p-4">
                <span className="min-w-0">
                  <span className="font-medium">{l.label}</span>
                  {l.desc && <span className="mt-1 block text-sm leading-relaxed text-muted">{l.desc}</span>}
                </span>
                <IconArrowRight size={16} stroke={1.8} className="mt-0.5 shrink-0 text-faint transition-colors group-hover:text-fg rtl:rotate-180" aria-hidden="true" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Cta({ cta }) {
  const { locale } = useI18n();
  if (!cta) return null;
  const external = /^(mailto:|https?:)/.test(cta.href);
  const cls = "inline-flex items-center gap-2 rounded-full bg-white px-6 py-3 text-sm font-medium text-black hover:bg-white/85";
  return (
    <div className="mx-auto max-w-[1160px] px-6 pb-16 pt-4 md:px-10 md:pb-24">
      {external
        ? <a href={cta.href} className={cls}>{cta.label}<IconArrowRight size={16} stroke={1.8} className="rtl:rotate-180" aria-hidden="true" /></a>
        : <Link href={localeHref(cta.href, locale)} className={cls}>{cta.label}<IconArrowRight size={16} stroke={1.8} className="rtl:rotate-180" aria-hidden="true" /></Link>}
    </div>
  );
}

function Inner({ doc }) {
  const { locale } = useI18n();
  const d = doc[locale] || doc.en;
  return (
    <>
      <SiteNav />
      <main>
        <section className="mx-auto max-w-[1160px] px-6 pb-2 pt-16 md:px-10 md:pt-24">
          <p className="text-xs uppercase tracking-wider text-faint">{d.eyebrow}</p>
          <h1 className="mt-3 max-w-[820px] text-4xl font-medium tracking-tight md:text-6xl">{d.title}</h1>
          <p className="mt-6 max-w-[720px] text-lg leading-relaxed text-muted">{d.lead}</p>
          {d.email && (
            <a href={`mailto:${d.email.address}`} className="icard mt-8 flex max-w-xl items-start gap-4 rounded-2xl border border-line bg-white/[.02] p-5">
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-line bg-white/[.03]">
                <IconMail size={18} stroke={1.6} aria-hidden="true" />
              </span>
              <span className="min-w-0">
                <span className="text-xs uppercase tracking-wider text-faint">{d.email.label}</span>
                <span className="mt-1 block text-lg font-medium" dir="ltr">{d.email.address}</span>
                {d.email.note && <span className="mt-1 block text-sm leading-relaxed text-muted">{d.email.note}</span>}
              </span>
            </a>
          )}
        </section>
        {d.sections.map((s) => <Section key={s.id} s={s} />)}
        <Cta cta={d.cta} />
      </main>
      <SiteFooter />
    </>
  );
}

export default function InfoPage({ doc, initialLocale = "en" }) {
  return <I18nProvider initialLocale={initialLocale}><Inner doc={doc} /></I18nProvider>;
}
