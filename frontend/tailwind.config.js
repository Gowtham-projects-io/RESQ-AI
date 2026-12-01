/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        tealbrand: {
          DEFAULT: "#245B57",
          dark: "#1B4643",
          mint: "#B8D8CC",
        },
        cloud: "#F7F9F7",
        charcoal: "#263238",
        mist: "#DFE6E2",
        coral: "#E76F51",
        amberwarn: "#E9B44C",
        forest: "#43866A",
      },
      fontFamily: {
        sans: ["Inter", "Poppins", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
