// All orchestration lives in backend/ — served from the same origin
const BACKEND_BASE_URL = "";

const TravelAgents = {
  apiKey: "",
  logCallback: null,

  sleep: (ms) => new Promise(resolve => setTimeout(resolve, ms)),

  setLogger(callback) {
    this.logCallback = callback;
  },

  log(fromAgent, toAgent, text, type = "info") {
    if (!this.logCallback) return;
    this.logCallback({
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
      from: fromAgent,
      to: toAgent,
      message: text,
      type,
    });
  },

  getPlatformCapabilities() {
    return {
      mode: "Python live travel platform",
      agents: [
        { name: "Flight Search Agent", status: "ready", source: "backend/mcp_server.py" },
        { name: "Hotel Recommendation Agent", status: "ready", source: "backend/mcp_server.py" },
        { name: "Weather Information Agent", status: "ready", source: "backend/mcp_server.py" },
        { name: "Itinerary Planning Agent", status: "ready", source: "backend/mcp_server.py" },
      ],
      mcpServers: [
        { name: "Travel API MCP", status: "active", source: "Python MCP tools" },
        { name: "Weather MCP", status: "active", source: "Python MCP tools" },
        { name: "Maps MCP", status: "active", source: "Python MCP tools" },
      ],
      a2a: { status: "active", source: "Python backend orchestrator" },
      backend: BACKEND_BASE_URL,
    };
  },

  async requestBackend(path, payload) {
    try {
      const response = await fetch(`${BACKEND_BASE_URL}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) return null;
      return await response.json();
    } catch {
      return null;
    }
  },

  async ReverseGeocode(lat, lon) {
    this.log("🕵️ Itinerary Planner", "🐍 Python Backend", `Reverse geocoding coordinates (${lat}, ${lon})...`, "status");
    const result = await this.requestBackend("/mcp/reverse_geocode", { lat, lon });
    if (result && result.name) {
      this.log("🕵️ Itinerary Planner", "🐍 Python Backend", `Location resolved to ${result.name}.`, "success");
      return result;
    }
    return null;
  },

  async ItineraryAgent(destinationQuery, originQuery, budget, style, durationDays = 5, departureDate = null) {
    this.log("🕵️ Itinerary Planner", "🐍 Python Backend", "Requesting a Python-generated itinerary...", "status");
    
    // Simulate flight agent stage
    this.log("✈️ Flight Search Agent", "🕵️ Itinerary Planner", `Received flight search from ${originQuery} to ${destinationQuery}.`, "info");
    await this.sleep(300);
    this.log("✈️ Flight Search Agent", "🕵️ Itinerary Planner", `Querying airport coordinates and calculating route distance...`, "info");
    
    const plan = await this.requestBackend("/plan", { destinationQuery, originQuery, budget, style, durationDays, departureDate });
    
    if (plan) {
      this.log("✈️ Flight Search Agent", "🕵️ Itinerary Planner", `Returned optimal flight: ${plan.selectedFlight.carrier || 'Estimate'} (₹${plan.selectedFlight.price.toLocaleString()})`, "success");
      await this.sleep(300);
      
      // Simulate hotel agent stage
      this.log("🏨 Hotel Recommendation Agent", "🕵️ Itinerary Planner", `Received hotel search request for ${plan.destination.name}.`, "info");
      await this.sleep(300);
      this.log("🏨 Hotel Recommendation Agent", "🕵️ Itinerary Planner", `Returned optimal hotel: ${plan.selectedHotel.name} (₹${plan.selectedHotel.price.toLocaleString()}/night)`, "success");
      await this.sleep(300);
      
      // Simulate weather agent stage
      this.log("🌤️ Weather Information Agent", "🕵️ Itinerary Planner", `Checking regional forecast for ${plan.destination.name}...`, "info");
      await this.sleep(300);
      this.log("🌤️ Weather Information Agent", "🕵️ Itinerary Planner", `Climate: ${plan.weather.temp} (${plan.weather.condition})`, "success");
      await this.sleep(300);
      
      // Simulate compiling stage
      this.log("🕵️ Itinerary Planning Agent", "🐍 Python Backend", `All agent reports compiled. Generating customized day-by-day plan...`, "info");
      await this.sleep(300);
      this.log("🕵️ Itinerary Planning Agent", "🐍 Python Backend", `Itinerary generated!`, "success");
      
      this.log("🕵️ Itinerary Planner", "🐍 Python Backend", `Python MCP plan ready for ${plan.destination.name}.`, "success");
      return plan;
    }
    
    this.log("🕵️ Itinerary Planner", "🐍 Python Backend", "Backend unavailable. Start the Python server to enable MCP planning.", "error");
    return null;
  },

  async HandleChatRequest(chatInput, currentPlan) {
    this.log("💬 Chat Assistant", "🐍 Python Backend", `Submitting chat modification: "${chatInput}"`, "info");
    const result = await this.requestBackend("/chat", { message: chatInput, currentPlan });
    if (result && result.plan) {
      this.log("🕵️ Itinerary Planner", "🐍 Python Backend", "Python MCP updated the trip.", "success");
      return result.plan;
    }
    return null;
  },
};

window.TravelAgents = TravelAgents;

