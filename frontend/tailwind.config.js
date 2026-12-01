/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        brand: { 50: "#ecf5f1", 100: "#d4ebe1", 200: "#a9d7c3", 300: "#73be9f", 400: "#3fa07a", 500: "#1f835d", 600: "#166a4a", 700: "#0f5132", 800: "#0a3b24", 900: "#062618" },
        accent: { 400: "#f5b84a", 500: "#e8a11a", 600: "#c98610" },
        ink: { 50: "#f6f4ee", 100: "#ece9df", 200: "#d8d3c4", 300: "#b7b09a", 400: "#8a8269", 500: "#5f5946", 600: "#433e30", 700: "#2d2a20", 800: "#1c1a14", 900: "#0f0e0a" },
      },
      fontFamily: {
        display: ["'Plus Jakarta Sans'", "system-ui", "sans-serif"],
        body: ["'Inter'", "system-ui", "sans-serif"],
      },
      boxShadow: { soft: "0 12px 30px -18px rgba(15,81,50,0.35)" },
    },
  },
  plugins: [],
};
