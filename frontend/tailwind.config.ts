import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx}",
    "./components/**/*.{js,ts,jsx,tsx}",
    "./layouts/**/*.{js,ts,jsx,tsx}",
    "./hooks/**/*.{js,ts,jsx,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        panel: "#0E1118",
        panelSoft: "#161A24",
        accent: "#D6FF66",
        accentSoft: "#B9E755",
        danger: "#FF595E",
        warning: "#FFB650",
        safe: "#73F5A5"
      },
      fontFamily: {
        sans: ["'Manrope'", "ui-sans-serif", "system-ui", "sans-serif"]
      },
      boxShadow: {
        panel: "0 24px 80px rgba(0, 0, 0, 0.45)",
        glowSafe: "0 0 0 1px rgba(115,245,165,.35), 0 0 32px rgba(115,245,165,.25)",
        glowWarning: "0 0 0 1px rgba(255,182,80,.4), 0 0 32px rgba(255,182,80,.22)",
        glowDanger: "0 0 0 1px rgba(255,89,94,.45), 0 0 38px rgba(255,89,94,.26)"
      }
    }
  },
  plugins: []
};

export default config;
