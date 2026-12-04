import Legal from "../../../../components/Legal";
import { pageMetadata } from "../../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("terms", "/terms", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <Legal doc="terms" initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
