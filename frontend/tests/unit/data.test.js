// Boundary-value tests for the pure logic in src/app/data.js. Run: npm run test:unit
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { CATEGORIES, STATUSES, SEED, timeAgo, sevLevel } from '../../src/app/data.js'

const ago = (ms) => new Date(Date.now() - ms).toISOString()
const S = 1000, M = 60 * S, H = 60 * M

test('timeAgo boundaries', () => {
  const cases = [
    [0, 'now'],
    [29 * S, 'now'],          // rounds to 0 min
    [31 * S, '1m'],           // rounds to 1 min
    [59 * M, '59m'],
    [59 * M + 29 * S, '59m'], // last value that rounds below 60
    [60 * M, '1h'],
    [23 * H, '23h'],
    [24 * H - M, '24h'],      // 1439 min still counts in hours
    [24 * H, '1d'],
    [36 * H, '2d'],
    [-5 * M, 'now'],          // future timestamp (clock skew)
  ]
  for (const [ms, want] of cases) assert.equal(timeAgo(ago(ms)), want, `${ms}ms ago`)
})

test('sevLevel boundaries', () => {
  const cases = [[0, 'low'], [4.49, 'low'], [4.5, 'medium'], [6.99, 'medium'], [7, 'high'], [10, 'high']]
  for (const [s, want] of cases) assert.equal(sevLevel(s), want, `score ${s}`)
})

test('seed data is valid', () => {
  const ids = SEED.map((i) => i.id)
  assert.equal(new Set(ids).size, ids.length, 'ids unique')
  for (const i of SEED) {
    assert.ok(i.category in CATEGORIES, `${i.id} category`)
    assert.ok(i.status in STATUSES, `${i.id} status`)
    assert.ok(i.severity_score >= 0 && i.severity_score <= 10, `${i.id} severity`)
    assert.ok(i.latitude >= -90 && i.latitude <= 90 && i.longitude >= -180 && i.longitude <= 180, `${i.id} coords`)
    assert.ok(i.title.length > 0 && i.title.length <= 255, `${i.id} title length`)
    assert.ok(i.updates.length >= 1 && i.updates[0].by === 'Reporter', `${i.id} first update`)
  }
})

test('frontend enums match backend models', () => {
  const py = readFileSync(new URL('../../../backend/app/db/models/models.py', import.meta.url), 'utf8')
  const members = (cls) => [...py.match(new RegExp(`class ${cls}\\b[\\s\\S]*?(?=\\nclass )`))[0].matchAll(/^\s+(\w+)\s*=\s*"/gm)].map((m) => m[1])
  assert.deepEqual(Object.keys(CATEGORIES), members('IssueCategory'))
  assert.deepEqual(Object.keys(STATUSES), members('IssueStatus'))
})
