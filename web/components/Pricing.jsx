"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { I18nProvider, useI18n } from "./i18n";
import { PLAN_TEXT, PlanCards } from "./Plans";
import { SiteFooter, SiteNav } from "./Shell";
import { supabase } from "../lib/supabase";

const COPY = {
  en: { title: "Simple monthly plans", lead: "Start free. Upgrade when you need more sites, faster checks or AI repair. Cancel anytime; the month you paid can be refunded within the legal period.", start: "Start free", choose: "Choose", faq: "Prices include VAT: you pay exactly the amount shown. Payments and VAT are handled by Stripe." },
  fr: { title: "Des offres mensuelles simples", lead: "Commencez gratuitement. Passez à l’offre supérieure quand il vous faut plus de sites, des tests plus fréquents ou la réparation par l’IA. Résiliable à tout moment ; le mois payé est remboursable dans le délai légal.", start: "Commencer gratuitement", choose: "Choisir", faq: "Prix TTC : vous payez exactement le montant affiché. Les paiements et la TVA sont gérés par Stripe." },
  ar: { title: "خطط شهرية بسيطة", lead: "ابدأ مجاناً، وانتقل إلى خطة أعلى عندما تحتاج مواقع أكثر أو فحوصات أسرع أو الإصلاح بالذكاء الاصطناعي. يمكنك الإلغاء في أي وقت، ويمكن استرجاع مبلغ الشهر المدفوع خلال المدة القانونية.", start: "ابدأ مجاناً", choose: "اختر", faq: "الأسعار شاملة الضريبة: تدفع المبلغ المعروض بالضبط. يتولى Stripe المدفوعات والضريبة." },
};

function Inner() {
  const { locale } = useI18n();
  const c = COPY[locale] || COPY.en;
  const names = (PLAN_TEXT[locale] || PLAN_TEXT.en).names;
  const [limits, setLimits] = useState([]);
  useEffect(() => { supabase().from("plan_limits").select("*").order("sort").then(({ data }) => setLimits(data || [])); }, []);
  return (
    <>
      <SiteNav />
      <main className="mx-auto max-w-[1240px] px-6 py-14 md:px-10 md:py-20">
        <h1 className="text-4xl font-medium tracking-tight md:text-5xl">{c.title}</h1>
        <p className="mt-4 max-w-[680px] leading-relaxed text-muted">{c.lead}</p>
        <div className="mt-10">
          <PlanCards limits={limits} locale={locale} action={(plan) => (
            <Link href={plan === "free" ? "/login#signup" : `/dashboard/billing?plan=${plan}`}
              className={`block rounded-full px-4 py-2.5 text-center text-sm font-medium transition-colors ${plan === "pro" ? "bg-white text-black hover:bg-white/90" : "border border-line-strong hover:bg-white hover:text-black"}`}>
              {plan === "free" ? c.start : `${c.choose} ${names[plan]}`}
            </Link>
          )} />
        </div>
        <p className="mt-8 text-xs text-faint">{c.faq}</p>
      </main>
      <SiteFooter />
    </>
  );
}

export default function Pricing() {
  return <I18nProvider><Inner /></I18nProvider>;
}
