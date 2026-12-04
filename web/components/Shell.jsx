"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { IconMail } from "@tabler/icons-react";
import { useI18n } from "./i18n";
import { useInteractive } from "./Motion";
import { localeHref, localizedPath } from "../lib/locale";
import { LangSwitch, Logo } from "./ui";

export const PAGE_NAV = {
  en: { features: "Features", product: "Product", pricing: "Pricing", docs: "Docs", faq: "FAQ", about: "About", contact: "Contact", terms: "Terms of use", privacy: "Privacy", cookies: "Cookies", start: "Get Started", menu: "Menu", updated: "Last updated", contents: "On this page", groupProduct: "Product", groupCompany: "Company", groupResources: "Resources", groupLegal: "Legal", demo: "View Demo", support: "Support" },
  fr: { features: "Fonctionnalités", product: "Produit", pricing: "Tarifs", docs: "Docs", faq: "FAQ", about: "À propos", contact: "Contact", terms: "Conditions d’utilisation", privacy: "Confidentialité", cookies: "Cookies", start: "Commencer", menu: "Menu", updated: "Dernière mise à jour", contents: "Sur cette page", groupProduct: "Produit", groupCompany: "Entreprise", groupResources: "Ressources", groupLegal: "Informations légales", demo: "Voir la démo", support: "Support" },
  ar: { features: "المزايا", product: "المنتج", pricing: "الأسعار", docs: "الدليل", faq: "الأسئلة الشائعة", about: "حول", contact: "التواصل", terms: "شروط الاستخدام", privacy: "الخصوصية", cookies: "ملفات تعريف الارتباط", start: "ابدأ الآن", menu: "القائمة", updated: "آخر تحديث", contents: "في هذه الصفحة", groupProduct: "المنتج", groupCompany: "الشركة", groupResources: "الموارد", groupLegal: "المعلومات القانونية", demo: "شاهد العرض", support: "الدعم" },
};

const PUBLIC_LINKS = [
  ["features", "/features"], ["product", "/product"], ["pricing", "/pricing"],
  ["docs", "/docs"], ["faq", "/faq"], ["about", "/about"], ["contact", "/contact"],
];

const FOOTER_GROUPS = [
  { key: "groupProduct", links: [["product", "/product"], ["features", "/features"], ["pricing", "/pricing"], ["docs", "/docs"]] },
  { key: "groupCompany", links: [["about", "/about"], ["contact", "/contact"]] },
  { key: "groupResources", links: [["faq", "/faq"], ["demo", "https://oncontrol.app/demo/oncontrol-demo-desktop.mp4"]] },
  { key: "groupLegal", links: [["privacy", "/privacy"], ["terms", "/terms"], ["cookies", "/cookies"]] },
];

export function MobileMenu({ labels }) {
  const { locale } = useI18n();
  return (
    <details className="relative min-[980px]:hidden">
      <summary aria-label={labels.menu} className="flex h-9 w-9 cursor-pointer list-none items-center justify-center rounded-full border border-line-strong text-muted transition-colors hover:bg-white hover:text-black [&::-webkit-details-marker]:hidden">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
      </summary>
      <div className="absolute end-0 top-full z-40 mt-2 w-56 rounded-2xl border border-line-strong bg-[#0c0c0e] p-1 shadow-[0_12px_40px_rgb(0_0_0/.6)]">
        {PUBLIC_LINKS.map(([k, href]) => (
          <Link key={k} href={localeHref(href, locale)} className="block rounded-xl px-3 py-2 text-sm text-muted transition-colors hover:bg-white/10 hover:text-fg">{labels[k]}</Link>
        ))}
        <div className="my-1 h-px bg-line" />
        <Link href="/login#signup" className="block rounded-xl px-3 py-2 text-sm font-medium text-fg transition-colors hover:bg-white/10">{labels.start}</Link>
      </div>
    </details>
  );
}

