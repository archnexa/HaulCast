import type { CircleLayerSpecification } from 'react-map-gl/maplibre'
import type { RiskLevel } from '../types'

export const RISK_LABELS = ['Low', 'Moderate', 'High', 'Severe', 'No Travel'] as const

export const RISK_COLORS: Record<RiskLevel, string> = {
  0: '#2e9d57',
  1: '#e9b824',
  2: '#f07c1b',
  3: '#d7263d',
  4: '#5b1a8c',
}

export const ROUTE_NAMES = ['A', 'B', 'C']

type ColorProperty = NonNullable<CircleLayerSpecification['paint']>['circle-color']

// MapLibre expression mapping a numeric `level` property to its color.
export const levelColorExpression: ColorProperty = [
  'match',
  ['get', 'level'],
  0, RISK_COLORS[0],
  1, RISK_COLORS[1],
  2, RISK_COLORS[2],
  3, RISK_COLORS[3],
  RISK_COLORS[4],
]

export function withAlpha(hex: string, alpha: number): string {
  const n = parseInt(hex.slice(1), 16)
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`
}
