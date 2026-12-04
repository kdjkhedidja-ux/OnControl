import Pricing from "../../../components/Pricing";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("pricing", "/pricing", "en");

export default function Page() {
  return <Pricing initialLocale="en" />;
}
