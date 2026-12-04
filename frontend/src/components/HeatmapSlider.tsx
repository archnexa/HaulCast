import type { CSSProperties } from 'react'
import { formatTime } from '../lib/format'
import Icon from './Icon'

interface Props {
  startTime: string
  hours: number
  hour: number
  visible: boolean
  simulated: boolean
  onHourChange: (hour: number) => void
  onVisibleChange: (visible: boolean) => void
}

export default function HeatmapSlider({ startTime, hours, hour, visible, simulated, onHourChange, onVisibleChange }: Props) {
  const at = new Date(new Date(startTime).getTime() + hour * 3_600_000)
  const label = `+${hour}h · ${formatTime(at)}`
  return (
    <div className="heatmap-slider">
      <div className="timeline-header">
        <label className="heatmap-toggle">
          <input type="checkbox" role="switch" checked={visible} onChange={(e) => onVisibleChange(e.target.checked)} />
          <span className="switch-track" aria-hidden="true" />
          <span>Weather heatmap</span>
        </label>
        {visible && (
          <span className="timeline-time">
            {simulated && <span className="simulated-tag">Simulated</span>}
            <Icon name="clock" size={15} /> {label}
          </span>
        )}
      </div>
      <div className="timeline-controls">
        <span>Departure</span>
        <input
          aria-label="Hours after departure"
          aria-valuetext={label}
          type="range"
          min={0}
          max={hours}
          step={1}
          value={hour}
          style={{ '--timeline-progress': `${hours ? (hour / hours) * 100 : 0}%` } as CSSProperties}
          disabled={!visible}
          onChange={(e) => onHourChange(Number(e.target.value))}
        />
        <span>+{hours}h</span>
      </div>
    </div>
  )
}
