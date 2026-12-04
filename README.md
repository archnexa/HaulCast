# HaulCast

HaulCast helps truck drivers pick the safest route. Enter an origin, a destination, a departure time and a load weight, and it:

- finds 3 truck routes
- checks the weather along each route at the time the truck will reach each point
- rates the risk from wind, rain and snow, taking the load weight into account
- recommends the safest route and shows everything on a map, with a weather heatmap you can move through the next 48 hours

**Live:** https://haulcast.netlify.app

## Services used

| Service | Used for |
|---|---|
| [TomTom Routing API](https://developer.tomtom.com/routing-api/documentation) | Truck routes and travel times |
| [TomTom Search API](https://developer.tomtom.com/search-api/documentation) | Turning place names into coordinates |
| [Open-Meteo](https://open-meteo.com/) | Hourly wind, rain and snow forecasts (no key needed) |
| [OpenFreeMap](https://openfreemap.org/) | Map tiles (no key needed) |

**Stack:** Django + Django REST Framework (backend), React + TypeScript + MapLibre (frontend).
**Hosting:** backend on PythonAnywhere, frontend on Netlify.

## Running locally

You need Python 3.12+, Node 20+ and a free [TomTom API key](https://developer.tomtom.com/).

**Backend** (http://127.0.0.1:8000)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # add your TOMTOM_API_KEY
python manage.py runserver
```

**Frontend** (http://localhost:5173)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The frontend forwards API calls to the backend automatically.

**Tests**

```bash
cd backend
pytest
```
