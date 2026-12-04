import { PUBLIC_ROUTES, SUPPORTED_LOCALES, localizedPath } from "../lib/locale";

const BASE_URL = "https://oncontrol.app";

const absolute = (path, locale) =>
  path === "/" && locale === "en" ? BASE_URL : `${BASE_URL}${localizedPath(path, locale)}`;

export default function sitemap() {
  const lastModified = new Date();

  return PUBLIC_ROUTES.flatMap(({ path, priority, changeFrequency }) => {
    const languages = Object.fromEntries(
      SUPPORTED_LOCALES.map((locale) => [locale, absolute(path, locale)]),
    );
    languages["x-default"] = absolute(path, "en");

    return SUPPORTED_LOCALES.map((locale) => ({
      url: absolute(path, locale),
      lastModified,
      changeFrequency,
      priority,
      alternates: { languages },
    }));
  });
}
