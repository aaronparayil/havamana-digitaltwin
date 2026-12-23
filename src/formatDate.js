/* Forecast dates are formatted here, so charts, maps and the date picker
   agree. Input is always the API's YYYY-MM-DD. The parts are read from the text
   itself, so a time zone can never shift the day. */
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** '2024-07-01' -> '1 Jul', for chart axes */
export function shortDate(iso) {
  const [, month, day] = iso.split('-').map(Number)
  return `${day} ${MONTHS[month - 1]}`
}

/** '2024-07-01' -> '1 Jul 2024' */
export function longDate(iso) {
  return `${shortDate(iso)} ${iso.slice(0, 4)}`
}
