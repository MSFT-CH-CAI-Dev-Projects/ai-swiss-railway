import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Hub } from "./Hub";
import { uc001 } from "./uc-001";

// A demo appears only once the backend lists it; UC-001 is listed in the local preview while it is built.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Hub registry={[uc001]} />
  </StrictMode>,
);
