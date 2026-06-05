import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0a0e16",
        panel: "#111722",
        panel2: "#161d2b",
        edge: "#222b3d",
        accent: "#5b8cff",
        good: "#34d399",
        warn: "#fbbf24",
        bad: "#fb7185",
        crit: "#f43f5e",
      },
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
