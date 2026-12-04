"use client";
import { useEffect } from "react";
import { PAGE_META } from "../content/meta";
import { useI18n } from "./i18n";

// The language is a client-side preference, so Next.js still owns the static <head> metadata.
// Apply the active language and keep it applied if Next's metadata manager rewrites the head.
export function usePageMeta(key) {
  const { locale } = useI18n();
  useEffect(() => {
    const meta = PAGE_META[key]?.[locale] || PAGE_META[key]?.en;
    if (!meta) return;

    const apply = () => {
      if (meta.title && document.title !== meta.title) document.title = meta.title;
      if (meta.description) {
        let tag = document.querySelector('meta[name="description"]');
        if (!tag) {
          tag = document.createElement("meta");
          tag.setAttribute("name", "description");
          document.head.appendChild(tag);
        }
        if (tag.getAttribute("content") !== meta.description) tag.setAttribute("content", meta.description);
      }
    };

    apply();
    const observer = new MutationObserver(apply);
    observer.observe(document.head, { childList: true, subtree: true, characterData: true });
    return () => observer.disconnect();
  }, [key, locale]);
}
