/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        navy: '#0D1F3C',
        slate: '#2D4059',
        teal: '#028090',
        mint: '#02C39A',
        mgray: '#8CA0B4',
      },
    },
  },
  plugins: [],
}
