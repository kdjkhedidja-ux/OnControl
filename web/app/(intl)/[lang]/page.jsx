import Landing from "../../../components/Landing";
import { pageMetadata } from "../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("home", "/", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <Landing initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
