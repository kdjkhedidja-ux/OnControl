import ResetView from "../../../components/ResetView";

export const metadata = {
  title: "Reset password — OnControl",
  description: "Choose a new password for your OnControl account.",
  robots: { index: false, follow: false },
};

export default function Page() {
  return <ResetView initialLocale="en" />;
}
