"use client";
import { IconCheck, IconMinus } from "@tabler/icons-react";

export const PLAN_ORDER = ["free", "starter", "pro", "business"];

export const PLAN_TEXT = {
  en: {
    names: { free: "Free", starter: "Starter", pro: "Pro", business: "Business" },
    blurb: { free: "To try OnControl on one site", starter: "For a freelancer or a small shop", pro: "For a growing product", business: "For agencies and several products" },
    perMonth: "/ month", perYear: "/ year", vat: "VAT incl.", monthly: "Monthly", yearly: "Yearly", save: "2 months free", perMonthEq: (v) => `${v} € / month billed yearly`, popular: "Most popular",
    sites: (n) => `${n} site${n > 1 ? "s" : ""}`, http: (n) => `${n} page, API or SSL checks`,
    interval: (s) => `Every ${s >= 300 ? "5 minutes" : "minute"}`, browser: (n) => `${n} real-browser check${n > 1 ? "s" : ""}`,
    journeys: (n) => (n ? `${n} user journeys, AI-recorded and self-healing` : "No user journeys"),
    repair: "Server agent with AI repair", noRepair: "Server agent: monitoring only", status: "Public status page", alerts: "Email, Telegram, Discord, Slack, webhooks",
  },
  fr: {
    names: { free: "Gratuit", starter: "Starter", pro: "Pro", business: "Business" },
    blurb: { free: "Pour essayer OnControl sur un site", starter: "Pour un indépendant ou une petite boutique", pro: "Pour un produit qui grandit", business: "Pour les agences et plusieurs produits" },
    perMonth: "/ mois", perYear: "/ an", vat: "TTC", monthly: "Mensuel", yearly: "Annuel", save: "2 mois offerts", perMonthEq: (v) => `soit ${v} € / mois, facturé à l’année`, popular: "Le plus choisi",
    sites: (n) => `${n} site${n > 1 ? "s" : ""}`, http: (n) => `${n} tests de page, d’API ou SSL`,
    interval: (s) => `Toutes les ${s >= 300 ? "5 minutes" : "minutes"}`, browser: (n) => `${n} test${n > 1 ? "s" : ""} en vrai navigateur`,
    journeys: (n) => (n ? `${n} parcours utilisateur, enregistrés et réparés par l’IA` : "Pas de parcours utilisateur"),
    repair: "Agent serveur avec réparation par l’IA", noRepair: "Agent serveur : surveillance seule", status: "Page de statut publique", alerts: "Email, Telegram, Discord, Slack, webhooks",
  },
  ar: {
    names: { free: "مجانية", starter: "Starter", pro: "Pro", business: "Business" },
    blurb: { free: "لتجربة OnControl على موقع واحد", starter: "للمستقل أو المتجر الصغير", pro: "لمنتج في طور النمو", business: "للوكالات وعدة منتجات" },
    perMonth: "/ شهرياً", perYear: "/ سنوياً", vat: "شامل الضريبة", monthly: "شهري", yearly: "سنوي", save: "شهران مجاناً", perMonthEq: (v) => `أي ${v} € شهرياً بفوترة سنوية`, popular: "الأكثر اختياراً",
    sites: (n) => (n > 1 ? `${n} مواقع` : "موقع واحد"), http: (n) => `${n} فحصاً للصفحات وواجهات API وSSL`,
    interval: (s) => (s >= 300 ? "كل 5 دقائق" : "كل دقيقة"), browser: (n) => `${n} فحص بمتصفح حقيقي`,
    journeys: (n) => (n ? `${n} رحلة مستخدم يسجّلها ويصلحها الذكاء الاصطناعي` : "بدون رحلات مستخدم"),
    repair: "وكيل الخادم مع الإصلاح بالذكاء الاصطناعي", noRepair: "وكيل الخادم: مراقبة فقط", status: "صفحة حالة عامة", alerts: "بريد، Telegram، Discord، Slack، webhooks",
  },
};

