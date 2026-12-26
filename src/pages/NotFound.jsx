import { Link, useLocation } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import './ModelSimulation.css'

/** Shown for any address that is not one of the site's pages. */
export function NotFound() {
  const { pathname } = useLocation()
  return (
    <div className="sim-wrap">
      <section className="sim-header">
        <div>
          <h1 className="sim-title">Page not found</h1>
          <p className="sim-subtitle">There is no page at <strong>{pathname}</strong>. Check the address, or go back to Overview.</p>
        </div>
      </section>
      <p>
        <Link className="preset-btn" to="/"><ArrowLeft size={14} /> Go to Overview</Link>
      </p>
    </div>
  )
}
