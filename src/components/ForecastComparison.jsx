import { useState } from 'react'
import { CloudRain, Info, RefreshCw, Thermometer } from 'lucide-react'
import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement,
  LineElement, Tooltip as ChartTooltip, Legend, Filler,
} from 'chart.js'
import { longDate, shortDate } from '../formatDate'
import { chartOptions, lineSeries } from '../styles/chartTheme'
import { DIFFERENCE_BREAKS, SERIES, seriesFor } from '../styles/dataColors'
import { signed } from '../whatIf'
import { KarnatakaMap, MapLegend } from './KarnatakaMap'
import { CITIES, KARNATAKA_LAND_MASK, VAR_NAME, VAR_UNIT } from './karnatakaGrid'
import { NoRainNote } from './NoRainNote'
import '../pages/ModelSimulation.css'
import './ForecastComparison.css'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, ChartTooltip, Legend, Filler)

const VARIABLE_BUTTONS = [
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
  const other = VARIABLE_BUTTONS.find(({ key }) => key !== variable && changedSquares(day, key) >= FEW_SQUARES)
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

/**
 * The variable buttons, day slider, three maps and city chart for one What-If answer.
 * Used by the What-If page and by the pop-up on the History page.
 * `data` is the answer from /api/what-if, and `inputs` are the settings it was made from.
 * `view` is the chosen { variable, leadDay, city }. The page keeps it, so the choice
 * survives a failed run.
 */
export function ForecastComparison({ data, inputs, view, onViewChange, loading = false }) {
  const { variable, leadDay, city } = view
  const setVariable = (value) => onViewChange({ ...view, variable: value })
  const setLeadDay = (value) => onViewChange({ ...view, leadDay: value })
  const setCity = (value) => onViewChange({ ...view, city: value })
  const [hovered, setHovered] = useState(null)

  const day = data.days[leadDay - 1]
  const unit = VAR_UNIT[variable]
  const perDay = variable === 'rainfall' ? 'mm/day' : '°C'

  const series = data.city_timeseries[city]
  const chartData = {
    labels: series.dates.map(shortDate),
    datasets: [
      lineSeries('Original', series[`original_${variable}`], seriesFor('ConvLSTM2D')),
      // Dashed and drawn on top (order -1), so both lines show even when they are equal.
      { ...lineSeries('Changed', series[`changed_${variable}`], SERIES[4], { dashed: true }), order: -1 },
    ],
  }

  return (
    <>
      <section className="sim-controls-bar">
        <div className="control-group">
          <span className="control-label">Variable:</span>
          <div className="pill-group">
            {VARIABLE_BUTTONS.map(({ key, label, icon: Icon }) => (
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

      {(inputs.rainPct !== 0 || inputs.tempC !== 0) && (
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
  )
}
