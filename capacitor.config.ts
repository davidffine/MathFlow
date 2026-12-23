import type { CapacitorConfig } from "@capacitor/cli";
const config: CapacitorConfig = {
  appId: "app.mathflow.mobile",
  appName: "MathFlow",
  webDir: "dist",
  android: { backgroundColor: "#12443c" },
  plugins: { Keyboard: { resize: "native" } },
};
export default config;