export function SiteNav() {
  const { locale } = useI18n();
  useInteractive();
  const n = PAGE_NAV[locale] || PAGE_NAV.en;
  return (
    <header className="relative border-b border-line">
      <nav className="mx-auto flex max-w-[1240px] items-center justify-between gap-3 px-5 py-5 md:px-10">
        <Logo href={localizedPath("/", locale)} />
        <div className="flex items-center gap-2">
          <LangSwitch />
          <Link href="/login#signup" className="hidden rounded-full border border-line-strong px-4 py-1.5 text-sm transition-colors hover:bg-white hover:text-black sm:inline-flex">{n.start}</Link>
          <MobileMenu labels={n} />
        </div>
      </nav>
    </header>
  );
}

export function SiteFooter() {
  const { locale, t } = useI18n();
  const n = PAGE_NAV[locale] || PAGE_NAV.en;
  return (
    <footer className="border-t border-line">
      <div className="mx-auto max-w-[1240px] px-6 py-12 md:px-10 md:py-16">
        <div className="grid gap-10 md:max-[979px]:grid-cols-2 min-[980px]:grid-cols-[1.25fr_repeat(4,minmax(0,1fr))] min-[980px]:items-start min-[980px]:gap-8">
          <div className="max-w-xs min-[980px]:flex min-[980px]:flex-col">
            <div className="contents min-[980px]:block min-[980px]:mt-4"><Logo href={localizedPath("/", locale)} /></div>
            <p className="mt-6 text-xs uppercase tracking-wider text-faint min-[980px]:order-first min-[980px]:mt-0 min-[980px]:min-h-8 min-[980px]:leading-4 min-[980px]:font-medium min-[980px]:text-fg/70">{n.support}</p>
            <a href="mailto:support@oncontrol.app" className="mt-2 inline-flex items-center gap-2 text-sm text-muted transition-colors hover:text-fg" dir="ltr">
              <IconMail size={15} stroke={1.7} aria-hidden="true" />support@oncontrol.app
            </a>
            <p className="mt-6 text-xs leading-relaxed text-faint">© {new Date().getFullYear()} OnControl. {t.footer.rights}</p>
          </div>
          {FOOTER_GROUPS.map((group) => (
            <nav key={group.key} aria-label={n[group.key]}>
              <h2 className="text-xs font-medium uppercase tracking-wider text-fg/70 min-[980px]:min-h-8 min-[980px]:leading-4">{n[group.key]}</h2>
              <ul className="mt-4 space-y-2.5 text-sm">
                {group.links.map(([key, href]) => (
                  <li key={key}>
                    {href.startsWith("http") ? (
                      <a href={href} className="text-muted transition-colors hover:text-fg">{n[key]}</a>
                    ) : (
                      <Link href={localeHref(href, locale)} className="text-muted transition-colors hover:text-fg">{n[key]}</Link>
                    )}
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>
      </div>
    </footer>
  );
}

/** Table on wide screens; on phones each row becomes a small card with the column names as labels. */
export function DataTable({ rows, mono = -1 }) {
  const [head, ...body] = rows;
  return (
    <>
      <div className="mt-4 hidden overflow-hidden rounded-xl border border-line sm:block">
        <table className="w-full text-sm">
          <thead><tr className="border-b border-line text-faint">{head.map((c, k) => <th key={k} className="px-4 py-2.5 text-start font-normal">{c}</th>)}</tr></thead>
          <tbody>
            {body.map((row, r) => (
              <tr key={r} className="border-b border-line last:border-0">
                {row.map((c, k) => <td key={k} className={`px-4 py-3 align-top ${k === 0 ? "font-medium text-fg" : "text-muted"} ${k === mono ? "whitespace-nowrap font-mono text-xs text-faint" : ""}`}>{c}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-4 grid gap-2 sm:hidden">
        {body.map((row, r) => (
          <dl key={r} className="rounded-xl border border-line p-3.5 text-sm">
            <dt className="font-medium text-fg">{row[0]}</dt>
            {row.slice(1).map((c, k) => (
              <dd key={k} className="mt-1.5 text-muted"><span className="text-faint">{head[k + 1]}: </span>{c}</dd>
            ))}
          </dl>
        ))}
      </div>
    </>
  );
}

/** Long-form legal page: sticky table of contents that follows your reading, progress bar, section cards. */
export function LegalPage({ doc }) {
  const { locale } = useI18n();
  const n = PAGE_NAV[locale] || PAGE_NAV.en;
  const [active, setActive] = useState(1);
  useEffect(() => {
    const onScroll = () => {
      const h = document.documentElement;
      h.style.setProperty("--p", String(Math.min(1, h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight))));
      let cur = 1;
      doc.sections.forEach((_, i) => {
        const el = document.getElementById(`s${i + 1}`);
        if (el && el.getBoundingClientRect().top < 140) cur = i + 1;
      });
      setActive(cur);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [doc]);
  return (
    <>
      <div className="read-progress" aria-hidden="true" />
      <SiteNav />
      <main className="mx-auto max-w-[1160px] px-6 py-14 md:px-10 md:py-20">
        <div className="max-w-[760px]">
          <h1 className="text-3xl font-medium tracking-tight md:text-5xl">{doc.title}</h1>
          <p className="mt-4 inline-flex items-center gap-2 rounded-full border border-line px-3 py-1 text-xs text-faint">
            <span className="h-1.5 w-1.5 rounded-full bg-ok" />{n.updated}: {doc.updated}
          </p>
          {doc.intro && <p className="mt-8 text-lg leading-relaxed text-muted">{doc.intro}</p>}
        </div>
        <div className="mt-10 lg:grid lg:grid-cols-[230px_minmax(0,1fr)] lg:gap-12">
          <nav aria-label={n.contents} className="mb-8 lg:mb-0">
            <div className="edge-soft relative rounded-2xl border border-line p-4 lg:sticky lg:top-6 lg:border-0 lg:p-0">
              <span className="edge-ring lg:hidden" aria-hidden="true" />
              <p className="mb-3 text-xs uppercase tracking-wider text-faint">{n.contents}</p>
              <ol className="grid gap-0.5 text-sm sm:grid-cols-2 lg:grid-cols-1 lg:border-s lg:border-line">
                {doc.sections.map((s, i) => (
                  <li key={i}>
                    <a href={`#s${i + 1}`} aria-current={active === i + 1 ? "true" : undefined}
                      className={`-ms-px block border-s py-1.5 ps-3 transition-colors ${active === i + 1 ? "border-white text-fg" : "border-transparent text-muted hover:text-fg"}`}>
                      <span className="me-1.5 font-mono text-xs text-faint">{String(i + 1).padStart(2, "0")}</span>{s.h}
                    </a>
                  </li>
                ))}
              </ol>
            </div>
          </nav>
          <div className="grid gap-4">
            {doc.sections.map((s, i) => (
              <section key={i} id={`s${i + 1}`} className="reveal icard edge-soft relative scroll-mt-6 rounded-2xl border border-line bg-white/[.015] p-5 md:p-7">
                <span className="edge-ring" aria-hidden="true" />
                <h2 className="flex items-baseline gap-3 text-lg font-medium">
                  <span className="font-mono text-xs text-faint">{String(i + 1).padStart(2, "0")}</span>
                  <span>{s.h}</span>
                  <a href={`#s${i + 1}`} aria-label={s.h} className="ms-auto text-faint opacity-0 transition-opacity hover:text-fg focus:opacity-100 [section:hover_&]:opacity-100">#</a>
                </h2>
                {s.list && (
                  <ul className="mt-4 space-y-2.5">
                    {s.list.map((li, k) => (
                      <li key={k} className="flex gap-3 leading-relaxed text-muted">
                        <span className="mt-2.5 h-1 w-1 shrink-0 rounded-full bg-white/40" />
                        <span className="min-w-0">{li}</span>
                      </li>
                    ))}
                  </ul>
                )}
                {s.table && <DataTable rows={s.table} />}
                {s.p?.map((p, k) => <p key={k} className="mt-3 leading-relaxed text-muted">{p}</p>)}
              </section>
            ))}
          </div>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
