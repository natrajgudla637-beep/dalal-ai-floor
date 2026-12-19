/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'ui-monospace', 'monospace'],
      },
      colors: {
        obsidian: {
          950: '#060910',
          900: '#0B101B',
          850: '#101726',
          800: '#162033',
          700: '#1E2C45',
        },
      },
    },
  },
  plugins: [],
}
