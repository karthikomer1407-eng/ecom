import axios from "axios";
import { getApiServer } from "./image";

const api = axios.create({
  baseURL: `${getApiServer()}/api`,
});

function needsCartSession(url = "") {
  const normalized = String(url).replace(/^\/+/, "");
  return normalized.startsWith("cart") || normalized.startsWith("orders");
}

// Intercept every request before it goes to Flask
api.interceptors.request.use(
  (config) => {
    // 1. ADMIN SECURITY: Attach the admin token if we are logged in
    const token = sessionStorage.getItem("adminToken");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // 2. CART SYSTEM: Only attach X-Cart-Session on cart/order requests so
    // public catalog GETs stay CORS simple requests with no OPTIONS preflight.
    if (needsCartSession(config.url)) {
      let cartSession = localStorage.getItem("cartSession");
      if (!cartSession) {
        cartSession = "cart_" + Math.random().toString(36).substring(2, 15);
        localStorage.setItem("cartSession", cartSession);
      }
      config.headers["X-Cart-Session"] = cartSession;

      const method = (config.method || "get").toLowerCase();
      if (String(config.url).replace(/^\/+/, "").startsWith("cart") && method !== "get") {
        localStorage.setItem("hayati_has_cart", "1");
      }
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  },
);

export default api;
