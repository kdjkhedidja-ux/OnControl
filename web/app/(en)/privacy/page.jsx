import Legal from "../../../components/Legal";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("privacy", "/privacy", "en");

export default function Page() {
  return <Legal doc="privacy" initialLocale="en" />;
}
