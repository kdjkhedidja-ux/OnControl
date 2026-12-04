import Landing from "../../components/Landing";
import { pageMetadata } from "../../lib/seo";

export const metadata = pageMetadata("home", "/", "en");

export default function Page() {
  return <Landing initialLocale="en" />;
}
