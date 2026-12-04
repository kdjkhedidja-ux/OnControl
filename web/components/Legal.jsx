"use client";
import { LEGAL } from "../content/legal";
import { I18nProvider, useI18n } from "./i18n";
import { LegalPage } from "./Shell";
import { usePageMeta } from "./usePageMeta";

function Inner({ doc }) {
  const { locale } = useI18n();
  usePageMeta(doc);
  return <LegalPage doc={(LEGAL[locale] || LEGAL.en)[doc]} />;
}

export default function Legal({ doc }) {
  return <I18nProvider><Inner doc={doc} /></I18nProvider>;
}
