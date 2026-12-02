export function getSiteUrl() {
  const configuredSiteUrl = import.meta.env.VITE_SITE_URL?.trim();
  const siteUrl = configuredSiteUrl || window.location.origin;
  return siteUrl.replace(/\/+$/, "");
}

export function getCanonicalUrl(pathname = window.location.pathname) {
  return new URL(pathname, `${getSiteUrl()}/`).toString();
}

function setMeta(selector, attribute, value) {
  let element = document.head.querySelector(selector);
  if (!element) {
    const match = selector.match(/(?:name|property)="([^"]+)"/);
    if (!match) return;

    element = document.createElement("meta");
    element.setAttribute(attribute, match[1]);
    document.head.appendChild(element);
  }
  element.setAttribute("content", value);
}

export function setPageSEO({
  title,
  description,
  robots = "index,follow,max-image-preview:large",
  canonicalUrl,
  image,
  type,
}) {
  if (title) {
    document.title = title;
    setMeta('meta[property="og:title"]', "property", title);
    setMeta('meta[name="twitter:title"]', "name", title);
  }
  if (description) {
    setMeta('meta[name="description"]', "name", description);
    setMeta('meta[property="og:description"]', "property", description);
    setMeta('meta[name="twitter:description"]', "name", description);
  }

  setMeta('meta[name="robots"]', "name", robots);
  if (type) setMeta('meta[property="og:type"]', "property", type);
  if (image !== undefined) {
    if (image) {
      setMeta('meta[property="og:image"]', "property", image);
      setMeta('meta[name="twitter:image"]', "name", image);
      setMeta('meta[name="twitter:card"]', "name", "summary_large_image");
    } else {
      document.head.querySelector('meta[property="og:image"]')?.remove();
      document.head.querySelector('meta[name="twitter:image"]')?.remove();
      setMeta('meta[name="twitter:card"]', "name", "summary");
    }
  }
  if (canonicalUrl) {
    let canonical = document.head.querySelector('link[rel="canonical"]');
    if (!canonical) {
      canonical = document.createElement("link");
      canonical.rel = "canonical";
      document.head.appendChild(canonical);
    }
    canonical.href = canonicalUrl;
    setMeta('meta[property="og:url"]', "property", canonicalUrl);
  }
}

export function setStructuredData(id, data) {
  let script = document.getElementById(id);
  if (!data) {
    script?.remove();
    return;
  }

  if (!script) {
    script = document.createElement("script");
    script.id = id;
    script.type = "application/ld+json";
    document.head.appendChild(script);
  }
  script.textContent = JSON.stringify(data).replace(/</g, "\\u003c");
}
