import InfoPage from "../../../components/InfoPage";
import { ABOUT } from "../../../content/pages";
import { pageMetadata } from "../../../lib/seo";

export const metadata = pageMetadata("about", "/about", "en");

export default function Page() {
  return <InfoPage doc={ABOUT} initialLocale="en" />;
}
