import { lang } from "next/root-params";
import NotFoundView from "../../../components/NotFoundView";

export default async function NotFound() {
  const locale = await lang();
  return <NotFoundView initialLocale={locale === "ar" ? "ar" : "fr"} />;
}
