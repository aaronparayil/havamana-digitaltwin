import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  AlertCircle, CloudRain, Info, Play, RefreshCw, RotateCcw, Save, Thermometer,
} from 'lucide-react'
import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement,
  LineElement, Tooltip as ChartTooltip, Legend, Filler,
} from 'chart.js'
import { requestJson } from '../api'
import { DatePicker } from '../components/DatePicker'
import { KarnatakaMap, MapLegend } from '../components/KarnatakaMap'
import { CITIES, KARNATAKA_LAND_MASK, VAR_NAME, VAR_UNIT } from '../components/karnatakaGrid'
import { NoRainNote } from '../components/NoRainNote'
import { longDate, shortDate, todayISO } from '../formatDate'
import { chartOptions, lineSeries } from '../styles/chartTheme'
import { DIFFERENCE_BREAKS, SERIES, seriesFor } from '../styles/dataColors'
import { sameInputs, signed, toRequest } from '../whatIf'
import './ModelSimulation.css'
import './Scenarios.css'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, ChartTooltip, Legend, Filler)

// A function, so that Reset uses today's date even if the page was left open overnight.
const defaultInputs = () => ({ startDate: todayISO(), rainPct: 0, tempC: 0 })
const MONSOON_EXAMPLE = { startDate: '2024-07-01', rainPct: -20, tempC: 0 }
const REQUEST_TIMEOUT_MS = 30000

const VARIABLES = [
  { key: 'rainfall', label: 'Rainfall (mm)', icon: CloudRain },
  { key: 'tmax', label: 'Max Temp (°C)', icon: Thermometer },
  { key: 'tmin', label: 'Min Temp (°C)', icon: Thermometer },
]

// The original and changed maps share the 'forecast' colour scale, so the same
// colour means the same value in both. The difference scale is centred on 0.
const MAPS = [
  { grid: 'original_grid', title: 'Original', sub: 'Recorded inputs', mode: 'forecast' },
  { grid: 'changed_grid', title: 'Changed', sub: 'Your inputs', mode: 'forecast' },
  { grid: 'difference_grid', title: 'Difference', sub: 'Changed minus original', mode: 'difference' },
]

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

const LAND_CELLS = KARNATAKA_LAND_MASK.flat().filter(Boolean).length

/** How many squares on this day's difference map have a colour. */
const changedSquares = (day, variable) =>
  day.difference_grid[variable].flat().filter((v) => Math.abs(v) >= DIFFERENCE_BREAKS[variable][0]).length

// Under about 1% of the map (5 of 432 squares), the maps look the same at a glance.
const FEW_SQUARES = Math.ceil(LAND_CELLS * 0.01)

/**
 * Explains a difference map that stays almost all grey although a slider was
 * moved, and offers a variable that did change. The usual case is rainfall in a
 * dry month.
 */
