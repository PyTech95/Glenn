import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

// Modes:
//   (default)  the real app: talks to VITE_API_URL (see .env.example)
//   demo       no server at all: every answer comes from src/lib/demo.js, and the phone's
//              protection features are simulated. Used for the clickable preview.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const demo = mode === 'demo';
  return {
    plugins: [react()],
    base: './',                       // the app is opened from inside the phone, not from a web address
    define: {
      __DEMO__: JSON.stringify(demo),
      __APP_VERSION__: JSON.stringify(process.env.npm_package_version || '1.0.0'),
    },
    build: {
      outDir: demo ? 'dist-demo' : 'dist',
      target: ['chrome87', 'safari14'],      // older Android WebViews and iPhones still open the app
      cssTarget: ['chrome87', 'safari14'],
      assetsInlineLimit: demo ? 400000 : 4096,   // the preview is one file: pictures and fonts go inside it
      chunkSizeWarningLimit: 900,
      sourcemap: false,
      // The preview is a single file, so its code must be a single bundle too.
      rolldownOptions: demo ? { output: { codeSplitting: false } } : {},
    },
    server: { port: 5173, strictPort: true, host: env.VITE_HOST || '127.0.0.1' },
    preview: { port: 4173, strictPort: true },
  };
});
