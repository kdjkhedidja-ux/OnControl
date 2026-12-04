import Product from "../../../../components/Product";
import { pageMetadata } from "../../../../lib/seo";

export async function generateMetadata({ params }) {
  const { lang } = await params;
  return pageMetadata("product", "/product", lang === "ar" ? "ar" : "fr");
}

export default async function Page({ params }) {
  const { lang } = await params;
  return <Product initialLocale={lang === "ar" ? "ar" : "fr"} />;
}
