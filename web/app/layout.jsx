import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import "./globals.css";

export const metadata = {
  title: "OnControl — Real-time monitoring that fixes itself",
  description:
    "Monitor APIs, servers and pages around the clock. Email, Telegram, Slack and Discord alerts, and AI that repairs what breaks.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" dir="ltr" className={`${GeistSans.variable} ${GeistMono.variable}`}>
      <body className="grain min-h-screen">{children}</body>
    </html>
  );
}
