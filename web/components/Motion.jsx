"use client";
import { useEffect } from "react";

/** Page-wide effects: the light that follows the pointer on .icard cards, and fade-in of .reveal blocks. */
export function useInteractive() {
  useEffect(() => {
    const move = (e) => {
      const card = e.target.closest?.(".icard");
      if (!card) return;
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${e.clientX - r.left}px`);
      card.style.setProperty("--my", `${e.clientY - r.top}px`);
    };
    document.addEventListener("pointermove", move, { passive: true });
    // Edge light: its position on each card's border follows the card through the screen while you scroll
    let raf = 0, idle = 0;
    const place = () => {
      raf = 0;
      const vh = window.innerHeight;
      document.querySelectorAll(".edge-ring").forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.bottom < 0 || r.top > vh) return;
        const t = Math.min(1, Math.max(0, (vh - r.top) / (vh + r.height)));
        el.style.setProperty("--sy", `${(t * 100).toFixed(1)}%`);
      });
    };
    const onScroll = () => {
      document.documentElement.classList.add("is-scrolling");
      clearTimeout(idle);
      idle = setTimeout(() => document.documentElement.classList.remove("is-scrolling"), 450);
      if (!raf) raf = requestAnimationFrame(place);
    };
    place();
    window.addEventListener("scroll", onScroll, { passive: true });
    const io = "IntersectionObserver" in window
      ? new IntersectionObserver((es) => es.forEach((x) => x.isIntersecting && (x.target.classList.add("in"), io.unobserve(x.target))),
        { rootMargin: "0px 0px -8% 0px" })
      : null;
    const watch = () => document.querySelectorAll(".reveal:not(.in)").forEach((el) => (io ? io.observe(el) : el.classList.add("in")));
    watch();
    const mo = new MutationObserver(watch);
    mo.observe(document.body, { childList: true, subtree: true });
    return () => {
      document.removeEventListener("pointermove", move); window.removeEventListener("scroll", onScroll);
      clearTimeout(idle); cancelAnimationFrame(raf); io?.disconnect(); mo.disconnect();
    };
  }, []);
}

/** A connector between two parts of a diagram, with data moving along it.
 *  dir="v" (vertical) or "h" (horizontal); rev = data flows the other way. */
export function Wire({ dir = "v", rev = false, label, className = "" }) {
  const line = <span className={`wire wire-${dir} ${rev ? "rev" : ""}`} aria-hidden="true"><span className="pkt" /></span>;
  if (!label) return <span className={`flex ${dir === "v" ? "justify-center" : "items-center"} ${className}`}>{line}</span>;
  return dir === "v" ? (
    <span className={`flex flex-col items-center ${className}`}>
      {line}<span className="wire-label max-w-[10rem] whitespace-normal text-center">{label}</span>{line}
    </span>
  ) : (
    <span className={`flex w-full items-center ${className}`}>
      <span className={`wire wire-h grow ${rev ? "rev" : ""}`} aria-hidden="true"><span className="pkt" /></span>
      <span className="wire-label mx-1.5">{label}</span>
      <span className={`wire wire-h grow ${rev ? "rev" : ""}`} aria-hidden="true"><span className="pkt" /></span>
    </span>
  );
}
