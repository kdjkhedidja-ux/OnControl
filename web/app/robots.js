export default function robots() {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: [
          "/dashboard",
          "/dashboard/",
          "/login",
          "/reset",
          "/api/",
          "/demo",
          "/demo/",
        ],
      },
    ],
    sitemap: "https://oncontrol.app/sitemap.xml",
    host: "https://oncontrol.app",
  };
}
