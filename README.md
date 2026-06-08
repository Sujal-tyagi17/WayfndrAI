<p align="center">
  <img src="https://img.shields.io/badge/WayfndrAI-Travel%20Planner-FF6B6B?style=for-the-badge&logo=compass&logoColor=white" alt="WayfndrAI" />
</p>

<h1 align="center">🧭 WayfndrAI</h1>

<p align="center">
  <strong>Multi-Agent AI Travel Planner with MCP Architecture</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat-square&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Vite-5.0-646CFF?style=flat-square&logo=vite&logoColor=white" />
  <img src="https://img.shields.io/badge/Tailwind%20CSS-CDN-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" />
  <img src="https://img.shields.io/badge/MCP-Model%20Context%20Protocol-FF6B6B?style=flat-square" />
  <img src="https://img.shields.io/badge/A2A-Agent%20to%20Agent-5DD9D0?style=flat-square" />
</p>

<p align="center">
  An intelligent travel planning platform powered by a multi-agent system that coordinates <strong>flight estimation</strong>, <strong>hotel discovery</strong>, <strong>weather forecasting</strong>, and <strong>itinerary generation</strong> — all using live, free API data sources.
</p>

---

## ✨ Features

### 🤖 Multi-Agent Architecture
| Agent | Role | Data Source |
|-------|------|-------------|
| **Flight Search Agent** | Estimates flight pricing by distance | Haversine formula + configurable rates |
| **Hotel Recommendation Agent** | Discovers real hotels near your destination | OpenStreetMap (Overpass API) |
| **Weather Information Agent** | Provides 5-day forecasts with packing tips | Open-Meteo API |
| **Itinerary Planning Agent** | Coordinates all agents into a day-by-day plan | Python orchestrator |

### 🔌 MCP Server Tools (Model Context Protocol)
The backend exposes **FastMCP tools** that can be consumed by any MCP-compatible client:
- `platform_status` — Check agent & server readiness
- `flight_search_agent` — Get flight options for a route
- `hotel_recommendation_agent` — Find hotels at a destination
- `weather_information_agent` — Get weather forecast
- `itinerary_planning_agent` — Generate a complete travel plan

