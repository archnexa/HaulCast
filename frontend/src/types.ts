export type RiskLevel = 0 | 1 | 2 | 3 | 4

export interface Place {
  name: string
  lat: number
  lon: number
}

export interface Checkpoint {
  mile: number
  lat: number
  lon: number
  eta: string
  wind_mph: number
  gust_mph: number
  rain_in: number
  snow_in: number
  level: RiskLevel
  factor: 'wind' | 'rain' | 'snow' | null
}

export interface Segment {
  level: RiskLevel
  coords: [number, number][]
}

export interface Route {
  index: number
  distance_mi: number
  duration_s: number
  departure: string
  arrival: string
  miles_by_level: Record<string, number>
  avg_risk: number
  max_level: RiskLevel
  checkpoints: Checkpoint[]
  segments: Segment[]
}

export interface HeatPoint {
  lat: number
  lon: number
  s: number[]
}

export interface PlanResponse {
  origin: Place
  destination: Place
  routes: Route[]
  recommended_index: number
  recommendation_reason: string
  no_safe_route: boolean
  weather_source: 'live' | 'simulated'
  heatmap: {
    start_time: string
    hours: number
    grid_step_deg: number
    points: HeatPoint[]
  }
}

export interface TripInput {
  origin: string
  destination: string
  departure: string
  load_lb: number
  interval_mi: 10 | 25 | 50
}
