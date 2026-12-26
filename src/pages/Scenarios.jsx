import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  AlertCircle, Info, Play, RefreshCw, RotateCcw, Save,
} from 'lucide-react'
import { requestJson } from '../api'
import { DatePicker } from '../components/DatePicker'
import { ForecastComparison } from '../components/ForecastComparison'
import { VAR_NAME, VAR_UNIT } from '../components/karnatakaGrid'
import { longDate, todayISO } from '../formatDate'
import { FIRST_VIEW, REQUEST_TIMEOUT_MS, VARIABLES, sameInputs, signed, toRequest } from '../whatIf'
import './ModelSimulation.css'
import './Scenarios.css'

// A function, so that Reset uses today's date even if the page was left open overnight.
const defaultInputs = () => ({ startDate: todayISO(), rainPct: 0, tempC: 0 })
const MONSOON_EXAMPLE = { startDate: '2024-07-01', rainPct: -20, tempC: 0 }

function ChangeSlider({ id, label, value, display, min, max, step, onChange }) {
  return (
    <div className="whatif-slider">
      <div className="whatif-slider-top">
        <label className="control-label" htmlFor={id}>{label}</label>
        <output htmlFor={id}>{display}</output>
      </div>
      <input
        id={id}
        type="range"
        className="timeline-slider"
        min={min}
        max={max}
        step={step}
        value={value}
        aria-valuetext={display}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      <div className="timeline-ticks" aria-hidden="true">
        <span>{signed(min, 0)}</span><span>0</span><span>{signed(max, 0)}</span>
      </div>
    </div>
  )
}

/** Says plainly when a slider asked for more than the model has seen in training. */
function CappingNote({ capping }) {
  const capped = Object.entries(capping).filter(([, c]) => c.capped_count > 0)
  if (capped.length === 0) return null
  return (
    <div className="demo-banner" role="status">
      <AlertCircle size={16} />
      <div>
        <strong>Some input values were capped.</strong>{' '}
        The change would have pushed them outside the range the model was trained on (2010–2020):{' '}
        {capped.map(([variable, c]) => (
          `${VAR_NAME[variable]} ${c.capped_count.toLocaleString('en-IN')} of ${c.total_values.toLocaleString('en-IN')} values ` +
          `(${c.capped_percent}%), limits ${c.limit_min} to ${c.limit_max} ${VAR_UNIT[variable]}`
        )).join('; ')}.
      </div>
    </div>
  )
}

/**
 * Saves the run on screen. Only its name, date and slider values are sent; the
 * server calculates the results again itself. `result` is what the maps show, or
 * null, and `canSave` is false while they do not match the sliders.
 */
function SaveRun({ result, canSave }) {
  const [name, setName] = useState('')
  // Remembers which result it belongs to, so a new run can be saved again.
  const [last, setLast] = useState(null) // { result, status: 'saving' | 'saved' | 'failed', message }
  const now = last?.result === result ? last : null

  const save = async (event) => {
    event.preventDefault()
    setLast({ result, status: 'saving' })
    try {
      const run = await requestJson('/api/runs', {
        method: 'POST',
        body: { name, ...toRequest(result.inputs) },
        signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
      })
      setName('')
      setLast({ result, status: 'saved', message: run.name ? `Saved as “${run.name}”.` : 'Saved without a name.' })
    } catch (err) {
      setLast({ result, status: 'failed', message: err.message })
    }
  }

  return (
    <form className="sim-controls-bar whatif-save" onSubmit={save} aria-label="Save this run">
      <label className="control-label" htmlFor="whatif-name">Name (optional)</label>
      <input
        id="whatif-name" type="text" className="date-input" maxLength={80} autoComplete="off"
        placeholder="For example, Dry July" value={name} onChange={(e) => setName(e.target.value)}
      />
      <button className="preset-btn" type="submit" disabled={!canSave || now?.status === 'saving' || now?.status === 'saved'}>
        {now?.status === 'saving' ? <RefreshCw size={14} className="spin" /> : <Save size={14} />}
        {now?.status === 'saving' ? 'Saving…' : 'Save run'}
      </button>
      {now?.status === 'saved' && (
        <span role="status">{now.message} <Link to="/history" viewTransition>See it in History</Link></span>
      )}
      {now?.status === 'failed' && <span className="whatif-save-error" role="alert">Not saved. {now.message}</span>}
    </form>
  )
}

