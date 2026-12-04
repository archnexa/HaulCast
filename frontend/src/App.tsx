import { useState } from 'react'
import { planTrip } from './api'
import Appearance from './components/Appearance'
import { useAppearance } from './lib/appearance'
import Icon from './components/Icon'
import RouteList from './components/RouteList'
import RouteMap from './components/RouteMap'
import TripForm from './components/TripForm'
import type { PlanResponse, TripInput } from './types'

export default function App() {
  const appearance = useAppearance()
  const [plan, setPlan] = useState<PlanResponse | null>(null)
  const [selected, setSelected] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(input: TripInput) {
    setLoading(true)
    setError(null)
    try {
      const result = await planTrip(input)
      setPlan(result)
      setSelected(result.recommended_index)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app" data-theme={appearance.theme} data-accent={appearance.accent}>
      <header className="app-header">
        <div className="header-inner">
          <div className="brand">
            <span className="brand-mark"><Icon name="route" size={23} /></span>
            <span>Haul<span className="brand-accent">Cast</span></span>
          </div>
          <Appearance {...appearance} />
        </div>
      </header>

      <main className="workspace">
        <div className="page-intro">
          <div className="page-context"><Icon name="cloud" size={17} /> Freight weather planning</div>
          <h1>Route planner</h1>
          <p>Compare truck routes and see what the weather means for your trip.</p>
        </div>

        <div className="planner-grid">
          <section className="panel trip-panel" aria-labelledby="trip-title">
            <div className="panel-heading">
              <span className="section-icon"><Icon name="route" /></span>
              <div>
                <h2 id="trip-title">Trip details</h2>
                <p>Set your stops and vehicle load.</p>
              </div>
            </div>
            <TripForm loading={loading} onSubmit={handleSubmit} />
            {plan && !loading && !error && (
              <div className="trip-feedback">
                <span><Icon name="check" size={16} /> {plan.routes.length} {plan.routes.length === 1 ? 'route' : 'routes'} ready</span>
                <a href="#route-results">Compare routes</a>
              </div>
            )}
            {error && (
              <div className="form-error" role="alert">
                <Icon name="alert" size={19} />
                <div><strong>Couldn’t plan routes</strong><p>{error}</p></div>
              </div>
            )}
          </section>

          <RouteMap plan={plan} selected={selected} onSelect={setSelected} theme={appearance.theme} />
        </div>

        <div className="screen-reader" role="status">
          {loading && 'Planning routes.'}
          {!loading && plan && `${plan.routes.length} routes ready to compare.`}
        </div>
        {plan && <RouteList plan={plan} selected={selected} onSelect={setSelected} />}

        <aside className="risk-note" aria-label="How weather risk is evaluated">
          <span className="section-icon"><Icon name="shield" size={19} /></span>
          <div>
            <strong>Weather risk follows your ETA</strong>
            <p>Wind, rain, and snow are scored at each checkpoint using your estimated arrival time.</p>
          </div>
        </aside>
      </main>
    </div>
  )
}
