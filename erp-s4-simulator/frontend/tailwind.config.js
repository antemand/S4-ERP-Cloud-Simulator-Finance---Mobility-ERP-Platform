/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        sap: {
          blue: "#0070f3",
          dark: "#1d2d3e",
          darker: "#0f1924",
          gold: "#f0ab00",
          green: "#188918",
          red: "#bb0000",
        },
      },
      fontFamily: {
        sans: ['"72"', "Arial", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
