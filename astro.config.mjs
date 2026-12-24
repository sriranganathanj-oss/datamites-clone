import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  site: 'https://datamites.com',
  vite: {
    plugins: [tailwindcss()],
  },
  build: {
    assets: '_astro',
  },
});
