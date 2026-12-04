import Pricing from "../../../../components/Pricing";
import { pageMetadata } from "../../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("pricing", "/pricing", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <Pricing initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
