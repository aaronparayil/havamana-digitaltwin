/* Forecast dates are formatted here, so charts, maps and the date picker
   agree. API dates are always YYYY-MM-DD. Labels are read from the text
   itself, so a time zone can never shift the day. */
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** A Date as YYYY-MM-DD in local time. Not toISOString(), which uses UTC and so
    gives yesterday's date before 5:30 am in India. */
export function toISO(date) {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

export const todayISO = () => toISO(new Date())

/** '2024-07-01' -> '1 Jul', for chart axes */
export function shortDate(iso) {
  const [, month, day] = iso.split('-').map(Number)
  return `${day} ${MONTHS[month - 1]}`
}

/** '2024-07-01' -> '1 Jul 2024' */
export function longDate(iso) {
  return `${shortDate(iso)} ${iso.slice(0, 4)}`
}
