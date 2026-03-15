/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          blue:   '#58a6ff',
          green:  '#3fb950',
          green2: '#64c8a0',
          bg:     '#0a0e14',
          surface:'#0d1117',
          surface2:'#161b22',
          border: '#21262d',
          border2:'#30363d',
          muted:  '#8b949e',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
    },
  },
  plugins: [],
}
