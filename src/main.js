// Application controller for WayfindrAI Multi-Agent Travel Planner
document.addEventListener("DOMContentLoaded", () => {
  // App state
  let currentPlan = null;
  let activeTab = "plan";
  let logsList = [];
  let selectedDayIndex = 0;

  // DOM Elements
  const plannerForm = document.getElementById("planner-form");
  const agentLogContainer = document.getElementById("agent-log-container");
  const agentLogDrawer = document.getElementById("agent-log-drawer");
  const platformControlContainer = document.getElementById("platform-control-container");
  
  const tabButtons = document.querySelectorAll(".nav-btn");
  const tabPanes = document.querySelectorAll(".tab-content");
  
  // Tab panels DOM targets
  const itineraryPane = document.getElementById("itinerary-pane");
  const expensesPane = document.getElementById("expenses-pane");
  const chatMessages = document.getElementById("chat-messages");
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");
  const destinationQueryInput = document.getElementById("destination-query");
  const originQueryInput = document.getElementById("origin-query");

  // API Key Settings DOM targets
  const geminiKeyInput = document.getElementById("gemini-key-input");
  const saveKeyBtn = document.getElementById("save-key-btn");
  const keyStatusLabel = document.getElementById("key-status-label");

  // Load persisted API key or use the default one in TravelAgents
  const storedKey = localStorage.getItem("gemini_api_key");
  if (storedKey !== null) {
    window.TravelAgents.apiKey = storedKey;
  } else {
    localStorage.setItem("gemini_api_key", window.TravelAgents.apiKey);
  }
  
  if (geminiKeyInput) {
    geminiKeyInput.value = window.TravelAgents.apiKey || "";
  }
  updateKeyStatus();

  // Initialize departure date input to tomorrow's date
  const departureDateInput = document.getElementById("departure-date");
  if (departureDateInput) {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    departureDateInput.value = tomorrow.toISOString().split("T")[0];
  }

  // Settings Save Handler
  if (saveKeyBtn) {
    saveKeyBtn.addEventListener("click", () => {
      const keyVal = geminiKeyInput.value.trim();
      window.TravelAgents.apiKey = keyVal;
      localStorage.setItem("gemini_api_key", keyVal);
      updateKeyStatus();
      window.TravelAgents.log("👤 User Settings", "⚙️ System", "Travel settings updated.", "info");
      alert("Settings saved successfully!");
    });
  }

  function updateKeyStatus() {
    if (!keyStatusLabel) return;
    keyStatusLabel.textContent = "Live travel backend active";
    keyStatusLabel.className = "text-[10px] text-tertiary font-bold";
  }

  // Register Agent Log Callback
  window.TravelAgents.setLogger((log) => {
    logsList.push(log);
    
    // Format and append to log console
    if (agentLogContainer) {
      const logItem = document.createElement("div");
      logItem.innerHTML = window.TravelComponents.renderLogMessage(log);
      agentLogContainer.appendChild(logItem.firstElementChild);
      agentLogContainer.scrollTop = agentLogContainer.scrollHeight;
    }

    // Parse log output to drive the Pipeline visual indicators
    const from = log.from.toLowerCase();
    const msg = log.message.toLowerCase();

    // Pulse dot status text
    const pulseText = document.getElementById("agent-pulse-text");
    if (pulseText) {
      if (log.type === "status") {
        pulseText.textContent = log.message.toUpperCase();
      } else if (log.type === "success") {
        pulseText.textContent = "SYSTEM_SYNCED";
      }
    }

    if (from.includes("flight")) {
      if (msg.includes("received flight search") || msg.includes("querying")) {
        updatePipeline("flight", "SCANNING...", true);
      } else if (msg.includes("returned optimal flight") || msg.includes("completed successfully")) {
        const carrier = log.message.split("flight:")[1]?.split("(")[0]?.trim() || "DONE";
        updatePipeline("flight", carrier.replace(/"/g, ''), false);
      }
    } else if (from.includes("hotel")) {
      if (msg.includes("received hotel") || msg.includes("analyzing")) {
        updatePipeline("hotel", "CURATING...", true);
      } else if (msg.includes("returned optimal hotel") || msg.includes("matched hotel")) {
        const hotel = log.message.split("hotel:")[1]?.split("(")[0]?.trim() || "DONE";
        updatePipeline("hotel", hotel.replace(/"/g, ''), false);
      }
    } else if (from.includes("weather")) {
      if (msg.includes("checking regional") || msg.includes("querying")) {
        updatePipeline("weather", "FORECASTING...", true);
      } else if (msg.includes("climate") || msg.includes("returned:")) {
        const temp = log.message.split(":")[1]?.trim() || "DONE";
        updatePipeline("weather", temp, false);
      }
    } else if (from.includes("itinerary")) {
      if (msg.includes("all agent reports compiled") || msg.includes("generating customized")) {
        updatePipeline("itinerary", "COMPILING...", true);
      } else if (msg.includes("itinerary generated!")) {
        updatePipeline("itinerary", "COMPLETED", false);
      }
    }
  });

  // Pipeline Status Controller
  function updatePipeline(stage, status, active) {
    const card = document.getElementById(`pipe-${stage}`);
    const statusEl = document.getElementById(`pipe-${stage}-status`);
    const progress = document.getElementById(`pipe-${stage}-progress`);

    if (!card || !statusEl || !progress) return;

    if (active) {
      card.classList.remove("opacity-60");
      card.classList.add("border-primary/50", "coral-glow");
      card.classList.remove("border-outline-variant/20");
      progress.classList.remove("hidden");
      statusEl.textContent = status;
    } else if (status !== "STANDBY") {
      card.classList.remove("opacity-60");
      card.classList.remove("border-primary/50", "coral-glow");
      card.classList.add("border-outline-variant/20");
      progress.classList.add("hidden");
      statusEl.textContent = status;
    } else {
      card.classList.add("opacity-60");
      card.classList.remove("border-primary/50", "coral-glow");
      card.classList.add("border-outline-variant/20");
      progress.classList.add("hidden");
      statusEl.textContent = "STANDBY";
    }
  }

  // Reset all Pipeline Cards
  function resetPipeline() {
    const stages = ["flight", "hotel", "weather", "itinerary"];
    stages.forEach(stage => updatePipeline(stage, "STANDBY", false));
  }

  // Switch tab router
  function switchTab(tabId) {
    activeTab = tabId;
    
    // Update Sidebar Navigation state
    tabButtons.forEach(btn => {
      if (btn.dataset.tab === tabId) {
        btn.classList.add("active", "text-primary", "font-bold", "border-l-2", "border-primary", "bg-primary/10");
        btn.classList.remove("text-on-surface-variant", "font-medium");
        btn.classList.add("shadow-[0_0_24px_rgba(255,107,107,0.12)]");
      } else {
        btn.classList.remove("active", "text-primary", "font-bold", "border-l-2", "border-primary", "bg-primary/10", "shadow-[0_0_24px_rgba(255,107,107,0.12)]");
        btn.classList.add("text-on-surface-variant", "font-medium");
      }
    });

    // Update main visibility
    tabPanes.forEach(pane => {
      if (pane.id === `${tabId}-tab`) {
        pane.classList.remove("hidden");
        pane.classList.add("block");
      } else {
        pane.classList.remove("block");
        pane.classList.add("hidden");
      }
    });

    if (tabId === "chat" && chatMessages) {
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }
  }

  // Expose to window context for inline onclick tab routing
  window.switchTab = switchTab;

  // Bind side navigation click listeners
  tabButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      switchTab(btn.dataset.tab);
    });
  });

  // Render Plan Data
  function renderPlan(plan) {
    if (!plan) return;
    currentPlan = plan;

    // Hide placeholders and show actual content containers
    const itineraryPlaceholder = document.getElementById("itinerary-placeholder");
    const itineraryContent = document.getElementById("itinerary-content");
    const expensesPlaceholder = document.getElementById("expenses-placeholder");
    const expensesContent = document.getElementById("expenses-content");

    if (itineraryPlaceholder) itineraryPlaceholder.classList.add("hidden");
    if (itineraryContent) itineraryContent.classList.remove("hidden");
    if (expensesPlaceholder) expensesPlaceholder.classList.add("hidden");
    if (expensesContent) expensesContent.classList.remove("hidden");

    // 1. Update Global Header & Summary Strips
    updateSummaryStrips(plan);

    // 1b. Refresh platform readiness snapshot
    renderPlatformControl();

    // 2. Render Timeline (Default: Day 1 index 0)
    selectedDayIndex = 0;
    renderItineraryDayContent(plan);

    // 3. Render Flights Options (in itinerary sidebar)
    renderFlightsView(plan);

    // 4. Render Hotels Options (in itinerary sidebar)
    renderHotelsView(plan);

    // 5. Render Weather Forecast
    renderWeatherView(plan);

    // 6. Render Expense Charts Dashboard
    renderExpensesView(plan);
  }

  // Update Summary Strips & Titles
  function updateSummaryStrips(plan) {
    document.getElementById("itinerary-dest-title").textContent = `${plan.destination.name}, ${plan.destination.country}`;
    
    // Format dates range if available
    const itinerary = plan.itinerary || [];
    if (itinerary.length > 0 && itinerary[0].dateFull) {
      const startD = itinerary[0].dateFull;
      const endD = itinerary[itinerary.length - 1].dateFull;
      document.getElementById("itinerary-dates").textContent = `${startD} – ${endD} (${plan.searchConfig.durationDays} Days, ${plan.searchConfig.style})`;
    } else {
      document.getElementById("itinerary-dates").textContent = `Estimated Duration: ${plan.searchConfig.durationDays} Days (${plan.searchConfig.style})`;
    }
    
    document.getElementById("itinerary-weather-tag").textContent = `${plan.weather.icon} ${plan.weather.temp}`;

    document.getElementById("strip-flight").innerHTML = `FLIGHT: ${(plan.selectedFlight.carrier || 'Estimate').toUpperCase()} / ${(plan.selectedFlight.type || 'Economy').toUpperCase()}`;
    document.getElementById("strip-hotel").innerHTML = `HOTEL: ${(plan.selectedHotel.name || 'Hotel').toUpperCase()} / ${(plan.selectedHotel.type || 'Standard').toUpperCase()}`;
    document.getElementById("strip-weather").innerHTML = `WEATHER: ${(plan.weather.condition || plan.weather.icon || 'Clear').toUpperCase()} / ${plan.weather.temp}`;
    document.getElementById("strip-cost").innerHTML = `TOTAL EST: ₹${plan.expenses.total.toLocaleString()}`;

    // Expense Tab Title
    document.getElementById("expense-dest-title").textContent = `${plan.destination.name} Trip Expenses`;
    
    // Chat sidebar destination title
    const chatActiveTitle = document.getElementById("chat-active-dest");
    if (chatActiveTitle) {
      chatActiveTitle.textContent = `${plan.destination.name}, ${plan.destination.country}`;
    }
    const chatActiveDates = document.getElementById("chat-active-dates");
    if (chatActiveDates) {
      if (itinerary.length > 0 && itinerary[0].dateLabel) {
        const startL = itinerary[0].dateLabel;
        const endL = itinerary[itinerary.length - 1].dateLabel;
        chatActiveDates.textContent = `${startL} – ${endL} (${plan.searchConfig.durationDays} Days)`;
      } else {
        chatActiveDates.textContent = `${plan.searchConfig.durationDays} Days (${plan.searchConfig.style})`;
      }
    }
  }

  function renderPlatformControl() {
    if (!platformControlContainer || !window.TravelAgents?.getPlatformCapabilities) return;

    const platform = window.TravelAgents.getPlatformCapabilities();
    const agentCards = platform.agents.map(agent => `
      <div class="glass-panel p-4 rounded-xl border border-outline-variant/20">
        <div class="flex items-start justify-between gap-3 mb-3">
          <div>
            <p class="font-label-caps text-[10px] text-on-surface-variant tracking-wider">AGENT</p>
            <h4 class="font-bold text-sm text-on-surface">${agent.name}</h4>
          </div>
          <span class="px-2 py-1 rounded-full text-[10px] font-bold bg-tertiary/10 text-tertiary">${agent.status}</span>
        </div>
        <p class="text-xs text-on-surface-variant leading-relaxed">${agent.source}</p>
      </div>
    `).join("");

    const mcpCards = platform.mcpServers.map(server => `
      <div class="glass-panel p-4 rounded-xl border border-outline-variant/20">
        <div class="flex items-start justify-between gap-3 mb-3">
          <div>
            <p class="font-label-caps text-[10px] text-on-surface-variant tracking-wider">MCP SERVER</p>
            <h4 class="font-bold text-sm text-on-surface">${server.name}</h4>
          </div>
          <span class="px-2 py-1 rounded-full text-[10px] font-bold bg-primary/10 text-primary">${server.status}</span>
        </div>
        <p class="text-xs text-on-surface-variant leading-relaxed">${server.source}</p>
      </div>
    `).join("");

    platformControlContainer.innerHTML = `
      <div class="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div class="glass-panel p-5 rounded-xl border border-primary/20 bg-primary/5 xl:col-span-1">
          <p class="font-label-caps text-[10px] text-primary tracking-widest mb-2">PLATFORM MODE</p>
          <h3 class="text-lg font-bold text-on-surface mb-2">${platform.mode}</h3>
          <p class="text-xs text-on-surface-variant leading-relaxed">${platform.a2a.source}</p>
          <div class="mt-4 grid grid-cols-2 gap-3">
            <div class="bg-surface-container-high rounded-lg p-3 border border-outline-variant/10">
              <p class="text-[10px] font-label-caps text-on-surface-variant mb-1">DESTINATIONS</p>
                <p class="font-data-mono text-xl font-bold text-on-surface">${platform.providers ? Object.keys(platform.providers).length : platform.agents.length}</p>
            </div>
            <div class="bg-surface-container-high rounded-lg p-3 border border-outline-variant/10">
              <p class="text-[10px] font-label-caps text-on-surface-variant mb-1">A2A</p>
              <p class="font-data-mono text-xl font-bold text-tertiary">${platform.a2a.status}</p>
            </div>
          </div>
        </div>
        <div class="xl:col-span-1 space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="font-label-caps text-[10px] text-on-surface-variant tracking-widest font-bold">AGENT NETWORK</h3>
          </div>
          <div class="grid gap-3">
            ${agentCards}
          </div>
        </div>
        <div class="xl:col-span-1 space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="font-label-caps text-[10px] text-on-surface-variant tracking-widest font-bold">MCP BACKBONE</h3>
          </div>
          <div class="grid gap-3">
            ${mcpCards}
          </div>
        </div>
      </div>
    `;
  }

  // Timeline render day content
  function renderItineraryDayContent(plan) {
    const dayTabsBar = document.getElementById("day-tabs-bar");
    if (dayTabsBar) {
      dayTabsBar.innerHTML = plan.itinerary.map((day, idx) => {
        const isActive = idx === selectedDayIndex;
        const activeClass = isActive 
          ? "bg-primary/10 border-b-2 border-primary text-primary font-bold" 
          : "text-on-surface-variant hover:text-on-surface transition-colors";
        return `
          <button class="day-tab-btn px-6 py-2.5 text-xs font-bold tracking-wider font-label-caps uppercase text-center leading-tight ${activeClass}" data-index="${idx}">
            Day ${day.day}
            ${day.dateLabel ? `<br><span class="text-[9px] font-normal opacity-70 tracking-normal normal-case">${day.dateLabel}</span>` : ''}
          </button>
        `;
      }).join("");

      // Bind click on Day buttons
      dayTabsBar.querySelectorAll(".day-tab-btn").forEach(btn => {
        btn.addEventListener("click", () => {
          selectedDayIndex = parseInt(btn.dataset.index, 10);
          renderItineraryDayContent(plan);
        });
      });
    }

    if (itineraryPane) {
      const dayData = plan.itinerary[selectedDayIndex];
      if (dayData) {
        itineraryPane.innerHTML = window.TravelComponents.renderItineraryDay(dayData);
      }
    }
  }

  // Flights render options
  function renderFlightsView(plan) {
    const flightsCard = document.getElementById("itinerary-flight-card");
    if (!flightsCard) return;

    const flightsHtml = plan.flights.map((flight, idx) => 
      window.TravelComponents.renderFlightCard(flight, flight.id === plan.selectedFlight.id, idx)
    ).join("");

    flightsCard.innerHTML = `
      <div class="mb-4 flex items-center justify-between">
        <h3 class="font-label-caps text-xs text-on-surface-variant font-bold tracking-wider">FLIGHT OPTIONS</h3>
        <span class="material-symbols-outlined text-primary text-sm">flight_takeoff</span>
      </div>
      <div class="space-y-4">
        ${flightsHtml}
      </div>
    `;

    // Bind selection
    flightsCard.querySelectorAll(".glass-panel").forEach(card => {
      card.addEventListener("click", () => {
        const idx = parseInt(card.dataset.index, 10);
        plan.selectedFlight = plan.flights[idx];
        plan.expenses.flight = plan.selectedFlight.price;
        plan.expenses.total = plan.expenses.flight + plan.expenses.hotel + plan.expenses.activities + plan.expenses.food;

        // Re-render views
        renderFlightsView(plan);
        updateSummaryStrips(plan);
        renderExpensesView(plan);
        window.TravelAgents.log("✈️ Flight Agent", "🕵️ Itinerary Planner", `Flight selection updated to ${plan.selectedFlight.carrier} (₹${plan.selectedFlight.price.toLocaleString()})`, "info");
      });
    });
  }

  // Hotels render options
  function renderHotelsView(plan) {
    const hotelsCard = document.getElementById("itinerary-hotel-card");
    if (!hotelsCard) return;

    const hotelsHtml = plan.hotels.map((hotel, idx) => 
      window.TravelComponents.renderHotelCard(hotel, hotel.id === plan.selectedHotel.id, idx)
    ).join("");

    hotelsCard.innerHTML = `
      <div class="mb-4 flex items-center justify-between">
        <h3 class="font-label-caps text-xs text-on-surface-variant font-bold tracking-wider">HOTEL OPTIONS</h3>
        <span class="material-symbols-outlined text-secondary text-sm">hotel</span>
      </div>
      <div class="space-y-4">
        ${hotelsHtml}
      </div>
    `;

    // Bind selection
    hotelsCard.querySelectorAll(".glass-panel").forEach(card => {
      card.addEventListener("click", () => {
        const idx = parseInt(card.dataset.index, 10);
        plan.selectedHotel = plan.hotels[idx];
        plan.expenses.hotel = plan.selectedHotel.price * plan.searchConfig.durationDays;
        plan.expenses.total = plan.expenses.flight + plan.expenses.hotel + plan.expenses.activities + plan.expenses.food;

        // Re-render views
        renderHotelsView(plan);
        updateSummaryStrips(plan);
        renderExpensesView(plan);
        window.TravelAgents.log("🏨 Hotel Agent", "🕵️ Itinerary Planner", `Hotel selection updated to ${plan.selectedHotel.name} (₹${plan.selectedHotel.price.toLocaleString()}/night)`, "info");
      });
    });
  }

  // Weather widget render
  function renderWeatherView(plan) {
    const weatherPane = document.getElementById("itinerary-weather-pane");
    if (weatherPane) {
      weatherPane.innerHTML = window.TravelComponents.renderWeatherWidget(plan.weather);
    }
  }

  // Expenses Dashboard view render
  function renderExpensesView(plan) {
    if (expensesPane) {
      expensesPane.innerHTML = window.TravelComponents.renderExpenseChart(plan.expenses);
    }
  }

  // Orchestrate agent planning process
  async function generateTravelPlan(destQuery, originQuery, budget, style, duration, departureDate = null) {
    // Open A2A logs panel
    if (agentLogDrawer) {
      agentLogDrawer.open = true;
    }
    
    // Clear logs
    if (agentLogContainer) {
      agentLogContainer.innerHTML = "";
    }
    logsList = [];
    resetPipeline();

    // Trigger planner agent workflow
    try {
      const plan = await window.TravelAgents.ItineraryAgent(destQuery, originQuery, budget, style, duration, departureDate);
      if (plan) {
        renderPlan(plan);
        // Switch view tab
        switchTab("itinerary");
      }
    } catch(err) {
      console.error(err);
      alert(`Agent planning failed: ${err.message}`);
    }
  }

  // Bind Form Submit
  if (plannerForm) {
    plannerForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const destination = destinationQueryInput?.value.trim();
      const origin = originQueryInput?.value.trim();
      
      if (!destination || !origin) {
        alert("Please enter both origin and destination cities.");
        return;
      }
      
      const budget = document.getElementById("budget").value;
      const style = document.getElementById("style").value;
      const duration = parseInt(document.getElementById("duration").value, 10);
      const departureDate = document.getElementById("departure-date")?.value || null;
      
      generateTravelPlan(destination, origin, budget, style, duration, departureDate);
    });
  }

  // Chat message rendering helper
  function appendChatMessage(sender, text) {
    if (!chatMessages) return;
    const msgBlock = document.createElement("div");
    msgBlock.className = sender === "user" ? "flex justify-end" : "flex gap-4";
    
    let formatted = text
      .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*(.*?)\*/g, "<em>$1</em>")
      .replace(/\n/g, "<br>");

    if (sender === "user") {
      msgBlock.innerHTML = `
        <div class="max-w-md bg-surface-container-high p-4 rounded-2xl rounded-tr-none text-sm text-on-surface border border-outline-variant/30 font-body-sm select-text">
          ${formatted}
        </div>
      `;
    } else {
      msgBlock.innerHTML = `
        <div class="w-8 h-8 rounded-full bg-primary flex-shrink-0 flex items-center justify-center border border-outline-variant/30">
          <span class="material-symbols-outlined text-[18px] text-on-primary">smart_toy</span>
        </div>
        <div class="flex flex-col gap-3 max-w-lg select-text">
          <div class="text-sm text-on-surface bg-surface-container p-4 rounded-xl border border-outline-variant/20 font-body-sm leading-relaxed">
            ${formatted}
          </div>
        </div>
      `;
    }

    // Insert before typing indicator
    const typing = document.getElementById("typing-indicator");
    chatMessages.insertBefore(msgBlock, typing);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  // Quick message chips helper
  window.sendQuickMessage = function(text) {
    if (chatInput) {
      chatInput.value = text;
      if (chatForm) {
        chatForm.dispatchEvent(new Event("submit"));
      }
    }
  };

  // Handle Chat submissions
  if (chatForm) {
    chatForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const message = chatInput.value.trim();
      if (!message) return;

      chatInput.value = "";
      appendChatMessage("user", message);

      if (!currentPlan) {
        appendChatMessage("agent", "I'd love to help! Please fill in the travel criteria on the **Plan Trip** tab first so we have a base plan to modify.");
        return;
      }

      // Show typing indicator
      const typing = document.getElementById("typing-indicator");
      if (typing) {
        typing.classList.remove("hidden");
        chatMessages.scrollTop = chatMessages.scrollHeight;
      }

      try {
        const updatedPlan = await window.TravelAgents.HandleChatRequest(message, currentPlan);
        
        // Hide typing indicator
        if (typing) {
          typing.classList.add("hidden");
        }

        if (updatedPlan) {
          renderPlan(updatedPlan);
          appendChatMessage("agent", `Trip adjustments applied successfully! I negotiated the flight paths and resort stays for **${updatedPlan.destination.name}**. Total budget is now adjusted to **₹${updatedPlan.expenses.total.toLocaleString()}**.`);
          triggerConfetti();
        } else {
          appendChatMessage("agent", "I received your request, but wasn't able to match it to an agent action. You can ask me to change the destination (e.g. 'go to Rome' or 'change destination to Tokyo'), change the budget ('make it cheaper' or 'upgrade to luxury'), or change the theme style ('adventure style', 'cultural style', etc.)!");
        }
      } catch(err) {
        if (typing) {
          typing.classList.add("hidden");
        }
        appendChatMessage("agent", `Sorry, I ran into an error during agent negotiations: ${err.message}`);
      }
    });
  }

  // Interactive Mock Cooking Class Card Click Handler
  const addToItineraryBtn = document.getElementById("add-to-itinerary-btn");
  if (addToItineraryBtn) {
    addToItineraryBtn.addEventListener("click", () => {
      if (!currentPlan) {
        alert("Please generate a travel plan on the 'Plan Trip' tab first.");
        return;
      }

      // 1. Add Paon Bali Cooking Class to Day 4 (or Day 1 if shorter)
      const dayTargetIdx = currentPlan.itinerary.length >= 4 ? 3 : 0;
      const dayData = currentPlan.itinerary[dayTargetIdx];

      // Check if already added to prevent duplicate additions
      const alreadyAdded = dayData.events.some(ev => ev.title.includes("Cooking Class"));
      if (!alreadyAdded) {
        dayData.events.push({
          time: "09:00 AM",
          title: "Paon Bali Cooking Class",
          desc: "Learn to slice Balinese spices and prepare authentic recipes with a local family.",
          cost: 3700,
          duration: "4 hours",
          category: "Dining",
          primary: true
        });

        // Update total expense
        currentPlan.expenses.activities += 3700;
        currentPlan.expenses.total += 3700;

        // Re-render active views
        renderPlan(currentPlan);
      }

      // 2. Trigger Confetti
      triggerConfetti();

      // 3. Show Confirmation msg
      const confirmMsg = document.getElementById("confirmation-msg");
      if (confirmMsg) {
        // Update new total price inside chat confirmation bubble
        const newTotalLabel = document.getElementById("new-total-label");
        if (newTotalLabel) {
          newTotalLabel.textContent = `₹${currentPlan.expenses.total.toLocaleString()}`;
        }
        
        confirmMsg.classList.remove("hidden");
        setTimeout(() => {
          confirmMsg.classList.remove("opacity-0");
          if (chatMessages) {
            chatMessages.scrollTop = chatMessages.scrollHeight;
          }
        }, 100);
      }
    });
  }

  // Canvas Confetti Generator
  function triggerConfetti() {
    const canvas = document.getElementById("confetti");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    
    canvas.width = canvas.parentElement.offsetWidth;
    canvas.height = canvas.parentElement.offsetHeight;

    let particles = [];
    const colors = ["#ff6b6b", "#5dd9d0", "#ffb95a", "#e6e2dd"];

    for (let i = 0; i < 50; i++) {
      particles.push({
        x: canvas.width / 2,
        y: canvas.height / 3,
        dirX: (Math.random() - 0.5) * 10,
        dirY: (Math.random() - 0.6) * 12,
        color: colors[Math.floor(Math.random() * colors.length)],
        size: Math.random() * 4 + 3,
        alpha: 1
      });
    }

    function animate() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      particles.forEach((p, i) => {
        p.x += p.dirX;
        p.y += p.dirY;
        p.dirY += 0.15; // gravity
        p.alpha -= 0.012;
        ctx.globalAlpha = p.alpha;
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fill();
        if (p.alpha <= 0) particles.splice(i, 1);
      });
      if (particles.length > 0) requestAnimationFrame(animate);
    }
    animate();
  }

  // Initialize platform control plane
  renderPlatformControl();
  
  if (originQueryInput) {
    originQueryInput.placeholder = "e.g. Delhi, India";
    originQueryInput.value = "";
  }
});
