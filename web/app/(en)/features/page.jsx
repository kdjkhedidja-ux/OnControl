import InfoPage from "../../../components/InfoPage";
import { FEATURES } from "../../../content/pages";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("features", "/features", "en");

export default function Page() {
  return <InfoPage doc={FEATURES} initialLocale="en" />;
}
