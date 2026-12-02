import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "./index.css";
import App from "./App.jsx";
import { SmoothScrollProvider } from "./components/SmoothScroll.jsx";
import { prefetchProducts } from "./services/products.js";

prefetchProducts();

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <SmoothScrollProvider>
      <App />
    </SmoothScrollProvider>
  </StrictMode>,
);
