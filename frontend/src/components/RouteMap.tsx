import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import Map, {
  Layer,
  Marker,
  Popup,
  Source,
  type HeatmapLayerSpecification,
  type LineLayerSpecification,
  type MapLayerMouseEvent,
  type MapRef,
} from 'react-map-gl/maplibre'
import type { FeatureCollection, LineString, Point } from 'geojson'
import 'maplibre-gl/dist/maplibre-gl.css'
import type { Theme } from '../lib/appearance'
import HeatmapSlider from './HeatmapSlider'
import Icon from './Icon'
import { RISK_COLORS, RISK_LABELS, ROUTE_NAMES, levelColorExpression, withAlpha } from '../lib/risk'
import { formatDuration, formatTime } from '../lib/format'
import type { Checkpoint, PlanResponse, Route } from '../types'

const MAP_STYLES = {
  light: 'https://tiles.openfreemap.org/styles/positron',
  dark: 'https://tiles.openfreemap.org/styles/dark',
}
const INITIAL_VIEW = { longitude: -97, latitude: 38.5, zoom: 3.4 }
const INTERACTIVE_LAYERS = ['checkpoints', 'route-selected', 'routes-other']

// A uniform field of weight w renders at density ≈ w when the kernel radius is 2.5 grid
// cells and intensity cancels the summed Gaussian (≈1.745 per square cell at that radius).
const HEAT_RADIUS_CELLS = 2.5
const HEAT_KERNEL_SUM = 1.745

type Filter = LineLayerSpecification['filter']
type HeatPaint = NonNullable<HeatmapLayerSpecification['paint']>
type HeatRadius = HeatPaint['heatmap-radius']

// Density ≈ score / 5, so each risk level owns a 0.2-wide density band. Hue changes exactly
// at the band edges so the heatmap agrees with the checkpoint colors; alpha rises with risk.
const HEAT_COLOR: HeatPaint['heatmap-color'] = [
  'interpolate',
  ['linear'],
  ['heatmap-density'],
  0, withAlpha(RISK_COLORS[0], 0),
  0.1, withAlpha(RISK_COLORS[0], 0.3),
  0.199, withAlpha(RISK_COLORS[0], 0.4),
  0.2, withAlpha(RISK_COLORS[1], 0.5),
  0.399, withAlpha(RISK_COLORS[1], 0.55),
  0.4, withAlpha(RISK_COLORS[2], 0.6),
  0.599, withAlpha(RISK_COLORS[2], 0.65),
  0.6, withAlpha(RISK_COLORS[3], 0.7),
  0.799, withAlpha(RISK_COLORS[3], 0.72),
  0.8, withAlpha(RISK_COLORS[4], 0.8),
]

type PopupInfo =
  | { kind: 'checkpoint'; lon: number; lat: number; route: Route; checkpoint: Checkpoint }
  | { kind: 'route'; lon: number; lat: number; route: Route }

interface Props {
  plan: PlanResponse | null
  selected: number
  onSelect: (index: number) => void
  theme: Theme
}

