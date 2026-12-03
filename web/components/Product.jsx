"use client";
import Link from "next/link";
import {
  IconArrowRight, IconBrowser, IconCalendarTime, IconDatabase, IconHash, IconMail, IconMessageCircle,
  IconSend, IconServer2, IconShieldCheck, IconSparkles, IconWebhook, IconWorld,
} from "@tabler/icons-react";
import { PRODUCT } from "../content/product";
import { I18nProvider, useI18n } from "./i18n";
import { DataTable, SiteFooter, SiteNav } from "./Shell";
import { Wire } from "./Motion";

const ALLOWLIST = `{
  "restart_nginx": "systemctl restart nginx",
  "restart_mysql": "systemctl restart mysql",
  "restart_php_fpm": "systemctl restart 'php*-fpm'"
}`;

function Box({ icon: Icon, title, sub }) {
  return (
    <div className="icard flex items-start gap-3 rounded-xl border border-line bg-white/[.02] p-3.5">
      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg border border-line bg-white/[.03]">
        <Icon size={17} stroke={1.5} className="text-fg/80" aria-hidden="true" />
      </span>
      <div className="min-w-0 break-words [hyphens:auto]">
        <p className="text-sm font-medium">{title}</p>
        {sub && <p className="mt-0.5 text-xs leading-snug text-faint">{sub}</p>}
      </div>
    </div>
  );
}

