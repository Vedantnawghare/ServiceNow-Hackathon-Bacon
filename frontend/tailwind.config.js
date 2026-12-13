/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'Noto Sans Devanagari', 'system-ui', 'sans-serif'],
      },
      colors: {
        beacon: {
          navy: '#0F2942',
          blue: '#1B4965',
          teal: '#0D9488',
          sage: '#10B981',
          surface: '#F8FAFC',
          amber: '#D97706',
          coral: '#DC2626',
        },
      },
    },
  },
  plugins: [],
};
