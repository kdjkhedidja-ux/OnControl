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

export function I18nProvider({ children }) {
  const [locale, setLocale] = useState("en");

  useEffect(() => {
    let saved = null;
    try { saved = localStorage.getItem("oc-locale"); } catch {}
    const nav = typeof navigator !== "undefined" ? navigator.language?.slice(0, 2) : null;
    const pick = saved || (LOCALES[nav] ? nav : "en");
    if (LOCALES[pick]) setLocale(pick);
  }, []);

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
