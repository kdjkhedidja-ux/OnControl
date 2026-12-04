import LoginView from "../../../components/LoginView";

export const metadata = {
  title: "Sign in — OnControl",
  description: "Sign in to OnControl or create an account.",
  robots: { index: false, follow: false },
};

export default function Page() {
  return <LoginView initialLocale="en" />;
}
