// UI Component Builders for WayfindrAI (Tailwind CSS based)
const TravelComponents = {
  // 1. Render Agent Log Message
  renderLogMessage(log) {
    let colorClass = "text-on-surface-variant";
    if (log.from.includes("Flight")) colorClass = "text-primary";
    else if (log.from.includes("Hotel")) colorClass = "text-secondary";
    else if (log.from.includes("Weather") || log.from.includes("Itinerary")) colorClass = "text-tertiary";
    else if (log.from.includes("SYSTEM")) colorClass = "text-primary-container font-bold";

    return `
      <div class="py-1 select-text">
        <span class="text-on-surface-variant/40">[${log.timestamp}]</span> 
        <span class="${colorClass}">${log.from}</span>: 
        <span class="text-on-surface">${log.message}</span>
      </div>
    `;
  },

  // 2. Render Flight Card
  renderFlightCard(flight, isSelected, index) {
    const activeClass = isSelected ? "border-primary bg-primary/5 shadow-[0_0_24px_rgba(255,107,107,0.12)]" : "border-outline-variant/10 hover:border-primary/40";
    const activeBtnText = isSelected ? "Selected flight" : "Select flight";
    const activeBtnClass = isSelected ? "bg-primary text-on-primary" : "border border-outline-variant/30 text-on-surface hover:bg-surface-container-high";

    const carrier = flight.carrier || "ESTIMATE";
    const price = flight.price || 0;
    const timeStr = (flight.time && flight.time.includes(" - ")) ? flight.time : (flight.legs && flight.legs.length ? `${flight.legs[0].from || ''} - ${flight.legs[flight.legs.length - 1]?.to || ''}` : "-- - --");
    const duration = flight.duration || `${flight.legs && flight.legs.length ? 'N/A' : 'N/A'}`;

    return `
      <div class="glass-panel p-6 rounded-xl flex flex-col gap-4 transition-all duration-300 ${activeClass}" data-id="${flight.id}" data-index="${index}">
        <div class="flex justify-between items-center">
          <div class="flex items-center gap-3">
            <div class="text-2xl bg-surface-container-high w-10 h-10 rounded-full flex items-center justify-center border border-outline-variant/20">${carrier.charAt(0)}</div>
            <div>
              <h4 class="font-bold text-on-surface text-base">${carrier}</h4>
              <p class="text-xs text-on-surface-variant">${flight.type || 'Economy'} • ⭐ ${flight.rating || 4.2}</p>
            </div>
          </div>
          <div class="text-right">
            <span class="font-data-mono text-xl font-bold text-primary">₹${(price || 0).toLocaleString()}</span>
            <p class="text-[10px] font-label-caps text-on-surface-variant tracking-wider">ROUND TRIP</p>
          </div>
        </div>

        <div class="flex items-center justify-between py-3 border-t border-b border-outline-variant/10 font-data-mono text-xs">
          <div>
            <p class="text-[10px] font-label-caps text-on-surface-variant">DEP</p>
            <p class="font-bold">${(timeStr && timeStr.split ? timeStr.split(' - ')[0] : '--')}</p>
          </div>
          <div class="flex-grow px-4 flex flex-col items-center">
            <span class="text-[10px] text-secondary font-bold">${duration}</span>
            <div class="w-full h-[1px] bg-outline-variant/40 relative my-1">
              <div class="absolute -top-1 right-0 w-2 h-2 rounded-full bg-primary"></div>
              <div class="absolute -top-1 left-0 w-2 h-2 rounded-full bg-tertiary"></div>
            </div>
            <span class="text-[10px] text-on-surface-variant">${flight.type || 'Economy'}</span>
          </div>
          <div class="text-right">
            <p class="text-[10px] font-label-caps text-on-surface-variant">ARR</p>
            <p class="font-bold">${(timeStr && timeStr.split ? timeStr.split(' - ')[1] : '--')}</p>
          </div>
        </div>

        <button class="flight-select-btn w-full py-3 rounded-lg font-label-caps text-xs font-bold transition-all ${activeBtnClass}" data-id="${flight.id}">
          ${activeBtnText.toUpperCase()}
        </button>
      </div>
    `;
  },

  // 3. Render Hotel Card
  renderHotelCard(hotel, isSelected, index) {
    const activeClass = isSelected ? "border-secondary bg-secondary/5 shadow-[0_0_24px_rgba(255,185,90,0.1)]" : "border-outline-variant/10 hover:border-secondary/40";
    const activeBtnText = isSelected ? "Selected hotel" : "Select hotel";
    const activeBtnClass = isSelected ? "bg-secondary text-on-secondary" : "border border-outline-variant/30 text-on-surface hover:bg-surface-container-high";
    const stars = hotel.stars || 3;
    const starIcons = "★".repeat(stars) + "☆".repeat(Math.max(0, 5 - stars));
    const hotelImage = hotel.image || "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=600&q=80";
    const price = hotel.price || 120;
    const tagline = hotel.tagline || "Comfortable stay near major attractions.";
    const amenities = hotel.amenities || [];

    return `
      <div class="glass-panel rounded-xl overflow-hidden flex flex-col transition-all duration-300 ${activeClass}" data-id="${hotel.id}" data-index="${index}">
        <div class="h-44 w-full relative overflow-hidden">
          <img src="${hotelImage}" alt="${hotel.name}" class="w-full h-full object-cover transition-transform duration-500 hover:scale-105" />
          <div class="absolute top-4 left-4 bg-background/85 backdrop-blur-md px-3 py-1 rounded-full text-xs font-bold text-tertiary border border-tertiary/20 font-label-caps">
            ${(hotel.type || 'Hotel').toUpperCase()}
          </div>
          <div class="absolute bottom-4 right-4 bg-background/90 backdrop-blur-md px-3 py-1 rounded-lg text-right border border-outline-variant/20">
            <span class="font-data-mono text-base font-bold text-secondary">₹${hotel.price.toLocaleString()}</span>
            <span class="text-[10px] text-on-surface-variant">/ night</span>
          </div>
        </div>

        <div class="p-5 flex flex-col flex-grow gap-4">
          <div>
            <div class="flex justify-between items-start">
              <h4 class="font-bold text-on-surface text-base max-w-[70%]">${hotel.name || 'Hotel'}</h4>
                <div class="text-secondary text-xs tracking-wider">${starIcons}</div>
            </div>
            <p class="text-xs text-on-surface-variant mt-1.5 leading-relaxed min-h-[36px]">${tagline}</p>
          </div>

          <div class="border-t border-outline-variant/10 pt-3 flex flex-wrap gap-1.5">
            ${amenities.map(a => `<span class="text-[10px] bg-surface-container-high px-2 py-0.5 rounded text-on-surface-variant border border-outline-variant/10">${a}</span>`).join("")}
          </div>

            <button class="hotel-select-btn w-full py-3 rounded-lg font-label-caps text-xs font-bold transition-all mt-auto ${activeBtnClass}" data-id="${hotel.id}">
            ${activeBtnText.toUpperCase()}
          </button>
        </div>
      </div>
    `;
  },

  // 4. Render Itinerary Day Timeline Events
  renderItineraryDay(dayData) {
    // Support either dayData.events (legacy) or dayData.activities (new)
    const eventsSource = Array.isArray(dayData.events) ? dayData.events : (Array.isArray(dayData.activities) ? dayData.activities : []);
    let dayEvents = eventsSource.map((ev, idx) => {
      // Normalize activity -> event fields
      const normalized = ev.title ? { title: ev.title, desc: ev.description || ev.desc || '', time: ev.time || '09:00', category: ev.category || 'Leisure', duration: ev.duration || '2h', cost: ev.cost || 0 } : ev;
      ev = normalized;
      let catColor = "primary";
      let icon = "explore";
      
      if (ev.category === "Dining") {
        catColor = "secondary";
        icon = "restaurant";
      } else if (ev.category === "Leisure") {
        catColor = "tertiary";
        icon = "spa";
      } else if (ev.category === "Transfer" || ev.category === "Flight") {
        catColor = "primary";
        icon = "flight_takeoff";
      }

      // Add a nice photo placeholder for checkout/hotel check-in if relevant
      let visualHtml = "";
      if (ev.title && (ev.title.includes("Check-in") || ev.title.includes("Alaya") || ev.title.includes("Resort"))) {
        visualHtml = `
          <div class="grid grid-cols-2 gap-2 mt-4">
            <div class="h-32 rounded-lg bg-cover bg-center" style="background-image: url('https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=400&q=80')"></div>
            <div class="h-32 rounded-lg bg-cover bg-center" style="background-image: url('https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=400&q=80')"></div>
          </div>
        `;
      } else if (ev.title && (ev.title.includes("Locavore") || ev.title.includes("Tasting") || ev.title.includes("Sushi"))) {
        visualHtml = `
          <div class="grid grid-cols-2 gap-2 mt-4">
            <div class="h-32 rounded-lg bg-cover bg-center" style="background-image: url('https://images.unsplash.com/photo-1611143669185-af224c5e3252?auto=format&fit=crop&w=400&q=80')"></div>
            <div class="h-32 rounded-lg bg-cover bg-center" style="background-image: url('https://images.unsplash.com/photo-1579871494447-9811cf80d66c?auto=format&fit=crop&w=400&q=80')"></div>
          </div>
        `;
      }

      return `
        <div class="relative mb-12 group select-text">
          <div class="absolute -left-8 top-1.5 w-4 h-4 bg-primary rounded-full shadow-[0_0_12px_rgba(255,107,107,0.5)] transition-transform duration-300 group-hover:scale-150"></div>
          <div class="bg-surface-container p-6 rounded-xl border border-outline-variant/30 coral-glow transition-all duration-300">
            <div class="flex justify-between items-start mb-4">
              <span class="font-label-caps text-label-caps text-primary">${ev.time}</span>
              <span class="bg-${catColor}/10 text-${catColor} px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-1 uppercase tracking-wider">
                <span class="material-symbols-outlined text-[10px]">${icon}</span> ${ev.category}
              </span>
            </div>
            <h3 class="font-headline-sm text-headline-sm mb-2 text-on-surface">${ev.title || 'Activity'}</h3>
            <p class="text-on-surface-variant text-body-md leading-relaxed">${ev.desc || ev.description || ''}</p>
            <div class="flex justify-between items-center mt-4 pt-3 border-t border-outline-variant/10 text-xs font-data-mono text-on-surface-variant">
              <span>🕒 Duration: ${ev.duration}</span>
              <span class="text-primary font-bold">${ev.cost === 0 ? "FREE" : "₹" + ev.cost.toLocaleString()}</span>
            </div>
            ${visualHtml}
          </div>
        </div>
      `;
    }).join("");

    return `
      <div class="itinerary-day-wrapper select-none">
        <div class="relative pl-8">
          <!-- Vertical Timeline Line -->
          <div class="absolute left-0 top-0 bottom-0 w-[1px] bg-outline-variant/50 ml-[7px]"></div>
          ${dayEvents}
        </div>
      </div>
    `;
  },

  // 5. Render Weather Widget
  renderWeatherWidget(weather) {
    const forecast = Array.isArray(weather.forecast) ? weather.forecast : [];
    let forecastHtml = forecast.map(f => `
      <div class="flex items-center justify-between p-2 hover:bg-surface-container-high rounded-lg transition-colors">
        <span class="font-label-caps text-label-caps text-on-surface-variant">${f.day.toUpperCase()}</span>
        <div class="flex items-center gap-2">
          <span class="material-symbols-outlined text-on-surface-variant text-lg">${f.cond === "☀️" ? "sunny" : f.cond === "⛅" ? "partly_cloudy_day" : f.cond === "🌧️" ? "rainy" : "cloudy"}</span>
          <span class="font-bold">${f.temp}°C</span>
        </div>
      </div>
    `).join("");

    return `
      <div class="space-y-4 select-text">
        <div class="flex items-center justify-between p-4 bg-primary/10 rounded-lg border border-primary/20">
          <span class="font-label-caps text-label-caps">CURRENT FORECAST</span>
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-secondary">${weather.icon === "☀️" ? "sunny" : weather.icon === "⛅" ? "partly_cloudy_day" : "cloudy"}</span>
            <span class="font-bold text-lg">${weather.temp}</span>
          </div>
        </div>
        <div class="space-y-2">
          ${forecastHtml}
        </div>
        <div class="mt-6 pt-4 border-t border-outline-variant/10">
          <h5 class="font-label-caps text-xs text-secondary mb-2">💼 WEATHER PACKING TIPS</h5>
          <p class="text-xs text-on-surface-variant leading-relaxed">${weather.packAdvice}</p>
        </div>
      </div>
    `;
  },

  // 6. Render Expense Chart Dashboard
  renderExpenseChart(expenses) {
    const total = expenses.total;
    const pFlight = Math.round((expenses.flight / total) * 100);
    const pHotel = Math.round((expenses.hotel / total) * 100);
    const pAct = Math.round((expenses.activities / total) * 100);
    const pFood = Math.round((expenses.food / total) * 100);

    // Circumference = 2 * PI * r = 2 * 3.14159 * 80 = 502
    const flightDashOffset = Math.round(502 - (502 * (pFlight / 100)));
    const hotelDashOffset = Math.round(502 - (502 * (pHotel / 100)));
    const hotelRotation = Math.round((pFlight / 100) * 360);

    return `
      <div class="space-y-8 select-text">
        <!-- Budget Overview Banner -->
        <div class="glass-panel rounded-xl overflow-hidden relative">
          <div class="absolute inset-0 bg-gradient-to-br from-primary/10 via-transparent to-secondary/5 pointer-events-none"></div>
          <div class="p-8 relative z-10 flex flex-col md:flex-row justify-between items-end md:items-center gap-6">
            <div>
              <p class="font-label-caps text-primary text-xs tracking-widest mb-2">TOTAL BUDGET EXPENDITURE</p>
              <h2 class="font-data-mono text-4xl leading-none font-bold tracking-tight">₹${total.toLocaleString()}</h2>
              <div class="flex items-center gap-2 mt-4">
                <span class="material-symbols-outlined text-secondary">trending_up</span>
                <span class="text-on-surface-variant text-sm font-body-sm">Dynamic allocation sync active</span>
              </div>
            </div>
            <div class="w-full md:w-1/3 text-right">
              <p class="font-label-caps text-on-surface-variant text-[10px] mb-1">REMAINING LIQUIDITY</p>
              <p class="font-data-mono text-xl text-secondary">₹${Math.round(total * 0.15).toLocaleString()}</p>
            </div>
          </div>
          <!-- Animated Progress Bar -->
          <div class="h-1.5 w-full bg-surface-container-high relative">
            <div class="absolute top-0 left-0 h-full progress-gradient transition-all duration-1000 ease-out" style="width: 85%"></div>
            <div class="absolute top-0 left-[85%] -translate-x-1/2 -mt-1 w-3 h-3 bg-white rounded-full border-2 border-primary shadow-[0_0_12px_rgba(255,107,107,0.5)]"></div>
          </div>
        </div>

        <!-- Breakdown Bento Grid -->
        <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
          <div class="glass-panel p-4 rounded-xl coral-glow">
            <div class="flex justify-between items-start mb-3">
              <span class="material-symbols-outlined text-primary">flight_takeoff</span>
              <span class="bg-primary/10 text-primary text-[10px] font-label-caps px-2 py-0.5 rounded">${pFlight}%</span>
            </div>
            <h3 class="font-bold text-sm mb-0.5">Flights</h3>
            <p class="font-data-mono text-on-surface-variant text-xs">₹${expenses.flight.toLocaleString()}</p>
          </div>
          <div class="glass-panel p-4 rounded-xl coral-glow">
            <div class="flex justify-between items-start mb-3">
              <span class="material-symbols-outlined text-secondary">hotel</span>
              <span class="bg-secondary/10 text-secondary text-[10px] font-label-caps px-2 py-0.5 rounded">${pHotel}%</span>
            </div>
            <h3 class="font-bold text-sm mb-0.5">Hotel</h3>
            <p class="font-data-mono text-on-surface-variant text-xs">₹${expenses.hotel.toLocaleString()}</p>
          </div>
          <div class="glass-panel p-4 rounded-xl coral-glow">
            <div class="flex justify-between items-start mb-3">
              <span class="material-symbols-outlined text-tertiary">restaurant</span>
              <span class="bg-tertiary/10 text-tertiary text-[10px] font-label-caps px-2 py-0.5 rounded">${pFood}%</span>
            </div>
            <h3 class="font-bold text-sm mb-0.5">Food</h3>
            <p class="font-data-mono text-on-surface-variant text-xs">₹${expenses.food.toLocaleString()}</p>
          </div>
          <div class="glass-panel p-4 rounded-xl coral-glow">
            <div class="flex justify-between items-start mb-3">
              <span class="material-symbols-outlined text-on-surface">sailing</span>
              <span class="bg-surface-variant text-on-surface-variant text-[10px] font-label-caps px-2 py-0.5 rounded">${pAct}%</span>
            </div>
            <h3 class="font-bold text-sm mb-0.5">Activities</h3>
            <p class="font-data-mono text-on-surface-variant text-xs">₹${expenses.activities.toLocaleString()}</p>
          </div>
        </div>

        <!-- Spend Visualization & AI tips -->
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div class="lg:col-span-2 glass-panel rounded-xl p-6 space-y-6">
            <h3 class="font-bold text-lg text-on-surface">Spending Analysis</h3>
            
            <div class="flex flex-col md:flex-row items-center justify-between gap-8 h-48">
              <!-- Donut Chart -->
              <div class="relative w-40 h-40 flex items-center justify-center flex-shrink-0">
                <svg class="w-full h-full -rotate-90">
                  <circle cx="80" cy="80" fill="transparent" r="65" stroke="#1D1B19" stroke-width="12"></circle>
                  <circle cx="80" cy="80" fill="transparent" r="65" stroke="#FF6B6B" stroke-dasharray="408" stroke-dashoffset="${408 - (408 * (pFlight/100))}" stroke-width="12"></circle>
                  <circle cx="80" cy="80" fill="transparent" r="65" stroke="#FFB95A" stroke-dasharray="408" stroke-dashoffset="${408 - (408 * (pHotel/100))}" stroke-width="12" style="transform-origin: center; transform: rotate(${(pFlight/100)*360}deg);"></circle>
                </svg>
                <div class="absolute inset-0 flex flex-col items-center justify-center">
                  <span class="font-data-mono text-base font-bold">₹${total.toLocaleString()}</span>
                  <span class="text-[8px] font-label-caps opacity-60">TOTAL BUDGET</span>
                </div>
              </div>
              
              <!-- Percent labels -->
              <div class="grid grid-cols-2 gap-x-6 gap-y-3 flex-grow">
                <div class="flex items-center gap-2 text-xs font-label-caps">
                  <span class="w-2.5 h-2.5 rounded-full bg-primary inline-block"></span> Flights ${pFlight}%
                </div>
                <div class="flex items-center gap-2 text-xs font-label-caps">
                  <span class="w-2.5 h-2.5 rounded-full bg-secondary inline-block"></span> Hotel ${pHotel}%
                </div>
                <div class="flex items-center gap-2 text-xs font-label-caps">
                  <span class="w-2.5 h-2.5 rounded-full bg-tertiary inline-block"></span> Food ${pFood}%
                </div>
                <div class="flex items-center gap-2 text-xs font-label-caps">
                  <span class="w-2.5 h-2.5 rounded-full bg-on-surface inline-block"></span> Other ${pAct}%
                </div>
              </div>
            </div>
          </div>
          
          <!-- AI tips -->
          <div class="space-y-4">
            <div class="glass-panel p-4 rounded-xl border-l-4 border-secondary flex gap-3 items-start bg-secondary/5">
              <span class="material-symbols-outlined text-secondary">lightbulb</span>
              <div class="space-y-1">
                <h4 class="font-label-caps text-[10px] text-secondary font-bold">CURRENCY TIP</h4>
                <p class="text-xs text-on-surface-variant leading-relaxed">Avoid airport ATM fees by withdrawing local currency in primary city banking branches.</p>
              </div>
            </div>
            <div class="glass-panel p-4 rounded-xl border-l-4 border-tertiary flex gap-3 items-start bg-tertiary/5">
              <span class="material-symbols-outlined text-tertiary">auto_awesome</span>
              <div class="space-y-1">
                <h4 class="font-label-caps text-[10px] text-tertiary font-bold">REBOOKING TIP</h4>
                <p class="text-xs text-on-surface-variant leading-relaxed">Price tracking alerts indicate hotel accommodations drop slightly on Tuesday evenings.</p>
              </div>
            </div>
          </div>
        </div>

        <!-- Detailed Transactions List -->
        <div class="glass-panel rounded-xl overflow-hidden mt-6">
          <div class="p-4 border-b border-outline-variant/20">
            <h4 class="font-bold text-sm text-on-surface">Detailed Transaction Logs</h4>
          </div>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs border-collapse">
              <thead>
                <tr class="bg-surface-container-low/50">
                  <th class="px-4 py-3 font-label-caps text-[10px] text-on-surface-variant">CATEGORY</th>
                  <th class="px-4 py-3 font-label-caps text-[10px] text-on-surface-variant">DESCRIPTION</th>
                  <th class="px-4 py-3 font-label-caps text-[10px] text-on-surface-variant">AMOUNT</th>
                  <th class="px-4 py-3 font-label-caps text-[10px] text-on-surface-variant">STATUS</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-variant/10">
                <tr class="hover:bg-surface-variant/20 transition-colors">
                  <td class="px-4 py-3 flex items-center gap-2">
                    <span class="material-symbols-outlined text-primary text-sm">flight</span>
                    <span class="font-semibold">Flight transit</span>
                  </td>
                  <td class="px-4 py-3 text-on-surface-variant">Roundtrip flight to destination</td>
                  <td class="px-4 py-3 font-bold">₹${expenses.flight.toLocaleString()}</td>
                  <td class="px-4 py-3"><span class="px-2 py-0.5 bg-tertiary/10 text-tertiary text-[10px] font-label-caps rounded-full border border-tertiary/20">CONFIRMED</span></td>
                </tr>
                <tr class="hover:bg-surface-variant/20 transition-colors">
                  <td class="px-4 py-3 flex items-center gap-2">
                    <span class="material-symbols-outlined text-secondary text-sm">hotel</span>
                    <span class="font-semibold">Resort Lodging</span>
                  </td>
                  <td class="px-4 py-3 text-on-surface-variant">Booking reservations</td>
                  <td class="px-4 py-3 font-bold">₹${expenses.hotel.toLocaleString()}</td>
                  <td class="px-4 py-3"><span class="px-2 py-0.5 bg-secondary/10 text-secondary text-[10px] font-label-caps rounded-full border border-secondary/20">PLANNED</span></td>
                </tr>
                <tr class="hover:bg-surface-variant/20 transition-colors">
                  <td class="px-4 py-3 flex items-center gap-2">
                    <span class="material-symbols-outlined text-tertiary text-sm">restaurant</span>
                    <span class="font-semibold">Dining estimate</span>
                  </td>
                  <td class="px-4 py-3 text-on-surface-variant">Standard food and beverage allowance</td>
                  <td class="px-4 py-3 font-bold">₹${expenses.food.toLocaleString()}</td>
                  <td class="px-4 py-3"><span class="px-2 py-0.5 bg-secondary/10 text-secondary text-[10px] font-label-caps rounded-full border border-secondary/20">PLANNED</span></td>
                </tr>
                <tr class="hover:bg-surface-variant/20 transition-colors">
                  <td class="px-4 py-3 flex items-center gap-2">
                    <span class="material-symbols-outlined text-on-surface text-sm">explore</span>
                    <span class="font-semibold">Activities allowance</span>
                  </td>
                  <td class="px-4 py-3 text-on-surface-variant">Tours and attraction entrance entries</td>
                  <td class="px-4 py-3 font-bold">₹${expenses.activities.toLocaleString()}</td>
                  <td class="px-4 py-3"><span class="px-2 py-0.5 bg-tertiary/10 text-tertiary text-[10px] font-label-caps rounded-full border border-tertiary/20">CONFIRMED</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  }
};

// Expose to window
window.TravelComponents = TravelComponents;
