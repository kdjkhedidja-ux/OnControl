"use client";
import Link from "next/link";
import {
  IconArrowDown, IconArrowRight, IconBrowser, IconCalendarTime, IconDatabase, IconHash, IconMail, IconMessageCircle,
  IconSend, IconServer2, IconShieldCheck, IconSparkles, IconWebhook, IconWorld,
} from "@tabler/icons-react";
import { PRODUCT } from "../content/product";
import { I18nProvider, useI18n } from "./i18n";
import { DataTable, SiteFooter, SiteNav } from "./Shell";

const ALLOWLIST = `{
  "restart_nginx": "systemctl restart nginx",
  "restart_mysql": "systemctl restart mysql",
  "restart_php_fpm": "systemctl restart 'php*-fpm'"
}`;

function Box({ icon: Icon, title, sub, tone = "" }) {
  return (
    <div className={`flex items-start gap-3 rounded-xl border border-line bg-white/[.02] p-3.5 ${tone}`}>
      <Icon size={20} stroke={1.5} className="mt-0.5 shrink-0 text-muted" aria-hidden="true" />
      <div className="min-w-0 break-words [hyphens:auto]">
        <p className="text-sm font-medium">{title}</p>
        {sub && <p className="mt-0.5 text-xs leading-snug text-faint">{sub}</p>}
      </div>
    </div>
  );
}

/** Arrow that points across on wide screens and down on phones; flips in right-to-left languages. */
function Flow({ label, back = false }) {
  return (
    <div className="flex items-center justify-center gap-2 py-1 xl:flex-col xl:py-0">
      <IconArrowDown size={16} stroke={1.6} className={`text-faint xl:hidden ${back ? "rotate-180" : ""}`} aria-hidden="true" />
      <IconArrowRight size={16} stroke={1.6} className={`hidden text-faint xl:block ${back ? "rotate-180 rtl:rotate-0" : "rtl:rotate-180"}`} aria-hidden="true" />
      <span className="max-w-[9rem] text-center text-[11px] leading-tight text-faint">{label}</span>
    </div>
  );
}

function Group({ title, children, accent = false }) {
  return (
    <div className={`rounded-2xl border p-4 ${accent ? "border-line-strong bg-white/[.03]" : "border-line"}`}>
      <p className="mb-3 text-xs uppercase tracking-wider text-faint">{title}</p>
      <div className="grid gap-2.5">{children}</div>
    </div>
  );
}

function Architecture({ a }) {
  return (
    <div className="grid items-center gap-3 xl:grid-cols-[minmax(0,1fr)_auto_minmax(0,1.5fr)_auto_minmax(0,0.9fr)]">
      <Group title={a.infra}>
        <Box icon={IconWorld} title={a.site} sub={a.siteSub} />
        <Box icon={IconServer2} title={a.server} sub={a.serverSub} />
      </Group>
      <div className="grid gap-1 xl:gap-4">
        <Flow label={a.toSite} back />
        <Flow label={a.fromAgent} />
      </div>
      <Group title={a.cloud} accent>
        <div className="grid gap-2.5 sm:grid-cols-2">
          <Box icon={IconCalendarTime} title={a.sched} sub={a.schedSub} />
          <Box icon={IconBrowser} title={a.browser} sub={a.browserSub} />
          <Box icon={IconSparkles} title={a.ai} sub={a.aiSub} />
          <Box icon={IconDatabase} title={a.db} sub={a.dbSub} />
        </div>
      </Group>
      <Flow label={a.toAlerts} />
      <Group title={a.alerts}>
        {[[IconMail, "Email"], [IconSend, "Telegram"], [IconMessageCircle, "Discord"], [IconHash, "Slack"], [IconWebhook, "Webhook"]].map(([I, n]) => (
          <div key={n} className="flex items-center gap-2.5 text-sm text-muted"><I size={16} stroke={1.6} aria-hidden="true" />{n}</div>
        ))}
      </Group>
    </div>
  );
}

function Section({ id, title, text, children }) {
  return (
    <section id={id} className="mx-auto max-w-[1240px] scroll-mt-6 px-6 py-14 md:px-10 md:py-20">
      <h2 className="text-2xl font-medium tracking-tight md:text-3xl">{title}</h2>
      {text && <p className="mt-3 max-w-[680px] leading-relaxed text-muted">{text}</p>}
      <div className="mt-8">{children}</div>
    </section>
  );
}