function Group({ title, children, accent = false, live = false }) {
  return (
    <div className={`relative rounded-2xl border p-4 ${accent ? "border-line-strong bg-white/[.03] shadow-[0_0_60px_-20px_rgb(255_255_255/.15)]" : "border-line"}`}>
      <p className="mb-3 flex items-center gap-2 text-xs uppercase tracking-wider text-faint">
        {live && <span className="relative flex h-1.5 w-1.5"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok/60 motion-reduce:hidden" /><span className="relative h-1.5 w-1.5 rounded-full bg-ok" /></span>}
        {title}
      </p>
      <div className="grid gap-2.5">{children}</div>
    </div>
  );
}

/** Two-way link between the customer's infrastructure and the cloud: checks go out, heartbeats come in. */
function Link2({ a }) {
  return (
    <>
      <div className="flex justify-center gap-10 py-1 xl:hidden">
        <Wire rev label={a.toSite} />
        <Wire label={a.fromAgent} />
      </div>
      <div className="hidden w-[205px] flex-col gap-6 px-1 xl:flex">
        <Wire dir="h" rev label={a.toSite} />
        <Wire dir="h" label={a.fromAgent} />
      </div>
    </>
  );
}

function Architecture({ a }) {
  return (
    <div className="grid items-center gap-1 xl:grid-cols-[minmax(0,1fr)_auto_minmax(0,1.5fr)_auto_minmax(0,0.9fr)] xl:gap-0">
      <Group title={a.infra}>
        <Box icon={IconWorld} title={a.site} sub={a.siteSub} />
        <Box icon={IconServer2} title={a.server} sub={a.serverSub} />
      </Group>
      <Link2 a={a} />
      <Group title={a.cloud} accent live>
        <div className="grid gap-2.5 sm:grid-cols-2">
          <Box icon={IconCalendarTime} title={a.sched} sub={a.schedSub} />
          <Box icon={IconBrowser} title={a.browser} sub={a.browserSub} />
          <Box icon={IconSparkles} title={a.ai} sub={a.aiSub} />
          <Box icon={IconDatabase} title={a.db} sub={a.dbSub} />
        </div>
      </Group>
      <Wire label={a.toAlerts} className="py-1 xl:hidden" />
      <div className="hidden w-[150px] px-1 xl:flex"><Wire dir="h" label={a.toAlerts} /></div>
      <Group title={a.alerts}>
        {[[IconMail, "Email"], [IconSend, "Telegram"], [IconMessageCircle, "Discord"], [IconHash, "Slack"], [IconWebhook, "Webhook"]].map(([I, n]) => (
          <div key={n} className="icard flex items-center gap-2.5 rounded-lg border border-line px-3 py-2 text-sm text-muted"><I size={16} stroke={1.6} aria-hidden="true" />{n}</div>
        ))}
      </Group>
    </div>
  );
}

/** Numbered steps joined by live connectors: across on wide screens, down the side on phones. */
const BP = {
  lg: { down: "lg:hidden", across: "hidden lg:block", card: "ps-14 lg:ps-4", dot: "absolute start-4 top-4 lg:static", head: "lg:mt-3" },
  md: { down: "md:hidden", across: "hidden md:block", card: "ps-14 md:ps-4", dot: "absolute start-4 top-4 md:static", head: "md:mt-3" },
};

function Steps({ items, cols, bp = "lg" }) {
  const b = BP[bp];
  return (
    <ol className={`grid gap-3 ${cols}`}>
      {items.map((s, i) => (
        <li key={i} className="relative">
          <div className={`icard h-full rounded-2xl border border-line bg-ink p-4 ${b.card}`}>
            <span className={`z-10 flex h-7 w-7 items-center justify-center rounded-full border border-line-strong bg-ink font-mono text-xs ${b.dot}`}>{i + 1}</span>
            <p className={`text-sm font-medium ${b.head}`}>{s.h}</p>
            <p className="mt-1.5 text-xs leading-relaxed text-muted">{s.p}</p>
          </div>
          {i < items.length - 1 && (
            <>
              {/* phones: a rail down the left column, from this circle to the next one */}
              <span className={`pointer-events-none absolute start-[30px] top-[48px] -bottom-7 z-10 ${b.down}`}><span className="wire wire-v !h-full" aria-hidden="true"><span className="pkt" style={{ animationDelay: `${i * .4}s` }} /></span></span>
              {/* wide screens: a rail across the top row, from this circle to the next card's circle */}
              <span className={`pointer-events-none absolute -end-[28px] start-[52px] top-[30px] z-10 ${b.across}`}><span className="wire wire-h !min-w-0" aria-hidden="true"><span className="pkt" style={{ animationDelay: `${i * .4}s` }} /></span></span>
            </>
          )}
        </li>
      ))}
    </ol>
  );
}

function Section({ id, title, text, children }) {
  return (
    <section id={id} className="mx-auto max-w-[1240px] scroll-mt-6 px-6 py-14 md:px-10 md:py-20">
      <h2 className="text-2xl font-medium tracking-tight md:text-3xl">{title}</h2>
      {text && <p className="mt-3 max-w-[680px] leading-relaxed text-muted">{text}</p>}
      <div className="reveal mt-8">{children}</div>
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
          <Steps items={p.inc} cols="lg:grid-cols-6" />
        </Section>

        <Section id="repair" title={p.fixTitle} text={p.fixText}>
          <div className="flex flex-col items-stretch md:flex-row md:items-center">
            {p.fixFlow.map((f, i) => (
              <div key={i} className="contents">
                <div className="icard flex-1 rounded-full border border-line bg-white/[.02] px-4 py-2.5 text-center text-sm">{f}</div>
                {i < p.fixFlow.length - 1 && (
                  <>
                    <Wire className="md:hidden" />
                    <span className="hidden w-8 shrink-0 md:flex"><span className="wire wire-h !min-w-0" aria-hidden="true"><span className="pkt" style={{ animationDelay: `${i * .3}s` }} /></span></span>
                  </>
                )}
              </div>
            ))}
          </div>
          <div className="mt-6 grid gap-3 md:grid-cols-3">
            {p.modes.map((m, i) => (
              <div key={m.h} className={`icard rounded-2xl border p-5 ${i === 1 ? "border-line-strong bg-white/[.03]" : "border-line"}`}>
                <div className="mb-4 flex gap-1" aria-hidden="true">{[0, 1, 2].map((k) => <span key={k} className={`h-1 w-6 rounded-full ${k <= i ? "bg-white" : "bg-white/15"}`} />)}</div>
                <p className="font-medium">{m.h}</p>
                <p className="mt-2 text-sm leading-relaxed text-muted">{m.p}</p>
              </div>
            ))}
          </div>
          <div className="icard mt-6 rounded-2xl border border-line p-5">
            <p className="font-medium">{p.allowTitle}</p>
            <p className="mt-2 text-sm text-muted">{p.allowText}</p>
            <pre dir="ltr" className="mt-4 overflow-x-auto rounded-xl bg-white/[.04] p-4 font-mono text-xs leading-relaxed text-muted">{ALLOWLIST}</pre>
          </div>
        </Section>

        <Section id="start" title={p.startTitle}>
          <Steps items={p.start} cols="md:grid-cols-5" bp="md" />
        </Section>

        <Section id="security" title={p.secTitle}>
          <ul className="grid gap-3 md:grid-cols-2">
            {p.sec.map((s) => (
              <li key={s} className="icard flex items-start gap-3 rounded-xl border border-line p-4 text-sm leading-relaxed text-muted">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg border border-line bg-white/[.03]">
                  <IconShieldCheck size={15} stroke={1.6} className="text-ok" aria-hidden="true" />
                </span>{s}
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
