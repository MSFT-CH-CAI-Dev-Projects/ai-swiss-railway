import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Hub } from "./Hub";

// Demos register here once their use case is implemented; until then the catalog is empty.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Hub registry={[]} />
  </StrictMode>,
);
