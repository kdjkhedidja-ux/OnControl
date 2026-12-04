import InfoPage from "../../components/InfoPage";
import { DOCS } from "../../content/pages";

export const metadata = {
  title: "Documentation — OnControl",
  description: "Start here: product documentation, agent installation and the OnControl security model.",
};

export default function Page() {
  return <InfoPage doc={DOCS} metaKey="docs" />;
}