function Inner() {
  const { locale } = useI18n();
  const p = PRODUCT[locale] || PRODUCT.en;
  return (
    <>
      <SiteNav />
      <main>
        <section className="mx-auto max-w-[1240px] px-6 pb-6 pt-16 md:px-10 md:pt-24">
          <p className="text-xs uppercase tracking-wider text-faint">{p.eyebrow}</p>
          <h1 className="mt-3 max-w-[820px] text-4xl font-medium tracking-tight md:text-6xl">{p.title}</h1>
          <p className="mt-6 max-w-[720px] text-lg leading-relaxed text-muted">{p.lead}</p>
        </section>

        <Section id="architecture" title={p.archTitle} text={p.archText}>
          <Architecture a={p.arch} />
        </Section>

        <Section id="checks" title={p.checksTitle}>
          <DataTable rows={[p.checksHead, ...p.checks]} mono={2} />
        </Section>

        <Section id="incidents" title={p.incTitle} text={p.incText}>
          <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            {p.inc.map((s, i) => (
              <li key={i} className="relative rounded-2xl border border-line p-4">
                <span className="flex h-7 w-7 items-center justify-center rounded-full border border-line-strong font-mono text-xs">{i + 1}</span>
                <p className="mt-3 text-sm font-medium">{s.h}</p>
                <p className="mt-1.5 text-xs leading-relaxed text-muted">{s.p}</p>
                {i < p.inc.length - 1 && (
                  <IconArrowRight size={14} stroke={1.6} aria-hidden="true"
                    className="absolute -end-[11px] top-1/2 hidden -translate-y-1/2 rounded-full bg-ink text-faint lg:block rtl:rotate-180" />
                )}
              </li>
            ))}
          </ol>
        </Section>

        <Section id="repair" title={p.fixTitle} text={p.fixText}>
          <div className="flex flex-col items-stretch gap-2 md:flex-row md:items-center">
            {p.fixFlow.map((f, i) => (
              <div key={i} className="contents">
                <div className="flex-1 rounded-full border border-line px-4 py-2.5 text-center text-sm">{f}</div>
                {i < p.fixFlow.length - 1 && (
                  <>
                    <IconArrowDown size={16} stroke={1.6} className="mx-auto text-faint md:hidden" aria-hidden="true" />
                    <IconArrowRight size={16} stroke={1.6} className="hidden shrink-0 text-faint md:block rtl:rotate-180" aria-hidden="true" />
                  </>
                )}
              </div>
            ))}
          </div>
          <div className="mt-6 grid gap-3 md:grid-cols-3">
            {p.modes.map((m, i) => (
              <div key={m.h} className={`rounded-2xl border p-5 ${i === 1 ? "border-line-strong bg-white/[.03]" : "border-line"}`}>
                <p className="font-medium">{m.h}</p>
                <p className="mt-2 text-sm leading-relaxed text-muted">{m.p}</p>
              </div>
            ))}
          </div>
          <div className="mt-6 rounded-2xl border border-line p-5">
            <p className="font-medium">{p.allowTitle}</p>
            <p className="mt-2 text-sm text-muted">{p.allowText}</p>
            <pre dir="ltr" className="mt-4 overflow-x-auto rounded-xl bg-white/[.04] p-4 font-mono text-xs leading-relaxed text-muted">{ALLOWLIST}</pre>
          </div>
        </Section>

        <Section id="start" title={p.startTitle}>
          <ol className="grid gap-3 md:grid-cols-5">
            {p.start.map((s, i) => (
              <li key={i} className="rounded-2xl border border-line p-4">
                <span className="font-mono text-xs text-faint">0{i + 1}</span>
                <p className="mt-2 text-sm font-medium">{s.h}</p>
                <p className="mt-1.5 text-xs leading-relaxed text-muted">{s.p}</p>
              </li>
            ))}
          </ol>
        </Section>

        <Section id="security" title={p.secTitle}>
          <ul className="grid gap-3 md:grid-cols-2">
            {p.sec.map((s) => (
              <li key={s} className="flex items-start gap-3 rounded-xl border border-line p-4 text-sm text-muted">
                <IconShieldCheck size={18} stroke={1.5} className="mt-0.5 shrink-0 text-fg" aria-hidden="true" />{s}
              </li>
            ))}
          </ul>
          <Link href="/login#signup" className="mt-10 inline-flex items-center gap-2 rounded-full bg-white px-6 py-3 text-sm font-medium text-black hover:bg-white/85">
            {p.cta} <IconArrowRight size={16} stroke={1.8} className="rtl:rotate-180" aria-hidden="true" />
          </Link>
        </Section>
      </main>
      <SiteFooter />
    </>
  );
}

export default function Product() {
  return <I18nProvider><Inner /></I18nProvider>;
}
