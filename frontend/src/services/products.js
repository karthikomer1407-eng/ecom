import INITIAL_PRODUCTS from "../data/initialProducts";
import api from "./api";
import { getImageUrl } from "./image";

export const PRODUCTS_CACHE_KEY = "hayati_cached_products";

const RETRY_DELAYS_MS = [1500, 3000, 5000];
const MAX_CONCURRENT_PRELOADS = 6;
const preloadedImageUrls = new Set();
const preloadQueue = [];
let activePreloads = 0;
const listeners = new Set();

function readCachedProducts() {
  if (typeof window === "undefined") return null;
  try {
    const cached = localStorage.getItem(PRODUCTS_CACHE_KEY);
    if (cached) {
      const parsed = JSON.parse(cached);
      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed;
      }
    }
  } catch (err) {
    console.warn("Could not read cached products", err);
  }
  return null;
}

let inMemoryProducts = readCachedProducts() || INITIAL_PRODUCTS;
let inFlightFetch = null;

export function getInitialProducts() {
  return inMemoryProducts;
}

export function getCachedProductById(id) {
  const match = inMemoryProducts.find((p) => String(p.id) === String(id));
  if (match) return match;
  return INITIAL_PRODUCTS.find((p) => String(p.id) === String(id)) || null;
}

function pumpPreloadQueue() {
  while (activePreloads < MAX_CONCURRENT_PRELOADS && preloadQueue.length > 0) {
    const { url, highPriority } = preloadQueue.shift();
    activePreloads += 1;

    const img = new Image();
    img.decoding = "async";
    if (highPriority && "fetchPriority" in img) {
      img.fetchPriority = "high";
    }

    const done = (ok) => {
      if (!ok) {
        preloadedImageUrls.delete(url);
      }
      activePreloads = Math.max(0, activePreloads - 1);
      pumpPreloadQueue();
    };

    img.onload = () => done(true);
    img.onerror = () => done(false);
    img.src = url;
  }
}

export function preloadProductImages(products) {
  if (typeof window === "undefined" || !Array.isArray(products)) return;

  const prioritized = [...products].sort((a, b) => {
    const featuredDiff = Number(Boolean(b?.is_featured)) - Number(Boolean(a?.is_featured));
    if (featuredDiff !== 0) return featuredDiff;
    return (b?.id || 0) - (a?.id || 0);
  });

  prioritized.forEach((product, index) => {
    const url = getImageUrl(product?.image);
    if (!url || preloadedImageUrls.has(url)) return;

    preloadedImageUrls.add(url);
    preloadQueue.push({ url, highPriority: index < 6 });
  });

  pumpPreloadQueue();
}

function notifyListeners(products) {
  listeners.forEach((listener) => {
    try {
      listener(products);
    } catch (err) {
      console.warn("Product subscriber error:", err);
    }
  });
}

export function subscribeProducts(listener) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export function fetchProductsWithRetry(sort = "featured") {
  if (inFlightFetch) {
    return inFlightFetch;
  }

  inFlightFetch = (async () => {
    let lastError = null;

    for (let attempt = 0; attempt <= RETRY_DELAYS_MS.length; attempt += 1) {
      try {
        const response = await api.get(`/products/?sort=${encodeURIComponent(sort)}`, {
          timeout: 45000,
        });
        if (Array.isArray(response.data)) {
          inMemoryProducts = response.data;
          try {
            localStorage.setItem(PRODUCTS_CACHE_KEY, JSON.stringify(response.data));
          } catch (err) {
            console.warn("Could not save products cache", err);
          }
          preloadProductImages(response.data);
          notifyListeners(response.data);
          return response.data;
        }
        return inMemoryProducts;
      } catch (err) {
        lastError = err;
        if (attempt < RETRY_DELAYS_MS.length) {
          await wait(RETRY_DELAYS_MS[attempt]);
        }
      }
    }

    throw lastError;
  })().finally(() => {
    inFlightFetch = null;
  });

  return inFlightFetch;
}

export function prefetchProducts() {
  preloadProductImages(inMemoryProducts);
  return fetchProductsWithRetry("featured").catch((err) => {
    console.warn("Background products refresh:", err);
    return inMemoryProducts;
  });
}
