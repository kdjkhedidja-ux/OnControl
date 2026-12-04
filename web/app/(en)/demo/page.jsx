import LiveDemo from "../../../components/LiveDemo";

export const metadata = {
  title: "Live demo — OnControl",
  description: "A real server monitored by OnControl right now: watch it break, alert and repair itself with AI. No sign-up.",
  robots: { index: false, follow: false },
};

export default function Page() {
  return <LiveDemo initialLocale="en" />;
}
