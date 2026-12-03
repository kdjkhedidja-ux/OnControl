"use client";
import { IconCheck, IconMinus } from "@tabler/icons-react";

export const PLAN_ORDER = ["free", "starter", "pro", "business"];

export const PLAN_TEXT = {
  en: {
    names: { free: "Free", starter: "Starter", pro: "Pro", business: "Business" },
    blurb: { free: "To try OnControl on one site", starter: "For a freelancer or a small shop", pro: "For a growing product", business: "For agencies and several products" },
    perMonth: "/ month", vat: "VAT incl.", popular: "Most popular",
    sites: (n) => `${n} site${n > 1 ? "s" : ""}`, http: (n) => `${n} page, API or SSL checks`,
    interval: (s) => `Every ${s >= 300 ? "5 minutes" : "minute"}`, browser: (n) => `${n} real-browser check${n > 1 ? "s" : ""}`,
    journeys: (n) => (n ? `${n} user journeys, AI-recorded and self-healing` : "No user journeys"),
    repair: "Server agent with AI repair", noRepair: "Server agent: monitoring only", status: "Public status page", alerts: "Email, Telegram, Discord, Slack, webhooks",
  },
  fr: {
    names: { free: "Gratuit", starter: "Starter", pro: "Pro", business: "Business" },
    blurb: { free: "Pour essayer OnControl sur un site", starter: "Pour un indépendant ou une petite boutique", pro: "Pour un produit qui grandit", business: "Pour les agences et plusieurs produits" },
    perMonth: "/ mois", vat: "TTC", popular: "Le plus choisi",
    sites: (n) => `${n} site${n > 1 ? "s" : ""}`, http: (n) => `${n} tests de page, d’API ou SSL`,
    interval: (s) => `Toutes les ${s >= 300 ? "5 minutes" : "minutes"}`, browser: (n) => `${n} test${n > 1 ? "s" : ""} en vrai navigateur`,
    journeys: (n) => (n ? `${n} parcours utilisateur, enregistrés et réparés par l’IA` : "Pas de parcours utilisateur"),
    repair: "Agent serveur avec réparation par l’IA", noRepair: "Agent serveur : surveillance seule", status: "Page de statut publique", alerts: "Email, Telegram, Discord, Slack, webhooks",
  },
  ar: {
    names: { free: "مجانية", starter: "Starter", pro: "Pro", business: "Business" },
    blurb: { free: "لتجربة OnControl على موقع واحد", starter: "للمستقل أو المتجر الصغير", pro: "لمنتج في طور النمو", business: "للوكالات وعدة منتجات" },
    perMonth: "/ شهرياً", vat: "شامل الضريبة", popular: "الأكثر اختياراً",
    sites: (n) => (n > 1 ? `${n} مواقع` : "موقع واحد"), http: (n) => `${n} فحصاً للصفحات وواجهات API وSSL`,
    interval: (s) => (s >= 300 ? "كل 5 دقائق" : "كل دقيقة"), browser: (n) => `${n} فحص بمتصفح حقيقي`,
    journeys: (n) => (n ? `${n} رحلة مستخدم يسجّلها ويصلحها الذكاء الاصطناعي` : "بدون رحلات مستخدم"),
    repair: "وكيل الخادم مع الإصلاح بالذكاء الاصطناعي", noRepair: "وكيل الخادم: مراقبة فقط", status: "صفحة حالة عامة", alerts: "بريد، Telegram، Discord، Slack، webhooks",
  },
};

/** Four plan cards from the plan_limits rows. `action(plan)` returns the button (or null). */
export function PlanCards({ limits, locale, current, action, light = false }) {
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
      {rows.map((l) => {
        const popular = l.plan === "pro";
        const mine = current === l.plan;
        return (
          <div key={l.plan} className={`relative flex flex-col rounded-2xl border p-5 ${popular ? "border-white/40 bg-white/[.04]" : "border-line"} ${mine ? "ring-1 ring-ok/60" : ""}`}>
            {popular && <span className="absolute -top-2.5 start-5 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-medium text-black">{p.popular}</span>}
            <p className="text-lg font-medium">{p.names[l.plan]}</p>
            <p className="mt-1 min-h-[2.5rem] text-xs leading-relaxed text-muted">{p.blurb[l.plan]}</p>
            <p className="mt-3 flex items-baseline gap-1.5">
              <span className="text-3xl font-medium tracking-tight">{Number(l.price_eur)} €</span>
              <span className="text-xs text-faint">{p.perMonth} · {p.vat}</span>
            </p>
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
