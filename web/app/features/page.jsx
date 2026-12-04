import InfoPage from "../../components/InfoPage";
import { FEATURES } from "../../content/pages";

export const metadata = {
  title: "Features — OnControl",
  description: "Page, API, SSL, browser and server checks, grouped incidents, AI diagnosis, alerts and owner-approved repair.",
};

export default function Page() {
  return <InfoPage doc={FEATURES} metaKey="features" />;
}
