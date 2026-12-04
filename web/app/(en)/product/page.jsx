import Product from "../../../components/Product";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("product", "/product", "en");

export default function Page() {
  return <Product initialLocale="en" />;
}
