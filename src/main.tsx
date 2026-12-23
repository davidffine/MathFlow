import { createRoot } from "react-dom/client";
import App from "./App";
import "mathlive/fonts.css";
import "mathlive/static.css";
import "katex/dist/katex.min.css";
import "./styles.css";
createRoot(document.getElementById("root")!).render(<App />);
