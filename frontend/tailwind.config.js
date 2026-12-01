/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#050d18",
          900: "#07111e",
          800: "#0c1a2e",
          700: "#122642",
          600: "#1c365c",
        },
      },
    },
  },
  plugins: [],
};
