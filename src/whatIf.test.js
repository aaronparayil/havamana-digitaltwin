import test from 'node:test'
import assert from 'node:assert/strict'
import { sameInputs, signed, toInputs, toRequest } from './whatIf.js'

const inputs = { startDate: '2024-07-01', rainPct: -20, tempC: 0 }

test('changing the date or either slider makes the inputs different', () => {
  assert.equal(sameInputs(inputs, { ...inputs }), true)
  assert.equal(sameInputs(inputs, { ...inputs, startDate: '2024-07-02' }), false)
  assert.equal(sameInputs(inputs, { ...inputs, rainPct: -25 }), false)
  assert.equal(sameInputs(inputs, { ...inputs, tempC: 0.5 }), false)
})

test('opening a saved run gives back the settings that were saved', () => {
  const savedRun = { id: 1, name: 'Dry July', ...toRequest(inputs) }
  assert.deepEqual(toInputs(savedRun), inputs)
})

test('changes always show their sign, and zero has none', () => {
  assert.equal(signed(-0.549), '−0.55')
  assert.equal(signed(1.984), '+1.98')
  assert.equal(signed(-0.001), '0.00')
})
