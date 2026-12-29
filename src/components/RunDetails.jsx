import { useEffect, useRef, useState } from 'react'
import { AlertCircle, RefreshCw, SlidersHorizontal, X } from 'lucide-react'
import { requestJson } from '../api'
import { indianTime, longDate } from '../formatDate'
import { FIRST_VIEW, REQUEST_TIMEOUT_MS, VARIABLES, signed, toInputs, toRequest } from '../whatIf'
import { ForecastComparison } from './ForecastComparison'
import { VAR_NAME } from './karnatakaGrid'
import './RunDetails.css'

/** Runs the saved settings again, because the database keeps only the averages, not the maps. */
function SavedRunMaps({ run }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [view, setView] = useState(FIRST_VIEW)
  const inputs = toInputs(run)

  useEffect(() => {
    // Closing the pop-up aborts the request, and a late answer is ignored.
    const closed = new AbortController()
    requestJson('/api/what-if', {
      method: 'POST',
      body: toRequest(toInputs(run)),
      signal: AbortSignal.any([closed.signal, AbortSignal.timeout(REQUEST_TIMEOUT_MS)]),
    })
      .then((answer) => { if (!closed.signal.aborted) setData(answer) })
      .catch((err) => { if (!closed.signal.aborted) setError(err.message) })
    return () => closed.abort()
  }, [run])

  if (error) {
    return (
      <div className="demo-banner" role="alert">
        <AlertCircle size={16} />
        <div><strong>The maps cannot be shown.</strong> {error}</div>
      </div>
    )
  }
  if (!data) {
    return (
      <div className="run-details-loading" role="status">
        <RefreshCw size={16} className="spin" /> Running the model with the saved settings…
      </div>
    )
  }
  return <ForecastComparison data={data} inputs={inputs} view={view} onViewChange={setView} />
}

/** The pop-up on the History page: the saved details, then the maps. */
export function RunDetails({ run, onClose, onEdit }) {
  const dialogRef = useRef(null)
  const pressedOutside = useRef(false)

  // showModal() makes the browser block the page behind, close on Esc, and give the
  // focus back to the View button when the pop-up closes.
  useEffect(() => {
    if (!dialogRef.current.open) dialogRef.current.showModal()
  }, [])
  const close = () => dialogRef.current.close()

  const onKeyDown = (event) => {
    event.stopPropagation() // so Ctrl+K does not open the search behind the pop-up
    if (event.key !== 'Tab') return
    // From the last control, Tab goes to the first, and Shift+Tab the other way.
    const controls = [...dialogRef.current.querySelectorAll('button, input, select')].filter((el) => !el.disabled)
    const [from, to] = event.shiftKey ? [controls[0], controls.at(-1)] : [controls.at(-1), controls[0]]
    if (document.activeElement === from) {
      event.preventDefault()
      to.focus()
    }
  }

  const details = [
    ['Start date', longDate(run.start_date)],
    ['Input days used', `${longDate(run.input_start)} to ${longDate(run.input_end)}`],
    ['Rainfall change', `${signed(run.rainfall_change_pct, 0)}%`],
    ['Temperature change', `${signed(run.temperature_change_c, 1)} °C`],
    ['Saved (Indian time)', indianTime(run.created_at)],
  ]

  return (
    // The dialog itself is only hit when the click is outside its content. The press must
    // start there too, so letting go of a slider outside does not close it.
    <dialog
      ref={dialogRef}
      className="run-details"
      aria-labelledby="run-details-title"
      onClose={onClose}
      onKeyDown={onKeyDown}
      onPointerDown={(e) => { pressedOutside.current = e.target === dialogRef.current }}
      onClick={(e) => { if (e.target === dialogRef.current && pressedOutside.current) close() }}
    >
      <div className="run-details-frame">
        <header className="run-details-header">
          <div>
            <span className="section-kicker">Saved What-If run</span>
            <h2 id="run-details-title">{run.name ?? 'No name'}</h2>
          </div>
          <button className="run-details-x" onClick={close} aria-label="Close"><X size={20} /></button>
        </header>

        <div className="run-details-body">
          <dl className="run-details-list">
            {details.map(([label, value]) => (
              <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
            ))}
          </dl>
          <div className="benchmark-table-card">
            <div className="benchmark-table-wrap">
              <table className="benchmark-table">
                <caption className="sr-only">Saved results</caption>
                <thead>
                  <tr>
                    <th scope="col">Saved result</th>
                    {VARIABLES.map((v) => <th scope="col" key={v}>{VAR_NAME[v]}</th>)}
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <th scope="row">Average change</th>
                    {VARIABLES.map((v) => (
                      <td key={v}>{signed(run.results[v].mean_change)} {v === 'rainfall' ? 'mm/day' : '°C'}</td>
                    ))}
                  </tr>
                  <tr>
                    <th scope="row">Input values capped</th>
                    {VARIABLES.map((v) => <td key={v}>{run.results[v].capped_count.toLocaleString('en-IN')}</td>)}
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <SavedRunMaps run={run} />
        </div>

        <footer className="run-details-footer">
          <button className="preset-btn active" onClick={onEdit}><SlidersHorizontal size={14} /> Edit in What-If</button>
          <button className="preset-btn" onClick={close}>Close</button>
        </footer>
      </div>
    </dialog>
  )
}
