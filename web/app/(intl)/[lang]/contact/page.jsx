import InfoPage from "../../../../components/InfoPage";
import { CONTACT } from "../../../../content/pages";
import { pageMetadata } from "../../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("contact", "/contact", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <InfoPage doc={CONTACT} initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
