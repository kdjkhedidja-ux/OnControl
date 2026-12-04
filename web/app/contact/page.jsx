import InfoPage from "../../components/InfoPage";
import { CONTACT } from "../../content/pages";

export const metadata = {
  title: "Contact — OnControl",
  description: "Contact OnControl support at support@oncontrol.app.",
};

export default function Page() {
  return <InfoPage doc={CONTACT} metaKey="contact" />;
}
