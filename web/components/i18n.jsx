"use client";
import { createContext, useContext, useEffect, useState } from "react";
import en from "../messages/en.json";
import ar from "../messages/ar.json";
import fr from "../messages/fr.json";

// Add a language: create messages/xx.json and register it here.
export const LOCALES = {
  en: { label: "English", dir: "ltr", messages: en },
  fr: { label: "Français", dir: "ltr", messages: fr },
  ar: { label: "العربية", dir: "rtl", messages: ar },
};

const Ctx = createContext(null);

export function I18nProvider({ children, initialLocale = "en" }) {
  const startLocale = LOCALES[initialLocale] ? initialLocale : "en";
  const [locale, setLocale] = useState(startLocale);

  // The URL-derived locale is the authority. Client-side switching on pages without
  // a localized route (login, reset, demo, dashboard) still uses setLocale.
  useEffect(() => {
    if (LOCALES[initialLocale] && initialLocale !== locale) setLocale(initialLocale);
  }, [initialLocale]);

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = LOCALES[locale].dir;
    try { localStorage.setItem("oc-locale", locale); } catch {}
  }, [locale]);

  return (
    <Ctx.Provider value={{ locale, setLocale, t: LOCALES[locale].messages }}>
      {children}
    </Ctx.Provider>
  );
}

export const useI18n = () => useContext(Ctx);
