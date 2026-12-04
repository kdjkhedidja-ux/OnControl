import InfoPage from "../../../../components/InfoPage";
import { ABOUT } from "../../../../content/pages";
import { pageMetadata } from "../../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("about", "/about", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <InfoPage doc={ABOUT} initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
