import { test } from 'node:test'
import assert from 'node:assert/strict'
import { wake, wakeUrls } from '../../src/wake.js'

test('wakes every Render service named in render.yaml', () => {
  const urls = wakeUrls('https://amardesh-gateway.onrender.com/')
  assert.equal(urls.length, 7)
  assert.ok(urls.includes('https://amardesh-gateway.onrender.com/healthz'))
  assert.ok(urls.includes('https://amardesh-ai-engine.onrender.com/healthz'))
})

test('any other host gets one ping', () => {
  assert.deepEqual(wakeUrls('http://localhost:9100'), ['http://localhost:9100/healthz'])
})

test('keeps pinging after failures', async (t) => {
  let calls = 0
  t.mock.method(globalThis, 'fetch', async () => { calls += 1; throw new Error('asleep') })
  await wake('http://localhost:9100', 3, 0)
  assert.equal(calls, 3)
})
