import { createRoot } from "react-dom/client";

const root = createRoot(document.getElementById("root")!);
if (import.meta.env.VITE_VECTOR_PREVIEW === "true") {
  import("./Preview").then(({ default: Preview }) => root.render(<Preview/>));
} else {
  import("./App").then(({ default: App }) => root.render(<App/>));
}
