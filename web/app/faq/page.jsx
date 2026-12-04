import InfoPage from "../../components/InfoPage";
import { FAQ } from "../../content/pages";

export const metadata = {
  title: "FAQ — OnControl",
  description: "Answers about monitoring, agent installation, AI repair, alerts, plans, data and support.",
};

export default function Page() {
  return <InfoPage doc={FAQ} metaKey="faq" />;
}
