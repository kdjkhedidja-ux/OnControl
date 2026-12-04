import InfoPage from "../../../components/InfoPage";
import { CONTACT } from "../../../content/pages";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("contact", "/contact", "en");

export default function Page() {
  return <InfoPage doc={CONTACT} initialLocale="en" />;
}
