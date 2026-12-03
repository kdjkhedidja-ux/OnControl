"use client";
import Link from "next/link";
import { useI18n } from "./i18n";
import { LangSwitch, Logo } from "./ui";

export const PAGE_NAV = {
  en: { pricing: "Pricing", product: "Product", terms: "Terms of use", privacy: "Privacy", cookies: "Cookies", start: "Get Started", updated: "Last updated", contents: "On this page" },
  fr: { pricing: "Tarifs", product: "Produit", terms: "Conditions d’utilisation", privacy: "Confidentialité", cookies: "Cookies", start: "Commencer", updated: "Dernière mise à jour", contents: "Sur cette page" },
  ar: { pricing: "الأسعار", product: "المنتج", terms: "شروط الاستخدام", privacy: "الخصوصية", cookies: "ملفات تعريف الارتباط", start: "ابدأ الآن", updated: "آخر تحديث", contents: "في هذه الصفحة" },
};

export function SiteNav() {
  const { locale } = useI18n();
  const n = PAGE_NAV[locale] || PAGE_NAV.en;
  return (
    <header className="border-b border-line">
      <nav className="mx-auto flex max-w-[1240px] items-center justify-between gap-4 px-6 py-5 md:px-10">
        <Logo />
        <div className="flex items-center gap-3">
          <Link href="/product" className="hidden text-sm text-muted hover:text-fg sm:inline">{n.product}</Link>
          <Link href="/pricing" className="hidden text-sm text-muted hover:text-fg sm:inline">{n.pricing}</Link>
          <LangSwitch />
          <Link href="/login#signup" className="rounded-full border border-line-strong px-4 py-1.5 text-sm transition-colors hover:bg-white hover:text-black">{n.start}</Link>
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
      <div className="mx-auto flex max-w-[1240px] flex-col gap-5 px-6 py-8 text-sm text-faint md:flex-row md:items-center md:justify-between md:px-10">
        <Logo />
        <ul className="flex flex-wrap gap-x-6 gap-y-2">
          {["product", "pricing", "terms", "privacy", "cookies"].map((k) => (
            <li key={k}><Link href={`/${k}`} className="hover:text-fg">{n[k]}</Link></li>
          ))}
        </ul>
        <span>© {new Date().getFullYear()} OnControl. {t.footer.rights}</span>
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

/** Long-form legal page: title, date, table of contents, numbered sections. */
export function LegalPage({ doc }) {
  const { locale } = useI18n();
  const n = PAGE_NAV[locale] || PAGE_NAV.en;
  return (
    <>
      <SiteNav />
      <main className="mx-auto max-w-[760px] px-6 py-14 md:py-20">
        <h1 className="text-3xl font-medium tracking-tight md:text-4xl">{doc.title}</h1>
        <p className="mt-3 text-sm text-faint">{n.updated}: {doc.updated}</p>
        {doc.intro && <p className="mt-8 leading-relaxed text-muted">{doc.intro}</p>}
        <nav className="mt-8 rounded-2xl border border-line p-5" aria-label={n.contents}>
          <p className="mb-3 text-xs uppercase tracking-wider text-faint">{n.contents}</p>
          <ol className="grid gap-1.5 text-sm sm:grid-cols-2">
            {doc.sections.map((s, i) => (
              <li key={i}><a href={`#s${i + 1}`} className="text-muted hover:text-fg">{i + 1}. {s.h}</a></li>
            ))}
          </ol>
        </nav>
        {doc.sections.map((s, i) => (
          <section key={i} id={`s${i + 1}`} className="mt-12 scroll-mt-6">
            <h2 className="text-lg font-medium">{i + 1}. {s.h}</h2>
            {s.list && (
              <ul className="mt-3 space-y-2">
                {s.list.map((li, k) => (
                  <li key={k} className="flex gap-2.5 leading-relaxed text-muted">
                    <span className="mt-2.5 h-1 w-1 shrink-0 rounded-full bg-faint" />
                    <span className="min-w-0">{li}</span>
                  </li>
                ))}
              </ul>
            )}
            {s.table && <DataTable rows={s.table} />}
            {s.p?.map((p, k) => <p key={k} className="mt-3 leading-relaxed text-muted">{p}</p>)}
          </section>
        ))}
      </main>
      <SiteFooter />
    </>
  );
}
