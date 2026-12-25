/* Shared by the What-If and History pages. */

export const VARIABLES = ['rainfall', 'tmax', 'tmin']
export const REQUEST_TIMEOUT_MS = 30000

/** What the maps and chart show at first. */
export const FIRST_VIEW = { variable: 'rainfall', leadDay: 1, city: 'Bengaluru (Pilot)' }

/** "+1.98", "−0.55" or "0.00": the sign is always visible, and never "−0.00". */
export function signed(value, digits = 2) {
  const text = Math.abs(value).toFixed(digits)
  if (Number(text) === 0) return text
  return `${value > 0 ? '+' : '−'}${text}`
}

export const sameInputs = (a, b) =>
  a.startDate === b.startDate && a.rainPct === b.rainPct && a.tempC === b.tempC

/** The page's inputs as the API expects them. */
export const toRequest = (inputs) => ({
  start_date: inputs.startDate,
  rainfall_change_pct: inputs.rainPct,
  temperature_change_c: inputs.tempC,
})

/** The opposite: a saved run from the API as inputs for the What-If page. */
export const toInputs = (run) => ({
  startDate: run.start_date,
  rainPct: run.rainfall_change_pct,
  tempC: run.temperature_change_c,
})