function NoChangeNote({ day, variable, onShow }) {
  const changed = changedSquares(day, variable)
  if (changed >= FEW_SQUARES) return null
  const other = VARIABLES.find(({ key }) => key !== variable && changedSquares(day, key) >= FEW_SQUARES)
  const meanRain = day.original_grid.rainfall.flat().reduce((sum, v) => sum + v, 0) / LAND_CELLS
  const isDry = variable === 'rainfall' && meanRain < DIFFERENCE_BREAKS.rainfall[0]
  const limit = `${DIFFERENCE_BREAKS[variable][0]} ${VAR_UNIT[variable]}`
  return (
    <div className="context-note whatif-note" role="status">
      <Info size={14} />
      <span>
        <strong>
          {isDry
            ? 'The rainfall maps look the same because almost no rain is forecast on this day.'
            : `These maps look the same because ${VAR_NAME[variable].toLowerCase()} barely changes on this day.`}
        </strong>{' '}
        {isDry && 'A percentage change to almost no rain is still almost none. '}
        {changed === 0
          ? `No square changes by ${limit} or more.`
          : `Only ${changed} of ${LAND_CELLS} squares ${changed === 1 ? 'changes' : 'change'} by ${limit} or more.`}
      </span>
      {other && (
        <button className="preset-btn active" onClick={() => onShow(other.key)}>
          Show {VAR_NAME[other.key].toLowerCase()}
        </button>
      )}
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

  const [variable, setVariable] = useState('rainfall')
  const [leadDay, setLeadDay] = useState(1)
  const [city, setCity] = useState('Bengaluru (Pilot)')
  const [hovered, setHovered] = useState(null)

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
    setVariable('rainfall')
    setLeadDay(1)
    setCity('Bengaluru (Pilot)')
    run(newInputs)
  }

  const data = result?.data
  const day = data?.days[leadDay - 1]
  const outOfDate = result && !loading && !sameInputs(result.inputs, inputs)
  const unit = VAR_UNIT[variable]
  const perDay = variable === 'rainfall' ? 'mm/day' : '°C'

  const series = data?.city_timeseries[city]
  const chartData = series && {
    labels: series.dates.map(shortDate),
    datasets: [
      lineSeries('Original', series[`original_${variable}`], seriesFor('ConvLSTM2D')),
      // Dashed and drawn on top (order -1), so both lines show even when they are equal.
      { ...lineSeries('Changed', series[`changed_${variable}`], SERIES[4], { dashed: true }), order: -1 },
    ],
  }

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

      <section className="sim-controls-bar whatif-controls" aria-label="What-If inputs">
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
          min={-50} max={50} step={5} value={inputs.rainPct}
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
            {VARIABLES.map(({ key }) => (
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

          <section className="sim-controls-bar">
            <div className="control-group">
              <span className="control-label">Variable:</span>
              <div className="pill-group">
                {VARIABLES.map(({ key, label, icon: Icon }) => (
                  <button
                    key={key}
                    className={`pill-btn ${variable === key ? 'active' : ''}`}
                    aria-pressed={variable === key}
                    onClick={() => setVariable(key)}
                  >
                    <Icon size={14} /> {label}
                  </button>
                ))}
              </div>
            </div>
            <div className="whatif-day">
              <label className="control-label" htmlFor="whatif-day">
                Day +{leadDay} of 14 · {longDate(day.date)}
              </label>
              <input
                id="whatif-day" type="range" className="timeline-slider" min={1} max={14}
                value={leadDay} onChange={(e) => setLeadDay(Number(e.target.value))}
              />
            </div>
          </section>

          {(result.inputs.rainPct !== 0 || result.inputs.tempC !== 0) && (
            <NoChangeNote day={day} variable={variable} onShow={setVariable} />
          )}

          <section className="whatif-maps">
            {MAPS.map(({ grid, title, sub, mode }) => {
              const value = hovered && day[grid][variable][hovered.y][hovered.x]
              return (
                <div className="map-card" key={grid} data-map={grid}>
                  <div className="map-card-header">
                    <div>
                      <span className="section-kicker">{sub}</span>
                      <h2 className="card-title">{title}</h2>
                    </div>
                    <span className="card-meta">{VAR_NAME[variable]}, {perDay}</span>
                  </div>
                  <div className="map-canvas-container">
                    {loading && (
                      <div className="map-loading is-refresh"><RefreshCw size={16} className="spin" /> Running…</div>
                    )}
                    <KarnatakaMap
                      grid={day[grid][variable]}
                      variable={variable}
                      mode={mode}
                      hovered={hovered}
                      onHover={(x, y) => setHovered({ x, y })}
                      onLeave={() => setHovered(null)}
                      selectedCity={city}
                      onSelectCity={setCity}
                    />
                    {hovered && (
                      <div className="pixel-hover-info">
                        <strong>{mode === 'difference' ? signed(value) : value.toFixed(2)} {unit}</strong>
                      </div>
                    )}
                  </div>
                  <MapLegend variable={variable} mode={mode} />
                </div>
              )
            })}
          </section>

          <section className="chart-card whatif-chart">
            <div className="card-row">
              <div>
                <span className="section-kicker">Selected city</span>
                <h2 className="card-title">Original vs. changed forecast</h2>
              </div>
              <select
                className="city-select" aria-label="City" value={city}
                onChange={(e) => setCity(e.target.value)}
              >
                {CITIES.map((c) => (
                  <option key={c.name} value={c.name}>{c.name} ({c.region})</option>
                ))}
              </select>
            </div>
            <NoRainNote
              variable={variable}
              values={[...series.original_rainfall, ...series.changed_rainfall]}
            />
            <div className="chart-area">
              <Line
                data={chartData}
                options={chartOptions({
                  yTitle: variable === 'rainfall' ? 'Rainfall (mm/day)' : 'Temperature (°C)',
                  beginAtZero: variable === 'rainfall',
                })}
              />
            </div>
            <div className="context-note">
              <strong>Input days used:</strong> {longDate(data.input_window.start)} to {longDate(data.input_window.end)}.{' '}
              The changes apply only inside Karnataka.
            </div>
          </section>
        </>
      )}
    </div>
  )
}
