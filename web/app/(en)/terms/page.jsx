import Legal from "../../../components/Legal";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("terms", "/terms", "en");

export default function Page() {
  return <Legal doc="terms" initialLocale="en" />;
}
