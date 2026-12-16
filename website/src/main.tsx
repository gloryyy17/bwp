import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { PublicWebsite } from "./public/PublicWebsite";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <PublicWebsite />
  </StrictMode>
);
