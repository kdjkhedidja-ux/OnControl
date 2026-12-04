import InfoPage from "../../../components/InfoPage";
import { DOCS } from "../../../content/pages";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("docs", "/docs", "en");

export default function Page() {
  return <InfoPage doc={DOCS} initialLocale="en" />;
}
