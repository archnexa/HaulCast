import { useState, type FormEvent } from 'react'
import type { TripInput } from '../types'
import Icon from './Icon'

interface Props {
  loading: boolean
  onSubmit: (input: TripInput) => void
}

// Matches the server's forecast window.
const MAX_DAYS_AHEAD = 10

function toLocalInput(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function nextHourLocal(): string {
  const d = new Date()
  d.setHours(d.getHours() + 1, 0, 0, 0)
  return toLocalInput(d)
}

function departureBounds() {
  const now = new Date()
  const max = new Date(now)
  max.setDate(max.getDate() + MAX_DAYS_AHEAD)
  return { min: toLocalInput(now), max: toLocalInput(max) }
}

export default function TripForm({ loading, onSubmit }: Props) {
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [departure, setDeparture] = useState(nextHourLocal)
  const [load, setLoad] = useState('40000')
  const [interval, setIntervalMi] = useState<TripInput['interval_mi']>(25)
  const bounds = departureBounds()

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    onSubmit({
      origin: origin.trim(),
      destination: destination.trim(),
      departure: new Date(departure).toISOString(),
      load_lb: Number(load),
      interval_mi: interval,
    })
  }

  function fillExample() {
    setOrigin('Denver, CO')
    setDestination('Salt Lake City, UT')
    setDeparture(nextHourLocal())
    setLoad('40000')
    setIntervalMi(25)
  }

  return (
    <form className="trip-form" id="trip-form" onSubmit={handleSubmit}>
      <div className="location-group">
        <div className="location-fields">
          <label className="field-label">
            Origin
            <span className="field-wrap location-input">
              <Icon name="origin" className="input-icon origin-icon" size={18} />
              <input value={origin} onChange={(e) => setOrigin(e.target.value)} placeholder="e.g. Denver, CO" required pattern=".*\S.*" />
            </span>
          </label>
          <label className="field-label">
            Destination
            <span className="field-wrap location-input">
              <Icon name="pin" className="input-icon" size={18} />
              <input value={destination} onChange={(e) => setDestination(e.target.value)} placeholder="e.g. Salt Lake City, UT" required pattern=".*\S.*" />
            </span>
          </label>
        </div>
        <button type="button" className="icon-button swap-button" aria-label="Swap origin and destination" title="Swap origin and destination"
          disabled={!origin && !destination}
          onClick={() => { setOrigin(destination); setDestination(origin) }}>
          <Icon name="swap" size={17} />
        </button>
      </div>

      <label className="field-label">
        Departure
        <input type="datetime-local" value={departure} min={bounds.min} max={bounds.max}
          onChange={(e) => setDeparture(e.target.value)} required />
      </label>
      <div className="form-row">
        <label className="field-label">
          Load weight
          <span className="field-wrap">
            <input className="unit-input" type="number" min={0} max={200000} step={500} value={load}
              aria-label="Load weight in pounds" onChange={(e) => setLoad(e.target.value)} required />
            <span className="input-unit" aria-hidden="true">lb</span>
          </span>
        </label>
        <label className="field-label">
          Checkpoint every
          <span className="field-wrap">
            <select value={interval} onChange={(e) => setIntervalMi(Number(e.target.value) as TripInput['interval_mi'])}>
              <option value={10}>10 mi</option>
              <option value={25}>25 mi</option>
              <option value={50}>50 mi</option>
            </select>
            <Icon name="chevron" className="select-chevron" size={16} />
          </span>
        </label>
      </div>
      <div className="form-actions">
        <button type="submit" className="primary-button" disabled={loading}>
          {loading ? <span className="spinner" /> : <Icon name="route" size={19} />}
          {loading ? 'Planning routes…' : 'Plan routes'}
        </button>
        <button type="button" className="example-button" onClick={fillExample} disabled={loading}>
          <Icon name="flask" size={16} /> Use an example trip
        </button>
      </div>
    </form>
  )
}