export default function RouteMap({ plan, selected, onSelect, theme }: Props) {
  const mapRef = useRef<MapRef>(null)
  const [mapReady, setMapReady] = useState(false)
  const [heatVisible, setHeatVisible] = useState(true)
  const [hourState, setHourState] = useState({ plan, hour: 0 })
  const [popupState, setPopupState] = useState<{ plan: PlanResponse | null; info: PopupInfo | null }>({ plan, info: null })
  const [cursor, setCursor] = useState('')

  // Reset slider and popup whenever a new plan arrives.
  const hour = hourState.plan === plan ? hourState.hour : 0
  const popup = popupState.plan === plan ? popupState.info : null
  const setHour = (h: number) => setHourState({ plan, hour: h })
  const setPopup = (info: PopupInfo | null) => setPopupState({ plan, info })

  const routesGeo = useMemo(() => buildRoutes(plan), [plan])
  const checkpointsGeo = useMemo(() => buildCheckpoints(plan), [plan])
  const heat = useMemo(() => buildHeat(plan), [plan])

  const frameMap = useCallback((animate = true) => {
    const map = mapRef.current
    if (!map) return
    const width = map.getContainer().clientWidth
    const compact = width < 560
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const duration = animate && !reduceMotion ? 650 : 0
    if (!plan) {
      const zoom = INITIAL_VIEW.zoom + Math.log2(Math.min(1, Math.max(width, 260) / 830))
      map.easeTo({ center: [INITIAL_VIEW.longitude, INITIAL_VIEW.latitude], zoom, pitch: 0, bearing: 0, duration })
      return
    }
    let west = Infinity
    let south = Infinity
    let east = -Infinity
    let north = -Infinity
    for (const route of plan.routes) {
      for (const segment of route.segments) {
        for (const [lon, lat] of segment.coords) {
          west = Math.min(west, lon)
          south = Math.min(south, lat)
          east = Math.max(east, lon)
          north = Math.max(north, lat)
        }
      }
    }
    if (!Number.isFinite(west)) return
    map.fitBounds(
      [[west, south], [east, north]],
      { padding: { top: 44, bottom: 64, left: compact ? 40 : 68, right: compact ? 60 : 82 },
        maxZoom: 14, pitch: 0, bearing: 0, duration },
    )
  }, [plan])

  useEffect(() => {
    if (plan) frameMap()
  }, [frameMap, plan])

  function zoomBy(step: number) {
    const map = mapRef.current
    if (!map) return
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    map.zoomTo(map.getZoom() + step, { duration: reduceMotion ? 0 : 240 })
  }

  const selectedFilter = useMemo<Filter>(() => ['==', ['get', 'route'], selected], [selected])
  const otherFilter = useMemo<Filter>(() => ['!=', ['get', 'route'], selected], [selected])

  const heatPaint = useMemo<HeatPaint>(
    () => ({
      'heatmap-weight': ['/', ['get', `h${hour}`], 5],
      'heatmap-intensity': heat.intensity,
      'heatmap-radius': heat.radius,
      'heatmap-opacity': 0.85,
      'heatmap-color': HEAT_COLOR,
    }),
    [hour, heat.radius, heat.intensity],
  )

  function handleClick(e: MapLayerMouseEvent) {
    const feature = e.features?.[0]
    if (!plan || !feature) {
      setPopup(null)
      return
    }
    const route = plan.routes.find((item) => item.index === feature.properties.route)
    if (!route) return
    if (feature.layer.id === 'checkpoints') {
      const checkpoint = route.checkpoints[feature.properties.idx as number]
      setPopup({ kind: 'checkpoint', lon: checkpoint.lon, lat: checkpoint.lat, route, checkpoint })
    } else {
      onSelect(route.index)
      setPopup({ kind: 'route', lon: e.lngLat.lng, lat: e.lngLat.lat, route })
    }
  }

  return (
    <section className="panel map-panel" aria-labelledby="map-title">
      <div className="map-heading">
        <div className="panel-heading">
          <span className="section-icon"><Icon name="map" /></span>
          <div>
            <h2 id="map-title">Weather map</h2>
            <p>Explore route conditions</p>
          </div>
        </div>
        <button type="button" className="secondary-button reset-view" onClick={() => frameMap()}
          disabled={!mapReady} aria-label={plan ? 'Fit routes to map' : 'Reset map view'} title={plan ? 'Fit routes to map' : 'Reset map view'}>
          <Icon name="scan" size={17} /><span>{plan ? 'Fit routes' : 'Reset view'}</span>
        </button>
      </div>
      <div className="map-wrap">
        <Map
          ref={mapRef}
          style={{ position: 'absolute', inset: 0 }}
          initialViewState={INITIAL_VIEW}
          mapStyle={MAP_STYLES[theme]}
          attributionControl={{ compact: true }}
          interactiveLayerIds={INTERACTIVE_LAYERS}
          cursor={cursor}
          onMouseEnter={() => setCursor('pointer')}
          onMouseLeave={() => setCursor('')}
          onClick={handleClick}
          onLoad={() => { setMapReady(true); frameMap(false) }}
        >
          <Source id="heat" type="geojson" data={heat.geojson}>
            <Layer
              id="heat"
              type="heatmap"
              layout={{ visibility: heatVisible ? 'visible' : 'none' }}
              paint={heatPaint}
            />
          </Source>

          <Source id="routes" type="geojson" data={routesGeo}>
            <Layer
              id="routes-other"
              type="line"
              filter={otherFilter}
              layout={{ 'line-cap': 'round', 'line-join': 'round' }}
              paint={{ 'line-color': theme === 'dark' ? '#9aacc0' : '#61758c', 'line-width': 4, 'line-opacity': 0.75 }}
            />
            <Layer
              id="route-selected-casing"
              type="line"
              filter={selectedFilter}
              layout={{ 'line-cap': 'round', 'line-join': 'round' }}
              paint={{ 'line-color': theme === 'dark' ? '#102134' : '#ffffff', 'line-width': 9 }}
            />
            <Layer
              id="route-selected"
              type="line"
              filter={selectedFilter}
              layout={{ 'line-cap': 'round', 'line-join': 'round' }}
              paint={{ 'line-color': levelColorExpression, 'line-width': 6 }}
            />
          </Source>

          <Source id="checkpoints" type="geojson" data={checkpointsGeo}>
            <Layer
              id="checkpoints"
              type="circle"
              filter={selectedFilter}
              paint={{
                'circle-radius': ['interpolate', ['linear'], ['zoom'], 4, 4, 10, 7],
                'circle-color': levelColorExpression,
                'circle-stroke-color': '#ffffff',
                'circle-stroke-width': 2,
              }}
            />
          </Source>

          {plan && (
            <>
              <Marker longitude={plan.origin.lon} latitude={plan.origin.lat} color="#1f3b57" />
              <Marker longitude={plan.destination.lon} latitude={plan.destination.lat} color="#0b8a83" />
            </>
          )}

          {popup && (
            <Popup longitude={popup.lon} latitude={popup.lat} onClose={() => setPopup(null)} closeOnClick={false}
              maxWidth="280px" offset={12}>
              {popup.kind === 'checkpoint' ? (
                <CheckpointDetails route={popup.route} checkpoint={popup.checkpoint} />
              ) : (
                <RouteSummary route={popup.route} recommended={popup.route.index === plan?.recommended_index}
                  unsafe={Boolean(plan?.no_safe_route)} />
              )}
            </Popup>
          )}
        </Map>

        {!plan && (
          <div className="map-empty">
            <span className="section-icon"><Icon name="cloud" size={19} /></span>
            <div>
              <strong>Your route forecast</strong>
              <p>Plan a trip to see weather risk along each route.</p>
            </div>
          </div>
        )}
        <div className="map-zoom" role="group" aria-label="Map zoom">
          <button className="icon-button" type="button" aria-label="Zoom in" title="Zoom in" disabled={!mapReady}
            onClick={() => zoomBy(1)}><Icon name="plus" size={19} /></button>
          <button className="icon-button" type="button" aria-label="Zoom out" title="Zoom out" disabled={!mapReady}
            onClick={() => zoomBy(-1)}><Icon name="minus" size={19} /></button>
        </div>
      </div>
      {plan && (
        <HeatmapSlider
          startTime={plan.heatmap.start_time}
          hours={plan.heatmap.hours}
          hour={hour}
          visible={heatVisible}
          simulated={plan.weather_source === 'simulated'}
          onHourChange={setHour}
          onVisibleChange={setHeatVisible}
        />
      )}
      <Legend />
    </section>
  )
}

