/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx}",
    "./src/components/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cmrtc: {
          navy: "#0B2D5B",
          "navy-dark": "#071E3E",
          "navy-light": "#16427C",
          maroon: "#9E1B32",
          "maroon-dark": "#7B1426",
          gold: "#D9A441",
          "gold-light": "#F5E6C4",
        },
      },
    },
  },
  plugins: [],
};
