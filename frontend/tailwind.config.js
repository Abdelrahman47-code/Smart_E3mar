/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "var(--bg-canvas)",
        sidebar: "var(--bg-sidebar)",
        panel: "var(--bg-panel)",
        panelElevated: "var(--bg-elevated)",
        subpanel: "var(--bg-subpanel)",
        borderSubtle: "var(--border-subtle)",
        borderControl: "var(--border-control)",
      },
    },
  },
  plugins: [],
};