function CheckpointDetails({ route, checkpoint }: { route: Route; checkpoint: Checkpoint }) {
  return (
    <div className="popup">
      <strong>
        Route {ROUTE_NAMES[route.index]} · mile {checkpoint.mile}
      </strong>
      <div>ETA {formatTime(checkpoint.eta)}</div>
      <div>
        Wind {checkpoint.wind_mph} mph (gusts {checkpoint.gust_mph}) · Rain {checkpoint.rain_in} in/hr · Snow{' '}
        {checkpoint.snow_in} in/hr
      </div>
      <div className="risk-value" data-level={checkpoint.level}>
        {RISK_LABELS[checkpoint.level]}
        {checkpoint.factor && ` (${checkpoint.factor})`}
      </div>
    </div>
  )
}

function RouteSummary({ route, recommended, unsafe }: { route: Route; recommended: boolean; unsafe: boolean }) {
  return (
    <div className="popup">
      <strong>
        Route {ROUTE_NAMES[route.index]}
        {recommended && (unsafe ? ' · Least risky' : ' · Recommended')}
      </strong>
      <div>
        {route.distance_mi} mi · {formatDuration(route.duration_s)}
      </div>
      <div>Arrive {formatTime(route.arrival)}</div>
      <div>Avg risk {route.avg_risk.toFixed(2)}</div>
      <div>
        High {route.miles_by_level.High} mi · Severe {route.miles_by_level.Severe} mi · No Travel{' '}
        {route.miles_by_level['No Travel']} mi
      </div>
    </div>
  )
}

