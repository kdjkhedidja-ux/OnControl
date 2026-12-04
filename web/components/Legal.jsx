"use client";
import { LEGAL } from "../content/legal";
import { I18nProvider, useI18n } from "./i18n";
import { LegalPage } from "./Shell";

function Inner({ doc }) {
  const { locale } = useI18n();
  return <LegalPage doc={(LEGAL[locale] || LEGAL.en)[doc]} />;
}

export default function Legal({ doc, initialLocale = "en" }) {
  return <I18nProvider initialLocale={initialLocale}><Inner doc={doc} /></I18nProvider>;
}
