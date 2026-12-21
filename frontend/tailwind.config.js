/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Palette sampled from Swiggy's live web app (swiggy.com/restaurants).
        swiggy: {
          DEFAULT: "#ff5200",
          dark: "#e04600",
          light: "#fff1eb",
        },
        ink: "#02060c",
        smoke: "#686b78",
        mist: "#eef0f5",
        rating: "#1ba672",
        veg: "#0F8A65",
        nonveg: "#B91C1C",
      },
      fontFamily: {
        sans: ["Poppins", "Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
      },
      boxShadow: {
        card: "0 2px 12px rgba(2, 6, 12, 0.07)",
        panel: "0 12px 40px rgba(2, 6, 12, 0.22)",
        header: "0 2px 16px rgba(2, 6, 12, 0.08)",
        chip: "0 1px 4px rgba(2, 6, 12, 0.08)",
        photo: "0 6px 18px rgba(2, 6, 12, 0.14)",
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
