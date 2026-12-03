"use client";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { useInteractive } from "./Motion";
import { I18nProvider, useI18n } from "./i18n";
import { LangSwitch } from "./ui";
import { SiteFooter } from "./Shell";
import { IconApi, IconArrowRight, IconBrowser, IconPlayerPlayFilled, IconServer2, IconSparkles, IconX } from "@tabler/icons-react";

// 53-second product tour (real app, demo data). Portrait cut for phones, 16:9 for everything else.
function DemoButton({ t }) {
  const [src, setSrc] = useState(null);
  const open = () => {
    const tall = window.matchMedia("(max-width: 640px) and (orientation: portrait)").matches;
    setSrc(tall ? "mobile" : "desktop");
  };
  useEffect(() => {
    if (!src) return;
    const onKey = (e) => e.key === "Escape" && setSrc(null);
    document.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow; document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.body.style.overflow = prev; };
  }, [src]);
  return (
    <>
      <button type="button" onClick={open} className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-fg">
        <IconPlayerPlayFilled size={13} aria-hidden="true" />{t.hero.demo}<IconArrowRight size={15} stroke={1.8} className="rtl:rotate-180" aria-hidden="true" />
      </button>
      {src && createPortal(
        <div role="dialog" aria-modal="true" aria-label={t.hero.demo} onClick={() => setSrc(null)}
          className="fixed inset-0 z-[100] grid place-items-center bg-black/85 p-4 backdrop-blur-sm sm:p-8">
          <div className="relative w-full" style={{ maxWidth: src === "mobile" ? "min(420px, calc((100dvh - 6rem) * 9 / 16))" : "min(1100px, calc((100dvh - 6rem) * 16 / 9))" }}
            onClick={(e) => e.stopPropagation()}>
            <button type="button" autoFocus onClick={() => setSrc(null)} aria-label={t.hero.close}
              className="absolute -top-11 end-0 grid h-9 w-9 place-items-center rounded-full border border-line-strong bg-black/60 text-fg hover:bg-white hover:text-black">
              <IconX size={18} stroke={1.8} aria-hidden="true" />
            </button>
            <video key={src} className="w-full rounded-2xl border border-line-strong bg-black shadow-2xl" controls autoPlay playsInline preload="auto"
              poster={`/demo/poster-${src}.jpg`} src={`/demo/oncontrol-demo-${src}.mp4`} />
          </div>
        </div>,
        document.body
      )}
    </>
  );
}

const INSTALL = "curl -sSL https://api.oncontrol.app/install.sh | sudo bash -s <TOKEN>";
const STACK = ["Nginx", "Apache", "MySQL", "PostgreSQL", "WordPress", "Laravel", "Node.js", "Docker"];

// Liquid-metal pillars: left / width / top, in viewport units
const PILLARS = [
  { l: 0, w: 5.5, t: 40, art: "a" },
  { l: 5.5, w: 16.5, t: 50, art: "a" },
  { l: 22, w: 11.5, t: 59, art: "a" },
  { l: 33.5, w: 33, t: 72, art: "b" },
  { l: 66.5, w: 11, t: 59, art: "a" },
  { l: 77.5, w: 11, t: 41, art: "a" },
  { l: 88.5, w: 11.5, t: 28, art: "a" },
];

function Logo() {
  return (
    <a href="#" className="flex items-center gap-2 font-medium tracking-tight" aria-label="OnControl home">
      <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeWidth="2.4" />
        <path d="M5 12h4l2-4 2 8 2-4h4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span>OnControl</span>
    </a>
  );
}

function Nav() {
  const { t } = useI18n();
  return (
    <header className="absolute inset-x-0 top-0 z-20">
      <nav className="mx-auto flex max-w-[1440px] items-center justify-between px-6 py-5 md:px-10">
        <Logo />
        <div className="flex items-center gap-3">
          <LangSwitch />
          <a href="/login#signup" className="rounded-full border border-line-strong px-4 py-1.5 text-sm hover:bg-white hover:text-black transition-colors">
            {t.nav.start}
          </a>
        </div>
      </nav>
    </header>
  );
}

