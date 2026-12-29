import test from 'node:test'
import assert from 'node:assert/strict'
import { indianTime } from './formatDate.js'

test('saved times are shown in Indian time', () => {
  assert.equal(indianTime('2026-12-25T14:56:11Z'), '25 Dec 2026, 8:26 pm')
  assert.equal(indianTime('2026-12-25T06:30:00Z'), '25 Dec 2026, 12:00 pm')
})

test('a late UTC time is already the next day in India', () => {
  assert.equal(indianTime('2026-12-31T18:29:59Z'), '31 Dec 2026, 11:59 pm')
  assert.equal(indianTime('2026-12-31T18:30:00Z'), '1 Jan 2027, 12:00 am')
})
