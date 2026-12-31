/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        // Taken from the Glenntek logo and website.
        ink: '#0c2b27',        // text
        teal: { DEFAULT: '#0e5b52', deep: '#093f39', soft: '#d9ebe7' },
        blue: { DEFAULT: '#1e5a96', soft: '#e3edf7' },
        leaf: { DEFAULT: '#5e9c50', soft: '#e6f1e2' },
        bench: '#e9f0ee',      // behind product and device pictures
        paper: '#f6f9f8',      // page background
        line: '#d7e2df',       // hairlines
        mute: '#5b6f6b',       // secondary text
        alert: { DEFAULT: '#c2352b', soft: '#fbe9e7' },
        amber: { DEFAULT: '#a86400', soft: '#fdf1dc' },
      },
      fontFamily: {
        sans: ['"DM Sans"', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        display: ['Manrope', '"DM Sans"', 'system-ui', 'sans-serif'],
      },
      fontSize: {
        // One scale for the whole app (px / line height).
        xs: ['12px', '16px'], sm: ['13.5px', '19px'], base: ['15.5px', '23px'], lg: ['17.5px', '25px'],
        xl: ['20px', '27px'], '2xl': ['24px', '30px'], '3xl': ['29px', '34px'],
      },
      borderRadius: { tile: '18px', block: '24px' },
      keyframes: {
        'sheet-up': { from: { transform: 'translateY(100%)' }, to: { transform: 'translateY(0)' } },
        'fade-in': { from: { opacity: '0' }, to: { opacity: '1' } },
        'toast-in': { from: { opacity: '0', transform: 'translateY(-12px)' }, to: { opacity: '1', transform: 'translateY(0)' } },
        'siren': { '0%,100%': { backgroundColor: '#c2352b' }, '50%': { backgroundColor: '#7d1d16' } },
        'shake': { '0%,100%': { transform: 'translateX(0)' }, '25%': { transform: 'translateX(-9px)' }, '75%': { transform: 'translateX(9px)' } },
      },
      animation: {
        'sheet-up': 'sheet-up .24s cubic-bezier(.2,.8,.2,1)',
        'fade-in': 'fade-in .18s ease-out',
        'toast-in': 'toast-in .2s ease-out',
        'siren': 'siren .7s ease-in-out infinite',
        'shake': 'shake .2s ease-in-out 2',
      },
    },
  },
  plugins: [],
};
