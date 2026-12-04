import { memo } from 'react'
import { RISK_COLORS, RISK_LABELS, ROUTE_NAMES } from '../lib/risk'
import { formatDuration, formatTime } from '../lib/format'
import type { PlanResponse, RiskLevel } from '../types'
import Icon from './Icon'

interface Props {
  plan: PlanResponse
  selected: number
  onSelect: (index: number) => void
}

function RouteList({ plan, selected, onSelect }: Props) {
  return (
    <section className="panel results-panel" id="route-results" aria-labelledby="results-title" tabIndex={-1}>
      <div className="panel-heading">
        <span className="section-icon"><Icon name="layers" /></span>
        <div>
          <h2 id="results-title">Compare routes</h2>
          <p>{plan.origin.name} to {plan.destination.name}</p>
        </div>
      </div>
      {plan.weather_source === 'simulated' && (
        <div className="weather-notice" role="status">
          <Icon name="cloud" size={19} />
          <div>
            <strong>Simulated weather</strong>
            <p>The live forecast service is rate-limited right now, so these risk levels use simulated weather. Plan again in a minute for a live forecast.</p>
          </div>
        </div>
      )}
      {plan.no_safe_route && (
        <div className="route-advisory" role="alert">
          <Icon name="alert" size={19} />
          <div>
            <strong>No safe route right now</strong>
            <p>Every route crosses No Travel conditions. Consider a later departure or a lighter load.</p>
          </div>
        </div>
      )}
      <ul className="route-list">
        {plan.routes.map((route) => {
          const recommended = route.index === plan.recommended_index
          const active = route.index === selected
          return (
            <li key={route.index}>
              <button type="button" className="route-card" aria-pressed={active} onClick={() => onSelect(route.index)}>
                <span className="route-card-header">
                  <strong>Route {ROUTE_NAMES[route.index]}</strong>
                  {recommended && (plan.no_safe_route
                    ? <span className="recommendation is-unsafe"><Icon name="alert" size={14} /> Least risky</span>
                    : <span className="recommendation"><Icon name="shield" size={14} /> Recommended</span>)}
                  <span className="route-selection">{active && <Icon name="check" size={13} />}</span>
                </span>
                <span className="route-stats">
                  <span><span>Distance</span><strong>{route.distance_mi} mi</strong></span>
                  <span><span>Drive time</span><strong>{formatDuration(route.duration_s)}</strong></span>
                  <span><span>Worst risk</span><strong className="risk-value" data-level={route.max_level}>{RISK_LABELS[route.max_level]}</strong></span>
                </span>
                <span className="route-arrival"><Icon name="clock" size={15} /> Arrives {formatTime(route.arrival)}</span>
                <RiskBar milesByLevel={route.miles_by_level} total={route.distance_mi} />
                <span className="average-risk">Average risk <strong>{route.avg_risk.toFixed(2)}</strong></span>
                {recommended && <span className="recommendation-reason">{plan.recommendation_reason}</span>}
              </button>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

function RiskBar({ milesByLevel, total }: { milesByLevel: Record<string, number>; total: number }) {
  const breakdown = RISK_LABELS.map((label, level) => ({
    label, miles: milesByLevel[label] ?? 0, color: RISK_COLORS[level as RiskLevel],
  })).filter(({ miles }) => miles > 0)
  if (!breakdown.length || total <= 0) return null

  return (
    <span className="risk-bar-wrap">
      <span className="risk-bar" aria-hidden="true">
        {breakdown.map(({ label, miles, color }) => (
          <span key={label} style={{ width: `${(miles / total) * 100}%`, background: color }} />
        ))}
      </span>
      <span className="risk-bar-legend">
        {breakdown.map(({ label, miles, color }) => (
          <span key={label}><i style={{ background: color }} /> {label} {miles} mi</span>
        ))}
      </span>
    </span>
  )
}

export default memo(RouteList)