/** Four plan cards from the plan_limits rows. `action(plan)` returns the button (or null). */
export function PlanCards({ limits, locale, current, action, interval = "month" }) {
  const p = PLAN_TEXT[locale] || PLAN_TEXT.en;
  const rows = PLAN_ORDER.map((k) => limits.find((l) => l.plan === k)).filter(Boolean);
  const line = (ok, text) => (
    <li className="flex items-start gap-2 text-sm">
      {ok ? <IconCheck size={16} stroke={2} className="mt-0.5 shrink-0 text-ok" aria-hidden="true" />
        : <IconMinus size={16} stroke={2} className="mt-0.5 shrink-0 text-faint" aria-hidden="true" />}
      <span className={ok ? "" : "text-faint"}>{text}</span>
    </li>
  );
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {rows.map((l, i) => {
        const popular = l.plan === "pro";
        const mine = current === l.plan;
        return (
          <div key={l.plan} style={{ "--d": `${i * 1.1}s` }} className={`icard edge-soft relative flex flex-col rounded-2xl border p-5 ${popular ? "border-white/40 bg-white/[.04]" : "border-line"} ${mine ? "ring-1 ring-ok/60" : ""}`}>
            <span className="edge edge-s" aria-hidden="true" /><span className="edge edge-e" aria-hidden="true" />
            {popular && <span className="absolute -top-2.5 start-5 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-medium text-black">{p.popular}</span>}
            <p className="text-lg font-medium">{p.names[l.plan]}</p>
            <p className="mt-1 min-h-[2.5rem] text-xs leading-relaxed text-muted">{p.blurb[l.plan]}</p>
            {interval === "year" && l.price_year_eur > 0 ? (
              <>
                <p className="mt-3 flex items-baseline gap-1.5">
                  <span className="text-3xl font-medium tracking-tight">{Number(l.price_year_eur)} €</span>
                  <span className="text-xs text-faint">{p.perYear} · {p.vat}</span>
                </p>
                <p className="mt-1 text-xs text-ok">{p.perMonthEq((l.price_year_eur / 12).toFixed(2).replace(".", locale === "en" ? "." : ","))}</p>
              </>
            ) : (
              <p className="mt-3 flex items-baseline gap-1.5">
                <span className="text-3xl font-medium tracking-tight">{Number(l.price_eur)} €</span>
                <span className="text-xs text-faint">{p.perMonth} · {p.vat}</span>
              </p>
            )}
            <ul className="mt-4 flex-1 space-y-2">
              {line(true, p.sites(l.sites))}
              {line(true, p.http(l.http_checks))}
              {line(true, p.interval(l.min_interval_s))}
              {line(true, p.browser(l.browser_checks))}
              {line(l.journeys > 0, p.journeys(l.journeys))}
              {line(l.repair, l.repair ? p.repair : p.noRepair)}
              {line(true, p.status)}
              {line(true, p.alerts)}
            </ul>
            <div className="mt-5">{action(l.plan, mine)}</div>
          </div>
        );
      })}
    </div>
  );
}

/** Monthly / Yearly switch, with the yearly saving. */
export function IntervalSwitch({ value, onChange, locale }) {
  const p = PLAN_TEXT[locale] || PLAN_TEXT.en;
  return (
    <div className="inline-flex rounded-full border border-line-strong p-1 text-sm" role="radiogroup">
      {["month", "year"].map((v) => (
        <button key={v} type="button" role="radio" aria-checked={value === v} onClick={() => onChange(v)}
          className={`rounded-full px-4 py-1.5 transition-colors ${value === v ? "bg-white text-black" : "text-muted hover:text-fg"}`}>
          {v === "month" ? p.monthly : p.yearly}
          {v === "year" && <span className={`ms-2 rounded-full px-1.5 py-0.5 text-[11px] ${value === v ? "bg-black/10" : "bg-ok/15 text-ok"}`}>{p.save}</span>}
        </button>
      ))}
    </div>
  );
}