function Hero() {
  const { t } = useI18n();
  return (
    <section className="relative h-[100svh] min-h-[680px] overflow-hidden" dir="ltr">
      <div aria-hidden="true">
        {PILLARS.map((p, i) => (
          <div
            key={i}
            className="pillar"
            style={{
              left: `${p.l}vw`, width: `${p.w}vw`, top: `${p.t}vh`,
              "--art": `url(/art/metal-${p.art}.webp)`,
              backgroundPosition: `0 0, -${p.l}vw -${p.t}vh`,
              animationDelay: `${Math.abs(3 - i) * 90}ms`,
            }}
          />
        ))}
        <div className="absolute inset-0 bg-[radial-gradient(60%_45%_at_50%_30%,rgb(255_255_255/.06),transparent_70%)]" />
        <div className="absolute inset-x-0 bottom-0 h-44 bg-gradient-to-t from-black via-black/85 to-transparent" />
      </div>

      <div className="relative z-10 mx-auto flex h-full max-w-4xl flex-col items-center px-6 pt-[22vh] text-center" dir="auto">
        <h1 className="fade text-[clamp(2.3rem,5.6vw,4.6rem)] font-medium leading-[1.04] tracking-[-0.035em]">
          {t.hero.title1}<br />{t.hero.title2}
        </h1>
        <p className="fade mt-6 max-w-xl text-[clamp(0.95rem,1.2vw,1.1rem)] leading-relaxed text-muted" style={{ animationDelay: "120ms" }}>
          {t.hero.subtitle}
        </p>
        <div className="fade mt-9 flex flex-col items-center gap-4" style={{ animationDelay: "220ms" }}>
          <a id="start" href="/login#signup" className="rounded-full bg-white px-6 py-2.5 text-sm font-medium text-black shadow-[0_0_40px_rgb(255_255_255/.25)] hover:bg-white/90">
            {t.hero.cta}
          </a>
          <DemoButton t={t} />
        </div>
      </div>

      <div className="absolute inset-x-0 bottom-6 z-10 px-6" dir="auto">
        <p className="mb-3 text-center text-[11px] uppercase tracking-[0.2em] text-faint">{t.hero.worksWith}</p>
        <ul className="mx-auto flex max-w-4xl flex-wrap items-center justify-center gap-x-8 gap-y-2 text-sm font-medium text-white/45" dir="ltr">
          {STACK.map((s) => <li key={s}>{s}</li>)}
        </ul>
      </div>
    </section>
  );
}

function SectionHead({ eyebrow, title }) {
  return (
    <div className="mb-12 max-w-2xl">
      <p className="mb-3 text-xs uppercase tracking-[0.2em] text-faint">{eyebrow}</p>
      <h2 className="text-[clamp(1.8rem,3.4vw,2.8rem)] font-medium leading-tight tracking-[-0.03em]">{title}</h2>
    </div>
  );
}

const ICONS = [IconApi, IconServer2, IconBrowser, IconSparkles];

