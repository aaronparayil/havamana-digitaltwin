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

const INDIA_OFFSET_MS = 5.5 * 60 * 60 * 1000

/** A UTC time from the API in Indian time: '2026-12-25T14:56:11Z' -> '25 Dec 2026, 8:26 pm'.
    India is always 5 h 30 min ahead of UTC, so this does not depend on the laptop's settings. */
export function indianTime(utc) {
  const [date, time] = new Date(new Date(utc).getTime() + INDIA_OFFSET_MS).toISOString().split('T')
  const [hour, minute] = time.split(':')
  return `${longDate(date)}, ${hour % 12 || 12}:${minute} ${hour < 12 ? 'am' : 'pm'}`
}
