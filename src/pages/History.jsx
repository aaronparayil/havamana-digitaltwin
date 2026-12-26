import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AlertCircle, Eye, RefreshCw, Trash2 } from 'lucide-react'
import { requestJson } from '../api'
import { RunDetails } from '../components/RunDetails'
import { indianTime, longDate } from '../formatDate'
import { signed, toInputs } from '../whatIf'
import './ModelSimulation.css'
import './History.css'

export function History() {
  const [runs, setRuns] = useState(null) // null until the list has loaded
  const [error, setError] = useState(null)
  const [askingId, setAskingId] = useState(null) // the run whose "Delete?" question is open
  const [deletingId, setDeletingId] = useState(null)
  const [viewing, setViewing] = useState(null) // the run shown in the pop-up
  const navigate = useNavigate()

  const load = useCallback(async () => {
    setError(null)
    try {
      setRuns((await requestJson('/api/runs')).runs)
    } catch (err) {
      setRuns(null)
      setError(err.message)
    }
  }, [])

  useEffect(() => { load() }, [load])

  // The What-If page reads these inputs when it opens, and runs them.
  const edit = (run) => navigate('/scenarios', { state: { inputs: toInputs(run) }, viewTransition: true })

  const remove = async (run) => {
    setDeletingId(run.id)
    setError(null)
    try {
      await requestJson(`/api/runs/${run.id}`, { method: 'DELETE' })
      setRuns((list) => list.filter((r) => r.id !== run.id))
    } catch (err) {
      // 404: it was already deleted, for example in another tab.
      if (err.status === 404) setRuns((list) => list.filter((r) => r.id !== run.id))
      else setError(err.message)
    }
    setDeletingId(null)
    setAskingId(null)
  }

  return (
    <div className="sim-wrap">
      <section className="sim-header" data-tour="history">
        <div>
          <h1 className="sim-title">History</h1>
          <p className="sim-subtitle">
            What-If runs you saved. The average changes are over Karnataka and all 14 forecast days.
          </p>
        </div>
      </section>

      {error && (
        <div className="demo-banner history-error" role="alert">
          <AlertCircle size={16} />
          <div><strong>{runs ? 'The run was not deleted.' : 'Saved runs cannot be shown.'}</strong> {error}</div>
          {!runs && <button className="preset-btn" onClick={load}><RefreshCw size={14} /> Try again</button>}
        </div>
      )}

      {!runs && !error && (
        <div className="history-message" role="status"><RefreshCw size={16} className="spin" /> Loading saved runs…</div>
      )}

      {runs?.length === 0 && (
        <div className="history-message" role="status">
          <span>
            <strong>No saved runs yet.</strong> Go to <Link to="/scenarios" viewTransition>What-If</Link>, run a change
            and press “Save run”.
          </span>
        </div>
      )}

      {runs?.length > 0 && (
        <section className="benchmark-table-card">
          <div className="benchmark-table-wrap">
            <table className="benchmark-table history-table">
              <caption className="sr-only">Saved What-If runs, newest first</caption>
              <thead>
                <tr>
                  <th scope="col" rowSpan={2}>Name</th>
                  <th scope="col" rowSpan={2}>Start date</th>
                  <th scope="colgroup" colSpan={2}>Input change</th>
                  <th scope="colgroup" colSpan={3}>Average forecast change</th>
                  <th scope="col" rowSpan={2}>Saved (Indian time)</th>
                  <th scope="col" rowSpan={2}><span className="sr-only">Actions</span></th>
                </tr>
                <tr>
                  <th scope="col">Rainfall</th>
                  <th scope="col">Temp</th>
                  <th scope="col">Rainfall</th>
                  <th scope="col">Max temp</th>
                  <th scope="col">Min temp</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => {
                  const label = run.name ?? `run from ${longDate(run.start_date)}`
                  return (
                    <tr key={run.id} data-run={run.id}>
                      <td className="history-name">{run.name ?? <em>No name</em>}</td>
                      <td>{longDate(run.start_date)}</td>
                      <td>{signed(run.rainfall_change_pct, 0)}%</td>
                      <td>{signed(run.temperature_change_c, 1)} °C</td>
                      <td>{signed(run.results.rainfall.mean_change)} mm/day</td>
                      <td>{signed(run.results.tmax.mean_change)} °C</td>
                      <td>{signed(run.results.tmin.mean_change)} °C</td>
                      <td>{indianTime(run.created_at)}</td>
                      <td>
                        {askingId === run.id ? (
                          <div className="history-actions" role="group" aria-label={`Delete ${label}?`}>
                            <span>Delete?</span>
                            <button className="preset-btn is-danger" onClick={() => remove(run)} disabled={deletingId !== null}>
                              {deletingId === run.id ? 'Deleting…' : 'Yes, delete'}
                            </button>
                            <button className="preset-btn" autoFocus onClick={() => setAskingId(null)} disabled={deletingId !== null}>
                              Cancel
                            </button>
                          </div>
                        ) : (
                          <div className="history-actions">
                            <button className="preset-btn" aria-label={`View ${label}`} onClick={() => setViewing(run)}>
                              <Eye size={14} /> View
                            </button>
                            <button className="preset-btn" aria-label={`Delete ${label}`} onClick={() => setAskingId(run.id)}>
                              <Trash2 size={14} /> Delete
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {viewing && <RunDetails run={viewing} onClose={() => setViewing(null)} onEdit={() => edit(viewing)} />}
    </div>
  )
}
