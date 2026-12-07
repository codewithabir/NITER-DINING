/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef7f6",
          100: "#d4ebe8",
          200: "#aad7d3",
          300: "#78bdb8",
          400: "#4c9e99",
          500: "#2f807c",
          600: "#226563",
          700: "#1b5151",
          800: "#174243",
          900: "#0f3d3e",
          950: "#082224",
        },
        accent: {
          500: "#d97706",
          600: "#b45309",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
      },
    },
  },
  plugins: [],
};
