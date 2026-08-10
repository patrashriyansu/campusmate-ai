/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef4ff",
          100: "#dbe7ff",
          200: "#bcd1ff",
          300: "#8fafff",
          400: "#5b82ff",
          500: "#3b5bff",
          600: "#2a3dff",
          700: "#1f2be0",
          800: "#1b22b5",
          900: "#18208d",
          950: "#0f1454",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
