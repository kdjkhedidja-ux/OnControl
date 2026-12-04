import { notFound } from "next/navigation";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import { SITE_URL } from "../../../lib/seo";
import "../../globals.css";

export const metadata = {
  metadataBase: new URL(SITE_URL),
};

export const dynamicParams = false;

export function generateStaticParams() {
  return [{ lang: "fr" }, { lang: "ar" }];
}

export default async function LocalizedRootLayout({ children, params }) {
  const { lang } = await params;
  if (lang !== "fr" && lang !== "ar") notFound();
  const locale = lang;
  return (
    <html lang={locale} dir={locale === "ar" ? "rtl" : "ltr"} className={`${GeistSans.variable} ${GeistMono.variable}`}>
      <body className="grain min-h-screen">{children}</body>
    </html>
  );
}