/** `latestDate` is the last start date the API accepts, or null until it answers. */
export function Scenarios({ latestDate }) {
  // "Open" on the History page sends the saved settings along. Otherwise start from today.
  const opened = useLocation().state?.inputs
  const [firstInputs] = useState(() => opened ?? defaultInputs())
  const [inputs, setInputs] = useState(firstInputs)
  // `result` keeps the inputs it was made from, so the page can tell when the
  // sliders have moved on and the maps are out of date.
  const [result, setResult] = useState(null) // { data, inputs }
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [view, setView] = useState(FIRST_VIEW)
  const requestRef = useRef(null)

  const run = useCallback(async (runInputs) => {
    requestRef.current?.abort() // only the newest request may update the page
    const controller = new AbortController()
    requestRef.current = controller
    setLoading(true)
    setError(null)
    try {
      const data = await requestJson('/api/what-if', {
        method: 'POST',
        body: toRequest(runInputs),
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(REQUEST_TIMEOUT_MS)]),
      })
      if (controller.signal.aborted) return
      setResult({ data, inputs: runInputs })
    } catch (err) {
      if (controller.signal.aborted) return
      // No stand-in data on this page: without an answer from the model, show none.
      setResult(null)
      setError(err.message)
    }
    setLoading(false)
  }, [])

  // Start with a forecast on screen: the opened run, or an unchanged one.
  useEffect(() => {
    run(firstInputs)
    return () => requestRef.current?.abort()
  }, [run, firstInputs])

  const update = (patch) => setInputs((prev) => ({ ...prev, ...patch }))

  const startFrom = (newInputs) => {
    setInputs(newInputs)
    setView(FIRST_VIEW)
    run(newInputs)
  }

  const data = result?.data
  const outOfDate = result && !loading && !sameInputs(result.inputs, inputs)
  return (
    <div className="sim-wrap">
      <section className="sim-header">
        <div>
          <h1 className="sim-title">What-If simulator</h1>
          <p className="sim-subtitle">
            Change the 30 days of weather the model reads, then compare its 14-day forecast
            with the original one.
          </p>
        </div>
      </section>

      <div className="context-note whatif-note">
        <Info size={14} />
        Shows how the model responds to changed inputs. It is not a climate change prediction.
      </div>

      <section className="sim-controls-bar whatif-controls" aria-label="What-If inputs" data-tour="whatif">
        <div className="whatif-date">
          <span className="control-label">Forecast start date</span>
          <DatePicker
            value={inputs.startDate}
            minDate="2010-01-31"
            maxDate={latestDate ?? todayISO()}
            onChange={(startDate) => update({ startDate })}
          />
        </div>
        <ChangeSlider
          id="whatif-rain" label="Rainfall change" display={`${signed(inputs.rainPct, 0)}%`}
          min={-30} max={30} step={1} value={inputs.rainPct}
          onChange={(rainPct) => update({ rainPct })}
        />
        <ChangeSlider
          id="whatif-temp" label="Temperature change" display={`${signed(inputs.tempC, 1)} °C`}
          min={-3} max={3} step={0.5} value={inputs.tempC}
          onChange={(tempC) => update({ tempC })}
        />
        <div className="whatif-actions">
          <button className="preset-btn active" onClick={() => run(inputs)} disabled={loading}>
            {loading ? <RefreshCw size={14} className="spin" /> : <Play size={14} />}
            {loading ? 'Running…' : 'Run'}
          </button>
          <button className="preset-btn" onClick={() => startFrom(defaultInputs())}>
            <RotateCcw size={14} /> Reset
          </button>
          <button className="preset-btn" onClick={() => startFrom(MONSOON_EXAMPLE)}>
            Try a monsoon example
          </button>
        </div>
      </section>

      <SaveRun result={result} canSave={Boolean(result) && !loading && !outOfDate} />

      {error && (
        <div className="demo-banner" role="alert">
          <AlertCircle size={16} />
          <div><strong>No forecast to show.</strong> {error}</div>
        </div>
      )}

      {!data && loading && (
        <div className="whatif-loading" role="status">
          <RefreshCw size={16} className="spin" /> Running the model on both sets of inputs…
        </div>
      )}

      {data && (
        <>
          {outOfDate && (
            <div className="whatif-stale" role="status">
              You changed the inputs. Press <strong>Run</strong> to update the maps below.
            </div>
          )}
          {!data.input_window.is_recorded_period && (
            <div className="context-note whatif-note">
              <Info size={14} />
              <span>
                <strong>Future date.</strong> The IMD record ends on 31 Dec 2025, so the model starts from the latest
                recorded days for this time of year: {longDate(data.input_window.start)} to {longDate(data.input_window.end)}.
              </span>
            </div>
          )}
          <CappingNote capping={data.capping} />

          <section className="metrics-row whatif-averages" aria-label="Average change">
            {VARIABLES.map((key) => (
              <div className="model-metric-card" key={key}>
                <span className="metric-badge">{VAR_NAME[key]} · average change</span>
                <div className="metric-val-row">
                  <strong>{signed(data.mean_difference[key].all_days)} {VAR_UNIT[key]}</strong>
                  <span>{key === 'rainfall' ? 'per day' : ''}</span>
                </div>
                <p className="metric-subtext">Karnataka, all 14 days</p>
              </div>
            ))}
          </section>

          <ForecastComparison
            data={data} inputs={result.inputs} view={view} onViewChange={setView} loading={loading}
          />
        </>
      )}
    </div>
  )
}
