import InfoPage from "../../../../components/InfoPage";
import { FEATURES } from "../../../../content/pages";
import { pageMetadata } from "../../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("features", "/features", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <InfoPage doc={FEATURES} initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
