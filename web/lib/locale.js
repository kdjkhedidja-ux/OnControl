// Shared locale and public-route helpers. Safe for both server and client code.
export const SUPPORTED_LOCALES = ["en", "fr", "ar"];
export const DEFAULT_LOCALE = "en";

// Public marketing routes that have localized equivalents.
export const PUBLIC_ROUTES = [
  { key: "home", path: "/", priority: 1, changeFrequency: "weekly" },
  { key: "features", path: "/features", priority: 0.9, changeFrequency: "monthly" },
  { key: "product", path: "/product", priority: 0.9, changeFrequency: "monthly" },
  { key: "pricing", path: "/pricing", priority: 0.9, changeFrequency: "weekly" },
  { key: "docs", path: "/docs", priority: 0.8, changeFrequency: "monthly" },
  { key: "faq", path: "/faq", priority: 0.8, changeFrequency: "monthly" },
  { key: "about", path: "/about", priority: 0.7, changeFrequency: "monthly" },
  { key: "contact", path: "/contact", priority: 0.7, changeFrequency: "yearly" },
  { key: "terms", path: "/terms", priority: 0.4, changeFrequency: "yearly" },
  { key: "privacy", path: "/privacy", priority: 0.4, changeFrequency: "yearly" },
  { key: "cookies", path: "/cookies", priority: 0.3, changeFrequency: "yearly" },
];

export const PUBLIC_PATHS = PUBLIC_ROUTES.map((r) => r.path);

export function localizedPath(path, locale) {
  const clean = path === "/" ? "" : path;
  if (locale === "en") return clean || "/";
  return `/${locale}${clean}`;
}

/** Removes a leading /fr or /ar segment, returning the canonical English path. */
export function stripLocale(pathname) {
  if (!pathname) return "/";
  const match = /^\/(fr|ar)(?=\/|$)/.exec(pathname);
  if (!match) return pathname;
  const rest = pathname.slice(match[0].length);
  return rest || "/";
}

export function normalizePath(pathname) {
  if (!pathname) return "/";
  if (pathname.length > 1 && pathname.endsWith("/")) return pathname.slice(0, -1);
  return pathname;
}

export function isLocalizablePath(pathname) {
  return PUBLIC_PATHS.includes(normalizePath(stripLocale(pathname)));
}

/** Prefixes a canonical public path for the given locale, preserving query and hash. */
export function localeHref(href, locale) {
  if (!href || /^(?:[a-z][a-z0-9+.-]*:|\/\/|#)/i.test(href)) return href;

  const hashIndex = href.indexOf("#");
  const hash = hashIndex >= 0 ? href.slice(hashIndex) : "";
  const beforeHash = hashIndex >= 0 ? href.slice(0, hashIndex) : href;
  const queryIndex = beforeHash.indexOf("?");
  const query = queryIndex >= 0 ? beforeHash.slice(queryIndex) : "";
  const path = queryIndex >= 0 ? beforeHash.slice(0, queryIndex) : beforeHash;

  if (!path.startsWith("/") || !isLocalizablePath(path)) return href;
  return `${localizedPath(normalizePath(path), locale)}${query}${hash}`;
}
