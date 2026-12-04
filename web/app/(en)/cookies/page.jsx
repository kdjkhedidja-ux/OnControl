import Legal from "../../../components/Legal";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("cookies", "/cookies", "en");

export default function Page() {
  return <Legal doc="cookies" initialLocale="en" />;
}
