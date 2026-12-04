"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { IconAlertTriangle, IconCircleCheckFilled, IconClockHour4, IconExternalLink, IconHelpCircle, IconX } from "@tabler/icons-react";
import { STATUS } from "../../../../content/status";
import { I18nProvider, LOCALES, useI18n } from "../../../../components/i18n";
import { API_URL } from "../../../../lib/supabase";

const BANNER = {
  operational: { cls: "bg-emerald-600", icon: IconCircleCheckFilled },
  partial: { cls: "bg-amber-500", icon: IconAlertTriangle },
  major: { cls: "bg-red-600", icon: IconX },
  unknown: { cls: "bg-neutral-500", icon: IconHelpCircle },
};
const DOT = { operational: "bg-emerald-500", disruption: "bg-amber-500", unknown: "bg-neutral-300" };
const TEXT = { operational: "text-emerald-700", disruption: "text-amber-700", unknown: "text-neutral-500" };

function barColor(v) {
  if (v === null) return "bg-neutral-200";
  if (v >= 99.9) return "bg-emerald-500";
  if (v >= 99) return "bg-emerald-400";
  if (v >= 95) return "bg-amber-400";
  return "bg-red-500";
}

const fmtDate = (iso, locale, opts) => new Date(iso).toLocaleString(locale === "ar" ? "ar" : locale, opts);
const pct = (v, locale) => `${v.toLocaleString(locale, { maximumFractionDigits: 2 })}%`;

function minutes(a, b) {
  const m = Math.max(1, Math.round((new Date(b) - new Date(a)) / 60000));
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")}`;
}

function Bars({ c, days, s, locale }) {
  const [tip, setTip] = useState(null); // { i, x } — x in px from the left of the bar row
  const show = (i, e) => {
    const el = e.currentTarget, row = el.parentElement;
    const x = el.offsetLeft + el.offsetWidth / 2;
    setTip({ i, x: Math.min(Math.max(x, 70), row.offsetWidth - 70) });
  };
  return (
    <div className="relative mt-3">
      <div className="flex h-8 gap-[2px]" dir="ltr" onMouseLeave={() => setTip(null)}>
        {c.days.map((v, i) => (
          <button key={i} type="button" aria-label={`${days[i]}: ${v === null ? s.noData : pct(v, locale)}`}
            onMouseEnter={(e) => show(i, e)} onFocus={(e) => show(i, e)} onClick={(e) => show(i, e)}
            className={`h-full min-w-0 flex-1 rounded-[2px] transition-opacity hover:opacity-70 ${barColor(v)} ${i < c.days.length - 30 ? "hidden sm:block" : ""}`} />
        ))}
      </div>
      {tip !== null && (
        <div className="pointer-events-none absolute top-10 z-10 -translate-x-1/2 whitespace-nowrap rounded-lg bg-neutral-900 px-2.5 py-1.5 text-xs text-white shadow-lg"
          style={{ left: tip.x }}>
          <bdi>{fmtDate(days[tip.i] + "T12:00:00Z", locale, { day: "numeric", month: "short", year: "numeric" })}</bdi> · <bdi>{c.days[tip.i] === null ? s.noData : pct(c.days[tip.i], locale)}</bdi>
        </div>
      )}
      <div className="mt-2 flex items-center justify-between text-xs text-neutral-500" dir="ltr">
        <span><span className="sm:hidden">{s.daysAgo.replace("{n}", 30)}</span><span className="hidden sm:inline">{s.daysAgo.replace("{n}", 90)}</span></span>
        <span className="mx-3 h-px flex-1 bg-neutral-200" />
        <span>{c.uptime === null ? s.noData : `${pct(c.uptime, locale)} ${s.uptime}`}</span>
        <span className="mx-3 h-px flex-1 bg-neutral-200" />
        <span>{s.today}</span>
      </div>
    </div>
  );
}

