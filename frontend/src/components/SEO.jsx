import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import heroPoster from "../assets/hero-video-poster.webp";
import { getCanonicalUrl, getSiteUrl, setPageSEO, setStructuredData } from "../utils/seo";

const HOME_TITLE = "Hayati Elixirs Official Website | Arabian Perfumes in India";
const HOME_DESCRIPTION =
  "Shop Hayati Elixirs online in India for luxury Arabic perfumes, Arabian oud fragrances, and perfume oils. Explore the collection and order directly from Hayati Elixirs.";
const PRIVATE_DESCRIPTION =
  "Manage your Hayati Elixirs cart, checkout, and order information.";

const PRIVATE_ROUTES = [
  "/admin",
  "/cart",
  "/checkout",
  "/orders",
  "/track-order",
];

export default function SEO() {
  const location = useLocation();

  useEffect(() => {
    const pathname = location.pathname.replace(/\/+$/, "") || "/";
    const isProductPage = /^\/product\/\d+$/.test(pathname);
    const isPrivatePage = PRIVATE_ROUTES.some(
      (route) => pathname === route || pathname.startsWith(`${route}/`),
    );
    const isKnownPage = pathname === "/" || isProductPage || isPrivatePage;

    if (pathname === "/") {
      setStructuredData("hayati-product-schema", null);
      const siteUrl = `${getSiteUrl()}/`;
      setPageSEO({
        title: HOME_TITLE,
        description: HOME_DESCRIPTION,
        canonicalUrl: siteUrl,
        image: new URL(heroPoster, `${getSiteUrl()}/`).toString(),
        type: "website",
      });
      setStructuredData("hayati-website-schema", {
        "@context": "https://schema.org",
        "@graph": [
          {
            "@type": "WebSite",
            "@id": `${siteUrl}#website`,
            name: "Hayati Elixirs",
            alternateName: "Hayati Perfumes",
            url: siteUrl,
            publisher: { "@id": `${siteUrl}#organization` },
          },
          {
            "@type": "Organization",
            "@id": `${siteUrl}#organization`,
            name: "Hayati Elixirs",
            url: siteUrl,
            logo: new URL("/favicon.svg", `${getSiteUrl()}/`).toString(),
          },
        ],
      });
      return;
    }

    if (isProductPage) {
      setStructuredData("hayati-website-schema", null);
      setPageSEO({ canonicalUrl: getCanonicalUrl(pathname) });
      return;
    }

    setStructuredData("hayati-website-schema", null);
    setStructuredData("hayati-product-schema", null);

    const pageTitles = {
      "/cart": "Your Cart | Hayati Elixirs",
      "/checkout": "Checkout | Hayati Elixirs",
      "/orders": "Order Tracking | Hayati Elixirs",
      "/track-order": "Track Your Order | Hayati Elixirs",
      "/admin/login": "Admin Login | Hayati Elixirs",
      "/admin/products": "Manage Products | Hayati Elixirs",
      "/admin/categories": "Manage Categories | Hayati Elixirs",
      "/admin/orders": "Manage Orders | Hayati Elixirs",
    };

    setPageSEO({
      title: pageTitles[pathname] || (isKnownPage ? HOME_TITLE : "Page Not Found | Hayati Elixirs"),
      description: PRIVATE_DESCRIPTION,
      robots: isPrivatePage || !isKnownPage ? "noindex,nofollow" : "index,follow",
      canonicalUrl: getCanonicalUrl(pathname),
      image: "",
      type: "website",
    });
  }, [location.pathname]);

  return null;
}
