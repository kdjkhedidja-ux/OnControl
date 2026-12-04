// Server-side metadata helpers for the localized public site.
import { PAGE_META } from "../content/meta";
import { SUPPORTED_LOCALES, localizedPath } from "./locale";

export const SITE_URL = "https://oncontrol.app";

const OG_LOCALES = { en: "en_US", fr: "fr_FR", ar: "ar_AR" };

export function buildAlternates(path) {
  const languages = Object.fromEntries(
    SUPPORTED_LOCALES.map((locale) => [locale, `${SITE_URL}${localizedPath(path, locale)}`]),
  );
  languages["x-default"] = `${SITE_URL}${localizedPath(path, "en")}`;
  return languages;
}

export function pageMetadata(key, path, locale = "en") {
  const meta = PAGE_META[key]?.[locale] || PAGE_META[key]?.en;
  if (!meta) throw new Error(`Missing metadata for page "${key}"`);

  const canonical = `${SITE_URL}${localizedPath(path, locale)}`;

  return {
    title: meta.title,
    description: meta.description,
    alternates: {
      canonical,
      languages: buildAlternates(path),
    },
    openGraph: {
      title: meta.title,
      description: meta.description,
      url: canonical,
      siteName: "OnControl",
      locale: OG_LOCALES[locale] || OG_LOCALES.en,
      type: "website",
    },
    twitter: {
      card: "summary",
      title: meta.title,
      description: meta.description,
    },
  };
}
