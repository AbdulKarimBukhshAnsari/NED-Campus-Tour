import { defineConfig } from '@playwright/test';

// Tests run against a real build in test mode, which keeps the window.__tour hooks.
export default defineConfig({
  testDir: 'tests',
  workers: 1,
  timeout: 45_000,
  outputDir: 'test-results/runs',
  reporter: 'line',
  use: {
    baseURL: 'http://127.0.0.1:5197', channel: 'chrome', headless: true,
    viewport: { width: 1280, height: 720 },
    launchOptions: { args: ['--enable-gpu', '--use-angle=metal', '--enable-unsafe-webgpu'] },
  },
  webServer: {
    command: 'npx vite build --mode test --logLevel warn && npx vite preview --mode test --port 5197 --strictPort',
    url: 'http://127.0.0.1:5197', reuseExistingServer: false, timeout: 50_000,
  },
});