function Features() {
  const { t } = useI18n();
  return (
    <section id="product" className="mx-auto max-w-[1240px] px-6 py-28 md:px-10">
      <SectionHead eyebrow={t.features.eyebrow} title={t.features.title} />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {t.features.items.map((f, i) => (
          <article key={i} className="card icard p-6">
            {(() => { const I = ICONS[i]; return <I size={24} stroke={1.5} className="mb-10 text-white/80" aria-hidden="true" />; })()}
            <h3 className="mb-2 font-medium">{f.title}</h3>
            <p className="text-sm leading-relaxed text-muted">{f.body}</p>
          </article>
        ))}
      </div>

      {/* Mini live-status preview */}
      <div className="card mt-4 overflow-hidden" dir="ltr">
        <div className="flex items-center justify-between border-b border-line px-6 py-3 text-xs text-muted">
          <span className="font-mono">shop.example.com</span>
          <span className="flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full bg-ok" /> live</span>
        </div>
        <ul className="divide-y divide-line font-mono text-[13px]">
          {[
            ["GET /api/health", "200 · 84 ms", true],
            ["POST /api/checkout", "200 · 212 ms", true],
            ["service php8.2-fpm", "failed → restarted by AI", false],
            ["page /product/42", "LCP 1.9 s · CLS 0.02", true],
          ].map(([a, b, ok]) => (
            <li key={a} className="flex items-center justify-between px-6 py-3">
              <span className="flex items-center gap-3">
                <span className={`h-1.5 w-1.5 rounded-full ${ok ? "bg-ok" : "bg-bad"}`} />{a}
              </span>
              <span className={ok ? "text-muted" : "text-white"}>{b}</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function How() {
  const { t } = useI18n();
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(INSTALL); setCopied(true); setTimeout(() => setCopied(false), 1500); } catch {}
  };
  return (
    <section id="how" className="border-t border-line">
      <div className="mx-auto max-w-[1240px] px-6 py-28 md:px-10">
        <SectionHead eyebrow={t.how.eyebrow} title={t.how.title} />
        <ol className="grid gap-4 md:grid-cols-3">
          {t.how.steps.map((s, i) => (
            <li key={i} className="card icard p-6">
              <span className="mb-8 block font-mono text-xs text-faint">0{i + 1}</span>
              <h3 className="mb-2 font-medium">{s.title}</h3>
              <p className="text-sm leading-relaxed text-muted">{s.body}</p>
            </li>
          ))}
        </ol>
        <div className="card mt-4 flex items-center justify-between gap-4 px-5 py-4" dir="ltr">
          <code className="overflow-x-auto whitespace-nowrap font-mono text-[13px] text-white/85">
            <span className="text-faint">$ </span>{INSTALL}
          </code>
          <button type="button" onClick={copy} className="shrink-0 rounded-full border border-line-strong px-3 py-1 text-xs hover:bg-white hover:text-black">
            {copied ? t.how.copied : t.how.copy}
          </button>
        </div>
      </div>
    </section>
  );
}

function Levels() {
  const { t } = useI18n();
  return (
    <section id="levels" className="border-t border-line">
      <div className="mx-auto max-w-[1240px] px-6 py-28 md:px-10">
        <SectionHead eyebrow={t.levels.eyebrow} title={t.levels.title} />
        <div className="grid gap-4 md:grid-cols-3">
          {t.levels.items.map((l, i) => (
            <article key={i} className={`card icard p-6 ${i === 1 ? "border-line-strong" : ""}`}>
              <div className="mb-8 flex gap-1" aria-hidden="true">
                {[0, 1, 2].map((d) => (
                  <span key={d} className={`h-1 w-6 rounded-full ${d <= i ? "bg-white" : "bg-white/15"}`} />
                ))}
              </div>
              <h3 className="mb-2 font-medium">{l.title}</h3>
              <p className="text-sm leading-relaxed text-muted">{l.body}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

function Cta() {
  const { t } = useI18n();
  return (
    <section id="pricing" className="relative overflow-hidden border-t border-line">
      <div aria-hidden="true" className="absolute inset-0 opacity-40"
        style={{ background: "linear-gradient(to bottom, #000 10%, transparent 60%, #000), url(/art/metal-b.webp) center/cover" }} />
      <div className="relative mx-auto flex max-w-3xl flex-col items-center px-6 py-32 text-center">
        <h2 className="text-[clamp(1.8rem,3.6vw,3rem)] font-medium leading-tight tracking-[-0.03em]">{t.cta.title}</h2>
        <a href="/login#signup" className="mt-8 rounded-full bg-white px-6 py-2.5 text-sm font-medium text-black hover:bg-white/90">{t.cta.button}</a>
      </div>
    </section>
  );
}

function DeletedNotice() {
  const { t } = useI18n();
  const [show, setShow] = useState(false);
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("account") === "deleted") {
      setShow(true); window.history.replaceState(null, "", "/");
    }
  }, []);
  if (!show) return null;
  return (
    <div role="status" className="fixed inset-x-4 bottom-4 z-50 mx-auto max-w-md rounded-2xl border border-line-strong bg-panel p-4 text-sm shadow-2xl">
      <div className="flex items-start justify-between gap-3">
        <span>{t.app.account.deleted}</span>
        <button type="button" onClick={() => setShow(false)} className="text-faint hover:text-fg" aria-label="close">✕</button>
      </div>
    </div>
  );
}

function Effects() { useInteractive(); return null; }

export default function Landing() {
  return (
    <I18nProvider>
      <Effects />
      <DeletedNotice />
      <Nav />
      <main>
        <Hero />
        <Features />
        <How />
        <Levels />
        <Cta />
      </main>
      <SiteFooter />
    </I18nProvider>
  );
}
