const RENDER_BACKEND_URL = "https://ecom-t54z.onrender.com";

export const getApiServer = () => {
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL.replace(/\/+$/, "");
  }
  if (typeof window !== "undefined") {
    if (window.location.hostname.endsWith(".onrender.com")) {
      return window.location.origin;
    }
  }
  return RENDER_BACKEND_URL;
};

export function getImageUrl(image) {
  if (!image) return "";

  const server = getApiServer();

  if (image.startsWith("http://") || image.startsWith("https://")) {
    try {
      const parsed = new URL(image);
      if (
        (parsed.hostname === "localhost" || parsed.hostname === "127.0.0.1") &&
        parsed.pathname.startsWith("/uploads/")
      ) {
        return `${server}${parsed.pathname}${parsed.search}`;
      }
    } catch {
      // Preserve original URL if parsing fails
    }
    return image;
  }

  return `${server}/${image.replace(/^\/+/, "")}`;
}
