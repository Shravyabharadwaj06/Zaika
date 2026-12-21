/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        swiggy: {
          DEFAULT: "#FC8019",
          dark: "#E46F0C",
          light: "#FFF3E8",
        },
        veg: "#0F8A65",
        nonveg: "#B91C1C",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
      },
      boxShadow: {
        card: "0 2px 10px rgba(15, 23, 42, 0.08)",
        panel: "0 12px 40px rgba(15, 23, 42, 0.22)",
      },
      keyframes: {
        pulseRing: {
          "0%": { transform: "scale(1)", opacity: "0.7" },
          "100%": { transform: "scale(1.9)", opacity: "0" },
        },
      },
      animation: {
        "pulse-ring": "pulseRing 1.4s ease-out infinite",
      },
    },
  },
  plugins: [],
};
