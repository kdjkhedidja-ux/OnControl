import InfoPage from "../../components/InfoPage";
import { ABOUT } from "../../content/pages";

export const metadata = {
  title: "About — OnControl",
  description: "What OnControl is, the problem it addresses, its approach to monitoring and remediation, and its product vision.",
};

export default function Page() {
  return <InfoPage doc={ABOUT} metaKey="about" />;
}
