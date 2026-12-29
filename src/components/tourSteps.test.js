import assert from 'node:assert/strict'
import { test } from 'node:test'
import { NAV } from './navItems.js'
import { TOUR_STEPS } from './tourSteps.js'

test('the tour opens every page in the menu', () => {
  const opened = new Set(TOUR_STEPS.map((step) => step.route))
  for (const { to, label } of NAV) assert.ok(opened.has(to), `${label} is not opened by the tour`)
})
