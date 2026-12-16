import { defineConfig, devices } from '@playwright/test'

// ponytail: desktop Chromium only; add a mobile project once the phone layout needs its own checks.
export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  use: { baseURL: 'http://localhost:5174', reducedMotion: 'reduce', ...devices['Desktop Chrome'] },
  webServer: { command: 'npx vite --port 5174 --strictPort', url: 'http://localhost:5174/app/', reuseExistingServer: !process.env.CI },
})