function StatusPage() {
  const { slug } = useParams();
  const { locale, setLocale } = useI18n();
  const s = STATUS[locale] || STATUS.en;
  const [d, setD] = useState(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    document.body.classList.remove("grain");
    document.body.style.background = "#fafafa";
    return () => { document.body.classList.add("grain"); document.body.style.background = ""; };
  }, []);
  useEffect(() => {
    let alive = true;
    const load = async () => {
      try {
        const r = await fetch(`${API_URL}/public/status/${encodeURIComponent(slug)}`);
        if (r.status === 404) { if (alive) setMissing(true); return; }
        if (r.ok && alive) setD(await r.json());
      } catch {}
    };
    load(); const i = setInterval(load, 60000);
    return () => { alive = false; clearInterval(i); };
  }, [slug]);
  useEffect(() => { if (d) document.title = `${d.title} — Status`; }, [d]);

  if (missing) return <div className="flex min-h-screen items-center justify-center bg-neutral-50 p-6 text-neutral-600">{s.notFound}</div>;
  if (!d) return <div className="min-h-screen bg-neutral-50" />;

  const b = BANNER[d.overall] || BANNER.unknown;
  const host = (() => { try { return new URL(d.url).host; } catch { return d.url; } })();
  const byDay = {};
  for (const inc of d.incidents) (byDay[inc.started_at.slice(0, 10)] ||= []).push(inc);

  return (
    <div className="min-h-screen bg-neutral-50 font-sans text-neutral-900 antialiased">
      <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 sm:py-14">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-semibold tracking-tight">{d.title}</h1>
          <a href={d.url} target="_blank" rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-full border border-neutral-300 bg-white px-3.5 py-1.5 text-sm text-neutral-700 hover:border-neutral-400">
            {s.visit} <span className="text-neutral-400" dir="ltr">{host}</span><IconExternalLink size={14} stroke={1.8} aria-hidden="true" />
          </a>
        </header>

        <section className={`mt-8 flex items-start gap-3 rounded-2xl px-5 py-5 text-white shadow-sm ${b.cls}`} role="status">
          <b.icon size={26} className="mt-0.5 shrink-0" aria-hidden="true" />
          <div>
            <p className="text-lg font-semibold">{s.overall[d.overall]}</p>
            <p className="mt-0.5 text-sm text-white/85">{s.overallSub[d.overall]}</p>
          </div>
        </section>

        <section className="mt-8 rounded-2xl border border-neutral-200 bg-white shadow-sm">
          <h2 className="border-b border-neutral-200 px-5 py-4 text-sm font-semibold text-neutral-700">{s.services}</h2>
          <ul className="divide-y divide-neutral-200">
            {d.components.map((c) => (
              <li key={c.name} className="px-5 py-5">
                <div className="flex items-center justify-between gap-3">
                  <span className="font-medium">{c.name}</span>
                  <span className={`inline-flex items-center gap-2 text-sm font-medium ${TEXT[c.status]}`}>
                    <span className={`h-2.5 w-2.5 rounded-full ${DOT[c.status]}`} />{s.state[c.status]}
                  </span>
                </div>
                <Bars c={c} days={d.days} s={s} locale={locale} />
              </li>
            ))}
          </ul>
        </section>

        <section className="mt-10">
          <div className="flex items-baseline justify-between">
            <h2 className="text-lg font-semibold">{s.history}</h2>
            <span className="text-sm text-neutral-500">{s.historySub}</span>
          </div>
          {d.incidents.length === 0 ? (
            <p className="mt-4 rounded-2xl border border-neutral-200 bg-white px-5 py-6 text-sm text-neutral-600 shadow-sm">{s.none}</p>
          ) : (
            <div className="mt-4 space-y-6">
              {Object.entries(byDay).map(([day, list]) => (
                <div key={day}>
                  <p className="mb-2 border-b border-neutral-200 pb-2 text-sm font-semibold text-neutral-700">
                    {fmtDate(day + "T12:00:00Z", locale, { weekday: "long", day: "numeric", month: "long" })}
                  </p>
                  <ul className="space-y-3">
                    {list.map((inc, k) => (
                      <li key={k} className="rounded-2xl border border-neutral-200 bg-white px-5 py-4 shadow-sm">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-medium">{s.disruption.replace("{c}", inc.component)}</span>
                          <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${inc.status === "resolved" ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-800"}`}>
                            {inc.status === "resolved" ? s.resolved : s.ongoing}
                          </span>
                        </div>
                        <p className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-neutral-600">
                          <span className="inline-flex items-center gap-1.5"><IconClockHour4 size={15} stroke={1.7} aria-hidden="true" />
                            {s.started} {fmtDate(inc.started_at, locale, { hour: "2-digit", minute: "2-digit" })}</span>
                          {inc.resolved_at && <span>{s.ended} {fmtDate(inc.resolved_at, locale, { hour: "2-digit", minute: "2-digit" })}</span>}
                          {inc.resolved_at && <span>{s.duration} {minutes(inc.started_at, inc.resolved_at)}</span>}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </section>

        <footer className="mt-12 flex flex-wrap items-center justify-between gap-3 border-t border-neutral-200 pt-6 text-xs text-neutral-500">
          <span>{s.updated} {fmtDate(d.updated_at, locale, { hour: "2-digit", minute: "2-digit" })}</span>
          <div className="flex items-center gap-3">
            <select value={locale} onChange={(e) => setLocale(e.target.value)} aria-label="Language"
              className="rounded-full border border-neutral-300 bg-white px-2.5 py-1 text-xs text-neutral-700">
              {Object.entries(LOCALES).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </select>
            <a href="https://oncontrol.app" className="hover:text-neutral-800">{s.powered} <span className="font-semibold">OnControl</span></a>
          </div>
        </footer>
      </div>
    </div>
  );
}

export default function Page() {
  return <I18nProvider><StatusPage /></I18nProvider>;
}
