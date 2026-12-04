import InfoPage from "../../../../components/InfoPage";
import { DOCS } from "../../../../content/pages";
import { pageMetadata } from "../../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("docs", "/docs", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <InfoPage doc={DOCS} initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
