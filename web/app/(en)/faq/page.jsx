import InfoPage from "../../../components/InfoPage";
import { FAQ } from "../../../content/pages";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("faq", "/faq", "en");

export default function Page() {
  return <InfoPage doc={FAQ} initialLocale="en" />;
}
