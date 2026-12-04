import "./globals.css";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import NotFoundView from "../components/NotFoundView";

export const metadata = {
  title: "Page not found — OnControl",
  robots: { index: false, follow: false },
};

export default function GlobalNotFound() {
  return (
    <html lang="en" dir="ltr" className={`${GeistSans.variable} ${GeistMono.variable}`}>
      <body className="grain min-h-screen"><NotFoundView initialLocale="en" /></body>
    </html>
  );
}