### 🌐 Live Data — No API Keys Required
All core features work out of the box using **free, open APIs**:
- **[Nominatim](https://nominatim.openstreetmap.org/)** — Geocoding (any city, region, or country)
- **[Open-Meteo](https://open-meteo.com/)** — Weather forecasts
- **[Overpass API](https://overpass-api.de/)** — Hotels, attractions, airports from OpenStreetMap
- **[Wikipedia API](https://en.wikipedia.org/api/rest_v1/)** — Destination summaries

### 🎨 Premium Dark-Mode UI
- Glassmorphism panels with coral glow hover effects
- Real-time AI orchestration pipeline visualization
- Interactive flight & hotel card selection
- SVG donut expense chart with spending analysis
- Vertical timeline itinerary with day-by-day navigation
- Canvas confetti animations
- AI chat assistant with quick-action chips

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (Vite + Tailwind)                │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │ agents.js│→ │ components.js│→ │       main.js          │ │
│  │ (Bridge) │  │ (UI Render)  │  │ (App Controller)       │ │
│  └────┬─────┘  └──────────────┘  └────────────────────────┘ │
│       │ POST /plan, /chat                                    │
├───────┼─────────────────────────────────────────────────────┤
│       ▼           BACKEND (FastAPI)                          │
│  ┌─────────┐  ┌──────────────────┐  ┌───────────────────┐  │
│  │ app.py  │→ │ itinerary_agent  │→ │ live_orchestrator  │  │
│  │ (API)   │  │ (Coordinator)    │  │ (Heavy Lifting)    │  │
│  └─────────┘  └───────┬──────────┘  └───────────────────┘  │
│                       │                                      │
│          ┌────────────┼────────────┐                         │
│          ▼            ▼            ▼                         │
│  ┌─────────────┐ ┌──────────┐ ┌──────────┐                 │
│  │ travel_mcp  │ │weather_mcp│ │ maps_mcp │  ← MCP Tools   │
│  │ (Flights &  │ │(Open-Meteo│ │(Nominatim│                 │
│  │  Hotels)    │ │ Forecast) │ │+Overpass)│                 │
│  └──────┬──────┘ └─────┬────┘ └────┬─────┘                 │
│         │              │           │                         │
├─────────┼──────────────┼───────────┼────────────────────────┤
│         ▼              ▼           ▼     EXTERNAL APIs       │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│   │ Overpass │  │Open-Meteo│  │Nominatim │  │Wikipedia │   │
│   │ (OSM)    │  │(Weather) │  │(Geocode) │  │(Summary) │   │
│   └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** (for Vite dev server)

### 1. Clone the repo
```bash
git clone https://github.com/Sujal-tyagi17/WayfndrAI.git
cd WayfndrAI
```

### 2. Set up the backend
```bash
# Create and activate virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 3. Configure environment
```bash
cp .env.example .env
# Edit .env with your values (optional — works without any keys)
```

### 4. Start the backend server
```bash
uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

### 5. Start the frontend dev server
```bash
# In a new terminal
npm install
npm run dev
```

### 6. Open the app
Visit **http://localhost:3000** — the app auto-generates a default Tokyo travel plan on load.

---

## 📁 Project Structure

```
WayfndrAI/
├── backend/
│   ├── agents/                  # Agent stubs (flight, hotel, weather, itinerary)
│   │   ├── flight_agent.py      # Flight search coordinator
│   │   ├── hotel_agent.py       # Hotel search coordinator
│   │   ├── weather_agent.py     # Weather forecast coordinator
│   │   └── itinerary_agent.py   # Master orchestrator (A2A)
│   ├── mcp/                     # MCP tool modules
│   │   ├── maps_mcp.py          # Nominatim geocoding + Overpass POI search
│   │   ├── travel_mcp.py        # Flight estimator + hotel search
│   │   ├── weather_mcp.py       # Open-Meteo forecast client
│   │   └── cache.py             # In-memory TTL cache decorator
│   ├── app.py                   # FastAPI application & API routes
│   ├── live_orchestrator.py     # Core orchestration engine
│   ├── mcp_server.py            # FastMCP server (exposes tools)
│   ├── google_ai.py             # Google AI / Gemini proxy (optional)
│   ├── schemas.py               # Pydantic request models
│   ├── load_env.py              # Minimal .env loader
│   └── requirements.txt         # Python dependencies
├── src/
│   ├── agents.js                # Frontend ↔ Backend bridge
│   ├── components.js            # UI component builders
│   ├── main.js                  # Application controller
│   └── styles.css               # Custom CSS (glassmorphism, animations)
├── index.html                   # Main SPA page
├── vite.config.js               # Vite dev server config
├── package.json                 # Node.js project config
├── .env.example                 # Environment template
├── ENVIRONMENT.md               # Environment setup guide
└── README.md
```

---

## 🔗 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Server health + platform status |
| `GET` | `/platform` | Agent & MCP server snapshot |
| `POST` | `/plan` | Generate a full travel itinerary |
| `POST` | `/chat` | Modify an existing plan via natural language |
| `POST` | `/mcp/flight_search` | Direct MCP flight tool |
| `POST` | `/mcp/hotel_search` | Direct MCP hotel tool |
| `POST` | `/mcp/get_forecast` | Direct MCP weather tool |
| `POST` | `/mcp/geocode` | Direct MCP geocoding tool |
| `POST` | `/mcp/places_nearby` | Direct MCP POI search tool |

### Example: Generate a travel plan
```bash
curl -X POST http://localhost:8000/plan \
  -H "Content-Type: application/json" \
  -d '{"destinationQuery": "Tokyo, Japan", "originQuery": "New York", "budget": "Mid-range", "style": "Cultural", "durationDays": 5}'
```

### Example: Modify a plan via chat
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "make it cheaper and add adventure activities", "currentPlan": { ... }}'
```

---

## 💬 Chat Commands

The AI chat assistant understands natural language modifications:

| Command | Effect |
|---------|--------|
| "make it cheaper" / "budget" / "economy" | Switch to Economy tier |
| "upgrade to luxury" / "premium" | Switch to Luxury tier |
| "adventure" / "hiking" / "thrill" | Change style to Adventure |
| "cultural" / "museum" / "historical" | Change style to Cultural |
| "relaxed" / "chill" / "leisure" | Change style to Relaxed |
| "family" / "kids" | Change style to Family |
| "change to 6 days" | Adjust trip duration (3–7 days) |
| "tokyo" / "rome" / "bali" / etc. | Change destination |

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Backend** | Python + FastAPI | REST API server |
| **MCP** | FastMCP (mcp>=1.9) | Model Context Protocol tools |
| **Frontend** | Vanilla JS + Vite | SPA with hot reload |
| **Styling** | Tailwind CSS (CDN) | Utility-first dark theme |
| **Typography** | Playfair Display, Plus Jakarta Sans, Space Mono | Premium font system |
| **Icons** | Material Symbols Outlined | Google Material Design |
| **Geocoding** | Nominatim (OSM) | Free address/city search |
| **Weather** | Open-Meteo | Free 7-day forecast |
| **POI Data** | Overpass API (OSM) | Hotels, attractions, airports |
| **Summaries** | Wikipedia REST API | Destination descriptions |

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

<p align="center">
  Built with ❤️ by <a href="https://github.com/Sujal-tyagi17">Sujal Tyagi</a>
</p>
