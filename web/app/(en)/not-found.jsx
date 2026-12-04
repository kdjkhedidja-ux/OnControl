import NotFoundView from "../../components/NotFoundView";

export const metadata = {
  title: "Page not found — OnControl",
  robots: { index: false, follow: false },
};

export default function NotFound() {
  return <NotFoundView initialLocale="en" />;
}
