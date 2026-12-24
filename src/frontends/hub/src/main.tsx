import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Hub } from "./Hub";
import { uc001 } from "./uc-001";

// A demo appears only once the backend lists it; demos still being built are listed only in the local preview.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Hub registry={[uc001]} />
  </StrictMode>,
);
