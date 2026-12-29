/**
 * Explains a rainfall chart that would otherwise look empty. Place just above
 * the .chart-area. Shows only when every forecast value is exactly 0.
 */
export function NoRainNote({ variable, values, text = 'No rain forecast for these dates' }) {
  if (variable !== 'rainfall' || !values?.length || values.some((v) => v !== 0)) return null
  return <p className="no-rain-note" role="status">{text}</p>
}
