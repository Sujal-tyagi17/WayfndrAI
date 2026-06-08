# 🧭 WayfndrAI

An AI-powered multi-agent travel planning platform. WayfndrAI coordinates specialized agents — flights, hotels, weather, and itinerary — through a Model Context Protocol (MCP) architecture to generate personalized travel plans using live, free API data sources.

---

## 📸 Interface Preview

### Compliance Dashboard & Trip Planner
Real-time AI orchestration pipeline, agent status monitoring, and one-click trip generation.

<!-- ![WayfndrAI Dashboard](screenshots/dashboard.png) -->

### Day-by-Day Itinerary Timeline
Vertical timeline with interactive day tabs, flight & hotel selection cards, and weather forecasts.

<!-- ![Itinerary View](screenshots/itinerary.png) -->

### AI Travel Chat Assistant
Conversational interface to modify trips — change budget, style, destination, or duration with natural language.

<!-- ![Chat Assistant](screenshots/chat.png) -->

### Expense Intelligence Dashboard
SVG donut charts, spending breakdown, transaction logs, and AI-powered budgeting tips.

<!-- ![Expense Dashboard](screenshots/expenses.png) -->

---

## 🛠 Tech Stack

### Backend
| Component | Technology |
|-----------|-----------|
| Framework | FastAPI (Python) |
| MCP Server | FastMCP (`mcp>=1.9`) |
| Geocoding | Nominatim (OpenStreetMap) |
| Weather | Open-Meteo API |
| POI / Hotels / Airports | Overpass API (OpenStreetMap) |
| Destination Summaries | Wikipedia REST API |
| Flight Estimation | Distance-based Haversine calculator |

### Frontend
| Component | Technology |
|-----------|-----------|
| Build Tool | Vite 5 |
| Styling | Tailwind CSS (CDN) + Custom CSS |
| Typography | Playfair Display (headings), Plus Jakarta Sans (body), Space Mono (data) |
| Icons | Google Material Symbols |

### Agent Architecture
| Agent | Role | Source |
|-------|------|--------|
| Flight Search Agent | Estimates flight pricing by route distance | `travel_mcp.py` |
| Hotel Recommendation Agent | Finds real hotels near destination | `maps_mcp.py` → Overpass |
| Weather Information Agent | 5-day forecast with packing advice | `weather_mcp.py` → Open-Meteo |
| Itinerary Planning Agent | Orchestrates all agents into a day-by-day plan | `itinerary_agent.py` |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+

### 1. Clone the Repository
```bash
git clone https://github.com/Sujal-tyagi17/WayfndrAI.git
cd WayfndrAI
```

### 2. Setup Environment Variables
Create a `.env` file in the root directory:
```
GOOGLE_AI_API_KEY=your-api-key-here
PRICE_PER_KM_USD=0.12
FLIGHT_BASE_USD=50.0
```
> **Note:** The app works fully without any API keys — all core features use free, open APIs.

### 3. Run the Backend Server
```bash
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows
# source .venv/bin/activate       # macOS/Linux

# Install dependencies
pip install -r backend/requirements.txt

# Start the server
uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```
The API server will run at `http://127.0.0.1:8000`.

### 4. Run the Frontend Dev Server
```bash
# In a new terminal
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## 🔗 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Server health + platform status |
| `GET` | `/platform` | Agent & MCP server readiness |
| `POST` | `/plan` | Generate a complete travel itinerary |
| `POST` | `/chat` | Modify a plan via natural language |
| `POST` | `/mcp/flight_search` | MCP flight search tool |
| `POST` | `/mcp/hotel_search` | MCP hotel search tool |
| `POST` | `/mcp/get_forecast` | MCP weather forecast tool |
| `POST` | `/mcp/geocode` | MCP geocoding tool |
| `POST` | `/mcp/places_nearby` | MCP nearby POI search tool |

---

## 💬 Chat Commands

| Command | Effect |
|---------|--------|
| "make it cheaper" | Switch to Economy tier |
| "upgrade to luxury" | Switch to Luxury tier |
| "adventure style" | Change to Adventure activities |
| "cultural" / "museum" | Change to Cultural activities |
| "relaxed" / "chill" | Change to Relaxed activities |
| "change to 6 days" | Adjust duration (3–7 days) |
| "tokyo" / "rome" / "bali" | Change destination |

---

## 📁 Project Structure

```
WayfndrAI/
├── backend/
│   ├── agents/               # Agent stubs (flight, hotel, weather, itinerary)
│   ├── mcp/                  # MCP tool modules (maps, travel, weather, cache)
│   ├── app.py                # FastAPI routes
│   ├── live_orchestrator.py  # Core orchestration engine
│   ├── mcp_server.py         # FastMCP server
│   └── requirements.txt
├── src/
│   ├── agents.js             # Frontend ↔ Backend bridge
│   ├── components.js         # UI component builders
│   ├── main.js               # App controller
│   └── styles.css            # Custom animations & glassmorphism
├── index.html
├── vite.config.js
└── package.json
```

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

<p align="center">
  Built with ❤️ by <a href="https://github.com/Sujal-tyagi17">Sujal Tyagi</a>
</p>