function Legend() {
  return (
    <div className="map-legend">
      <strong>Weather risk</strong>
      <ul className="legend" aria-label="Weather risk levels">
        {RISK_LABELS.map((label, level) => (
          <li key={label}>
            <i style={{ background: RISK_COLORS[level as keyof typeof RISK_COLORS] }} />
            {label}
          </li>
        ))}
      </ul>
    </div>
  )
}

const EMPTY: FeatureCollection<never> = { type: 'FeatureCollection', features: [] }

function buildRoutes(plan: PlanResponse | null): FeatureCollection<LineString> {
  if (!plan) return EMPTY
  return {
    type: 'FeatureCollection',
    features: plan.routes.flatMap((route) =>
      route.segments.map((segment) => ({
        type: 'Feature' as const,
        properties: { route: route.index, level: segment.level },
        geometry: { type: 'LineString' as const, coordinates: segment.coords },
      })),
    ),
  }
}

function buildCheckpoints(plan: PlanResponse | null): FeatureCollection<Point> {
  if (!plan) return EMPTY
  return {
    type: 'FeatureCollection',
    features: plan.routes.flatMap((route) =>
      route.checkpoints.map((c, idx) => ({
        type: 'Feature' as const,
        properties: { route: route.index, level: c.level, idx },
        geometry: { type: 'Point' as const, coordinates: [c.lon, c.lat] },
      })),
    ),
  }
}

function buildHeat(plan: PlanResponse | null): { geojson: FeatureCollection<Point>; radius: HeatRadius; intensity: number } {
  if (!plan || !plan.heatmap.points.length) return { geojson: EMPTY, radius: 1, intensity: 1 }
  const { points, grid_step_deg: step } = plan.heatmap
  const geojson: FeatureCollection<Point> = {
    type: 'FeatureCollection',
    features: points.map((p) => ({
      type: 'Feature',
      properties: Object.fromEntries(p.s.map((score, h) => [`h${h}`, score])),
      geometry: { type: 'Point', coordinates: [p.lon, p.lat] },
    })),
  }
  // Scale the kernel with zoom so it always spans the same ground distance as the grid.
  const radiusAtZoom0 = (HEAT_RADIUS_CELLS * step * 512) / 360
  const radius: HeatRadius = ['interpolate', ['exponential', 2], ['zoom'], 0, radiusAtZoom0, 12, radiusAtZoom0 * 2 ** 12]
  // Mercator stretches latitude rows apart by 1/cos(lat), thinning the summed density.
  const meanLat = points.reduce((sum, p) => sum + p.lat, 0) / points.length
  const intensity = 1 / (HEAT_KERNEL_SUM * Math.cos((meanLat * Math.PI) / 180))
  return { geojson, radius, intensity }
}
