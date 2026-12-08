/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Warm paper surfaces
        paper: {
          DEFAULT: '#f6f4ef',
          100: '#efece4',
          200: '#e4dfd3',
          300: '#cfc8b8',
        },
        // Ink text
        ink: {
          DEFAULT: '#1d1b18',
          700: '#3a362f',
          500: '#615b4f',
          400: '#8c8577',
        },
        // Single brand accent: teal ink
        accent: {
          50: '#e8f3f1',
          100: '#cfe7e3',
          200: '#a4d2cb',
          500: '#16807a',
          600: '#0f6b66',
          700: '#0b5551',
        },
        // Grade semantics
        good: { DEFAULT: '#2f7d4f', bg: '#e6f2ea', line: '#bcdcc8' },
        mid: { DEFAULT: '#8a5a0f', bg: '#faf0dc', line: '#ecd3a1' },
        low: { DEFAULT: '#b4442f', bg: '#f8e6e2', line: '#ebc1b8' },
      },
      fontFamily: {
        sans: ['var(--font-sans)', 'system-ui', 'sans-serif'],
        display: ['var(--font-display)', 'Georgia', 'serif'],
      },
    },
  },
  plugins: [],
};
