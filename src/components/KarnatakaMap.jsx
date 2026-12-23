import { cellColor, legendGradient, legendBounds, legendTicks } from '../styles/dataColors'
import { CITIES, KARNATAKA_LAND_MASK } from './karnatakaGrid'

/** City dots with short labels, drawn in grid units on the 32x32 raster. */
function CityMarkers({ selected, onSelect }) {
  return CITIES.map((city) => {
    const cx = city.x + 0.5
    const cy = 31 - city.y + 0.5
    const short = city.name.replace(' (Pilot)', '')
    // Labels sit left of dots near the eastern edge so they stay inside the state.
    const anchorEnd = city.x > 20
    return (
      <g
        key={city.name}
        className={`city-marker ${selected === city.name ? 'is-selected' : ''}`}
        onClick={() => onSelect?.(city.name)}
        role="button"
        aria-label={`Show ${short} in the chart`}
      >
        <title>{`${short}: click to chart`}</title>
        <circle cx={cx} cy={cy} r="1.3" className="city-hit" />
        <circle cx={cx} cy={cy} r="0.42" className="city-pin" />
        <text
          x={anchorEnd ? cx - 0.8 : cx + 0.8}
          y={cy + 0.35}
          textAnchor={anchorEnd ? 'end' : 'start'}
          className="city-pin-label"
        >
          {short}
        </text>
      </g>
    )
  })
}

/**
 * The 2D Karnataka map: one coloured square per grid cell, with clickable cities.
 *
 * @param {number[][]} grid       32 rows of 32 values; row 0 is the southern edge
 * @param {string} mode           colour scale to use, see cellColor()
 * @param {{x,y}|null} hovered    cell to outline
 * @param {function} onHover      called with (x, y, value) for land cells
 */
export function KarnatakaMap({
  grid, variable, mode, landMask = KARNATAKA_LAND_MASK, gridLineOpacity = '0.12',
  hovered, onHover, onLeave, selectedCity, onSelectCity,
}) {
  return (
    <svg viewBox="0 0 32 32" className="raster-grid-svg" preserveAspectRatio="none">
      {grid.map((row, y) =>
        row.map((val, x) => {
          const isLand = Boolean(landMask[y] && landMask[y][x] > 0.5)
          const isHovered = isLand && hovered && hovered.x === x && hovered.y === y
          return (
            <rect
              key={`${x}-${y}`}
              x={x}
              y={31 - y} // SVG y=0 is the top, grid row 0 is the south
              width="1.05"
              height="1.05"
              fill={cellColor(val, variable, mode, isLand)}
              stroke={isHovered ? 'var(--accent)' : (isLand ? `rgba(255, 255, 255, ${gridLineOpacity})` : 'none')}
              strokeWidth={isHovered ? 0.35 : (isLand ? 0.05 : 0)}
              onMouseEnter={() => { if (isLand) onHover?.(x, y, val) }}
              onMouseLeave={() => onLeave?.()}
              style={{ cursor: isLand ? 'crosshair' : 'default', transition: 'fill 0.15s ease' }}
            />
          )
        })
      )}
      <CityMarkers selected={selectedCity} onSelect={onSelectCity} />
    </svg>
  )
}

/** Colour key for a raster; bounds and gradient come from dataColors.js. */
export function MapLegend({ variable, mode }) {
  const bounds = legendBounds(variable, mode)
  const ticks = legendTicks(variable, mode)
  return (
    <div className="legend-bar-wrap">
      <span className="legend-end">{bounds.low}</span>
      <div className="legend-scale">
        <div
          className="legend-gradient"
          style={{ background: legendGradient(variable, mode) }}
          role="img"
          aria-label={`Colour scale from ${bounds.low} to ${bounds.high}`}
        />
        {ticks && (
          <div className={mode === 'difference' ? 'legend-ticks is-edges' : 'legend-ticks'}>
            {ticks.map((t) => <span key={t}>{t}</span>)}
          </div>
        )}
        {mode === 'anomaly' && (
          <div className="legend-ticks legend-ticks-diverging">
            <span>{variable === 'rainfall' ? 'drier' : 'below'}</span>
            <span>normal</span>
            <span>{variable === 'rainfall' ? 'wetter' : 'above'}</span>
          </div>
        )}
      </div>
      <span className="legend-end">{bounds.high}</span>
    </div>
  )
}
