// Python-only travel agents bridge. All orchestration lives in backend/
const BACKEND_BASE_URL = "http://127.0.0.1:8000";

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

  async ItineraryAgent(destinationQuery, originQuery, budget, style, durationDays = 5) {
    this.log("🕵️ Itinerary Planner", "🐍 Python Backend", "Requesting a Python-generated itinerary...", "status");
    const plan = await this.requestBackend("/plan", { destinationQuery, originQuery, budget, style, durationDays });
    if (plan) {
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

