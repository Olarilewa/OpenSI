import type { Config } from "tailwindcss";
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: { extend: {
    colors: { ink: "#0A0A09", graphite: "#1F1E1B", mist: "#8A857C", ivory: "#F3EFE7", stone: "#E2DBCF", sand: "#CDBBA8", rust: "#B5523B" },
    fontFamily: { sans: ['"IBM Plex Sans"', "system-ui", "sans-serif"], serif: ['"IBM Plex Serif"', "Georgia", "serif"], mono: ['"IBM Plex Mono"', "monospace"] },
  } },
  plugins: [],
};
export default config;
