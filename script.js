/* ==========================================================================
   Relief Control Tower - JavaScript
   Handles sidebar navigation, dashboard buttons, and mobile menu toggling
   ========================================================================== */

(function () {
  "use strict";

  /**
   * Initialize all interactive controls once the page HTML has loaded.
   */
  function initApp() {
    const navButtons = document.querySelectorAll(".nav-link[data-page]");
    const pages = document.querySelectorAll(".page");
    const refreshButton = document.getElementById("btn-refresh");
    const simulateFloodButton = document.getElementById("btn-simulate-flood");
    const statusBanner = document.getElementById("dashboard-status");

    const menuToggleButton = document.getElementById("menu-toggle");
    const sidebar = document.getElementById("sidebar");
    const sidebarBackdrop = document.getElementById("sidebar-backdrop");

    // ========================================================================
    // Live Map Simulated Demo Data (India)
    // ========================================================================

    const INDIA_BOUNDS = [
      [7.8, 69.0],
      [32.8, 95.8]
    ];

    // Consistent vehicle location structure so simulated tracking or future GPS can plug in cleanly.
    // trackingMode is always "SIMULATED" in this task.
    const SIMULATED_VEHICLES = [
      {
        vehicleId: "TRUCK_01",
        vehicleType: "Heavy Relief Truck",
        locationName: "Guwahati Sector, Assam",
        capacity: "5,000 kg",
        latitude: 26.1445,
        longitude: 91.7362,
        trackingMode: "SIMULATED",
        lastUpdated: "2026-12-10 11:30 IST",
        status: "Available"
      },
      {
        vehicleId: "TRUCK_02",
        vehicleType: "Medium Cargo Truck",
        locationName: "Ara Sector, Bihar",
        capacity: "3,500 kg",
        latitude: 25.4,
        longitude: 83.9,
        trackingMode: "SIMULATED",
        lastUpdated: "2026-12-10 11:30 IST",
        status: "En Route"
      },
      {
        vehicleId: "TRUCK_03",
        vehicleType: "Heavy Relief Truck",
        locationName: "Bhubaneswar Sector, Odisha",
        capacity: "5,000 kg",
        latitude: 20.2961,
        longitude: 85.8245,
        trackingMode: "SIMULATED",
        lastUpdated: "2026-12-10 11:30 IST",
        status: "Available"
      },
      {
        vehicleId: "VAN_01",
        vehicleType: "Rapid Response Van",
        locationName: "Chennai Sector, Tamil Nadu",
        capacity: "1,200 kg",
        latitude: 13.0827,
        longitude: 80.2707,
        trackingMode: "SIMULATED",
        lastUpdated: "2026-12-10 11:30 IST",
        status: "Standby"
      }
    ];

    const SIMULATED_WAREHOUSES = [
      {
        warehouseId: "WAREHOUSE_A",
        locationName: "Nagpur Central Hub, Maharashtra",
        latitude: 21.1458,
        longitude: 79.0882,
        stock: "2,400 Water Packs, 1,500 Food Kits, 400 Medical Kits"
      },
      {
        warehouseId: "WAREHOUSE_B",
        locationName: "Delhi North Depot, Delhi",
        latitude: 28.6139,
        longitude: 77.209,
        stock: "1,800 Water Packs, 1,200 Blankets, 600 Tarpaulins"
      },
      {
        warehouseId: "WAREHOUSE_C",
        locationName: "Hyderabad South Depot, Telangana",
        latitude: 17.385,
        longitude: 78.4867,
        stock: "3,000 Drinking Water Cans, 950 Food Packs, 300 Medical Kits"
      }
    ];

    const SIMULATED_CAMPS = [
      {
        campId: "CAMP_01",
        locationName: "Jorhat Relief Camp, Assam",
        latitude: 26.7509,
        longitude: 94.2037,
        supplies: "Water and food",
        priority: "Critical"
      },
      {
        campId: "CAMP_02",
        locationName: "Darbhanga Relief Camp, Bihar",
        latitude: 26.1542,
        longitude: 85.8918,
        supplies: "Medical kits",
        priority: "High"
      },
      {
        campId: "CAMP_03",
        locationName: "Ernakulam Relief Camp, Kerala",
        latitude: 9.9312,
        longitude: 76.2673,
        supplies: "Drinking water",
        priority: "Normal"
      }
    ];

    const SIMULATED_FLOOD_ZONES = [
      {
        zoneId: "FLOOD_ZONE_A",
        name: "Brahmaputra Valley Demo Area, Assam",
        latitude: 26.55,
        longitude: 93.1,
        radiusMeters: 75000,
        note: "This is a simulated flood zone for demonstration purposes only, not a real flood condition."
      },
      {
        zoneId: "FLOOD_ZONE_B",
        name: "Kosi Basin Demo Area, Bihar",
        latitude: 25.95,
        longitude: 86.2,
        radiusMeters: 70000,
        note: "This is a simulated flood zone for demonstration purposes only, not a real flood condition."
      }
    ];

    const MARKER_ICONS = {
      vehicle:
        '<svg viewBox="0 0 24 24" aria-hidden="true">' +
        '<path d="M2 7h12v9H2zM14 10h4l3 3v3h-7v-6z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>' +
        '<circle cx="6.5" cy="17.5" r="1.5" fill="currentColor"/>' +
        '<circle cx="17.5" cy="17.5" r="1.5" fill="currentColor"/>' +
        "</svg>",
      warehouse:
        '<svg viewBox="0 0 24 24" aria-hidden="true">' +
        '<path d="M3 10l9-6 9 6v10H3V10z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>' +
        '<path d="M9 20v-6h6v6" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>' +
        "</svg>",
      camp:
        '<svg viewBox="0 0 24 24" aria-hidden="true">' +
        '<path d="M12 4L3 19h18L12 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>' +
        '<path d="M12 11v8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>' +
        "</svg>"
    };

    const mapCanvas = document.getElementById("live-map-canvas");
    const mapStatusBanner = document.getElementById("map-status");
    const mapLayerButtons = document.querySelectorAll(".map-control-btn[data-layer]");
    const resetMapButton = document.getElementById("btn-reset-map");

    const liveMapState = {
      map: null,
      layers: null,
      tileNoticeShown: false,
      visibleLayers: {
        vehicles: true,
        warehouses: true,
        camps: true,
        floodZones: true
      }
    };

    /**
     * Show a helpful status message above the map (for example, if offline).
     * @param {string} message - Plain text notice to display.
     */
    function showMapStatus(message) {
      if (!mapStatusBanner) {
        return;
      }
      mapStatusBanner.textContent = message;
      mapStatusBanner.hidden = false;
    }

    /**
     * Create a professional GIS marker with an SVG icon pin and clear label pill.
     * @param {string} className - Modifier class for color/shape.
     * @param {string} svgMarkup - Inline SVG icon string.
     * @param {string} label - Short marker ID label.
     * @returns {object} Leaflet DivIcon instance.
     */
    function createMarkerIcon(className, svgMarkup, label) {
      return window.L.divIcon({
        className: "custom-map-marker",
        html:
          '<div class="gis-marker-wrap">' +
          '<div class="gis-marker-pin ' +
          className +
          '">' +
          svgMarkup +
          "</div>" +
          '<span class="gis-marker-label">' +
          label +
          "</span>" +
          "</div>",
        iconSize: [0, 0],
        iconAnchor: [0, 0],
        popupAnchor: [0, -18]
      });
    }

    /**
     * Return a styled badge HTML string for priority or status values.
     * @param {string} value - Status or priority text.
     * @param {string} tone - Badge style key: critical, high, normal, or info.
     * @returns {string} HTML span badge.
     */
    function buildPopupPill(value, tone) {
      return '<span class="popup-pill popup-pill-' + tone + '">' + value + "</span>";
    }

    /**
     * Build a structured GIS popup card clearly tagged as SIMULATED DEMO DATA.
     * @param {string} category - Entity type label (e.g., "Vehicle").
     * @param {string} title - Marker ID.
     * @param {string} subtitle - Location or area name.
     * @param {Array<{label: string, valueHtml: string}>} rows - Key-value details to display.
     * @returns {string} HTML string for Leaflet bindPopup.
     */
    function buildPopupHtml(category, title, subtitle, rows) {
      const details = rows
        .map(function (row) {
          return (
            '<div class="map-popup-row">' +
            "<strong>" +
            row.label +
            ":</strong>" +
            '<span class="map-popup-value">' +
            row.valueHtml +
            "</span>" +
            "</div>"
          );
        })
        .join("");

      return (
        '<div class="map-popup">' +
        '<div class="map-popup-header">' +
        '<span class="map-popup-type">' +
        category +
        "</span>" +
        '<span class="map-popup-tag">SIMULATED DEMO DATA</span>' +
        "</div>" +
        '<div class="map-popup-title">' +
        title +
        "</div>" +
        '<div class="map-popup-subtitle">' +
        subtitle +
        "</div>" +
        '<div class="map-popup-grid">' +
        details +
        "</div>" +
        "</div>"
      );
    }

    /**
     * Populate all four simulated Leaflet layer groups once.
     */
    function populateMapLayers() {
      const L = window.L;
      const layers = liveMapState.layers;

      // 1. Vehicles
      SIMULATED_VEHICLES.forEach(function (vehicle) {
        const marker = L.marker([vehicle.latitude, vehicle.longitude], {
          icon: createMarkerIcon("marker-vehicle", MARKER_ICONS.vehicle, vehicle.vehicleId),
          title: vehicle.vehicleId
        });

        marker.bindPopup(
          buildPopupHtml("Vehicle", vehicle.vehicleId, vehicle.locationName, [
            { label: "Type", valueHtml: vehicle.vehicleType },
            { label: "Carrying Capacity", valueHtml: vehicle.capacity },
            { label: "Status", valueHtml: buildPopupPill(vehicle.status, "info") },
            { label: "Tracking Mode", valueHtml: vehicle.trackingMode },
            { label: "Last Updated", valueHtml: vehicle.lastUpdated }
          ])
        );
        marker.addTo(layers.vehicles);
      });

      // 2. Warehouses
      SIMULATED_WAREHOUSES.forEach(function (warehouse) {
        const marker = L.marker([warehouse.latitude, warehouse.longitude], {
          icon: createMarkerIcon("marker-warehouse", MARKER_ICONS.warehouse, warehouse.warehouseId),
          title: warehouse.warehouseId
        });

        marker.bindPopup(
          buildPopupHtml("Warehouse", warehouse.warehouseId, warehouse.locationName, [
            { label: "Sample Stock", valueHtml: warehouse.stock },
            { label: "Status", valueHtml: buildPopupPill("Operational", "normal") }
          ])
        );
        marker.addTo(layers.warehouses);
      });

      // 3. Relief Camps
      SIMULATED_CAMPS.forEach(function (camp) {
        const marker = L.marker([camp.latitude, camp.longitude], {
          icon: createMarkerIcon("marker-camp", MARKER_ICONS.camp, camp.campId),
          title: camp.campId
        });

        const priorityTone = camp.priority.toLowerCase();
        marker.bindPopup(
          buildPopupHtml("Relief Camp", camp.campId, camp.locationName, [
            { label: "Required Supplies", valueHtml: camp.supplies },
            { label: "Priority", valueHtml: buildPopupPill(camp.priority, priorityTone) }
          ])
        );
        marker.addTo(layers.camps);
      });

      // 4. Flood Zones (translucent red overlays with visible dashed boundaries & labels)
      SIMULATED_FLOOD_ZONES.forEach(function (zone) {
        const area = L.circle([zone.latitude, zone.longitude], {
          radius: zone.radiusMeters,
          color: "#b91c1c",
          weight: 2.5,
          dashArray: "6 4",
          fillColor: "#ef4444",
          fillOpacity: 0.28
        });

        area.bindPopup(
          buildPopupHtml("Simulated Hazard", zone.zoneId, zone.name, [
            { label: "Status", valueHtml: buildPopupPill("Simulated Flood Zone", "critical") },
            { label: "Notice", valueHtml: zone.note }
          ])
        );
        area.bindTooltip(zone.zoneId + " — Simulated Flood Zone", {
          sticky: true
        });
        area.addTo(layers.floodZones);

        // Show flood zone label inside the zone when zoomed in (hidden at overview zoom to avoid overlapping camp pins)
        const labelMarker = L.marker([zone.latitude, zone.longitude], {
          interactive: false,
          icon: L.divIcon({
            className: "flood-zone-marker",
            html: '<span class="flood-zone-label">' + zone.zoneId + "</span>",
            iconSize: [0, 0],
            iconAnchor: [0, 0]
          })
        });
        labelMarker.addTo(layers.floodZones);
      });
    }

    /**
     * Show or hide a named map layer and sync its control button state.
     * @param {string} layerName - Key in liveMapState.layers.
     * @param {boolean} shouldShow - True to display the layer, false to hide it.
     */
    function setMapLayerVisibility(layerName, shouldShow) {
      liveMapState.visibleLayers[layerName] = shouldShow;

      if (liveMapState.map && liveMapState.layers && liveMapState.layers[layerName]) {
        const layerGroup = liveMapState.layers[layerName];
        if (shouldShow) {
          if (!liveMapState.map.hasLayer(layerGroup)) {
            liveMapState.map.addLayer(layerGroup);
          }
        } else if (liveMapState.map.hasLayer(layerGroup)) {
          liveMapState.map.removeLayer(layerGroup);
        }
      }

      mapLayerButtons.forEach(function (button) {
        if (button.getAttribute("data-layer") === layerName) {
          button.classList.toggle("is-active", shouldShow);
          button.setAttribute("aria-pressed", String(shouldShow));
        }
      });
    }

    /**
     * Initialize the Leaflet map safely the first time the Live Map page opens.
     * Prevents duplicate maps or duplicate markers across section switches.
     */
    function ensureLiveMapInitialized() {
      if (!mapCanvas) {
        return;
      }

      // If already created, just refresh size now that the section is visible
      if (liveMapState.map) {
        window.setTimeout(function () {
          liveMapState.map.invalidateSize();
        }, 0);
        return;
      }

      // Handle offline / blocked Leaflet script gracefully
      if (typeof window.L === "undefined") {
        showMapStatus(
          "Map library could not be loaded. Please check your internet connection and reload the page."
        );
        mapCanvas.innerHTML =
          '<div class="map-fallback-message">Interactive map is unavailable offline because the Leaflet library could not be loaded.</div>';
        return;
      }

      const L = window.L;
      const map = L.map(mapCanvas, {
        zoomSnap: 0.25,
        minZoom: 4,
        maxZoom: 18
      });
      map.fitBounds(INDIA_BOUNDS, { padding: [12, 12] });

      const osmTiles = L.tileLayer(
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
          maxZoom: 19,
          attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }
      );

      osmTiles.on("tileerror", function () {
        if (!liveMapState.tileNoticeShown) {
          liveMapState.tileNoticeShown = true;
          showMapStatus(
            "Map background tiles could not be loaded (internet connection may be unavailable). Simulated demo markers and layer controls remain active."
          );
        }
      });

      osmTiles.addTo(map);
      L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);

      if (window.location.protocol === "file:") {
        liveMapState.tileNoticeShown = true;
        showMapStatus(
          "Opened via file:// — browsers do not send a Referer header from local files, so OpenStreetMap may block map tiles. Run the local server and open http://localhost:8000 instead."
        );
      } else if (typeof navigator !== "undefined" && navigator.onLine === false) {
        liveMapState.tileNoticeShown = true;
        showMapStatus(
          "You appear to be offline, so OpenStreetMap background tiles may not appear. Simulated demo markers remain active."
        );
      }

      liveMapState.map = map;
      liveMapState.layers = {
        vehicles: L.layerGroup().addTo(map),
        warehouses: L.layerGroup().addTo(map),
        camps: L.layerGroup().addTo(map),
        floodZones: L.layerGroup().addTo(map)
      };

      populateMapLayers();

      function syncZoomClass() {
        mapCanvas.classList.toggle("is-zoomed-in", map.getZoom() >= 6);
      }

      map.on("zoomend", syncZoomClass);

      window.setTimeout(function () {
        map.invalidateSize();
        map.fitBounds(INDIA_BOUNDS, { padding: [12, 12] });
        syncZoomClass();
      }, 0);
    }

    /**
     * Show the selected page and highlight its sidebar button.
     * @param {string} pageName - The value from data-page (for example: "dashboard").
     */
    function showPage(pageName) {
      const targetId = "page-" + pageName;

      // Hide all pages, then show only the matching page
      pages.forEach(function (page) {
        const isTarget = page.id === targetId;
        page.hidden = !isTarget;
        page.classList.toggle("is-active", isTarget);
      });

      // Update active styling and accessibility state on sidebar buttons
      navButtons.forEach(function (button) {
        const isSelected = button.getAttribute("data-page") === pageName;
        button.classList.toggle("is-active", isSelected);

        if (isSelected) {
          button.setAttribute("aria-current", "page");
        } else {
          button.removeAttribute("aria-current");
        }
      });

      // Initialize or resize the map safely when the Live Map page is opened
      if (pageName === "live-map") {
        ensureLiveMapInitialized();
      }
    }

    /**
     * Display a short status message on the Dashboard.
     * @param {string} message - Text to show in the status banner.
     */
    function showDashboardMessage(message) {
      if (!statusBanner) {
        return;
      }
      statusBanner.textContent = message;
      statusBanner.hidden = false;
    }

    /**
     * Open or close the navigation sidebar on mobile screens.
     * @param {boolean} isOpen - True to open the sidebar, false to close it.
     */
    function setMobileMenuOpen(isOpen) {
      if (!sidebar || !menuToggleButton || !sidebarBackdrop) {
        return;
      }

      sidebar.classList.toggle("is-open", isOpen);
      sidebarBackdrop.hidden = !isOpen;
      menuToggleButton.setAttribute("aria-expanded", String(isOpen));
      menuToggleButton.setAttribute(
        "aria-label",
        isOpen ? "Close navigation menu" : "Open navigation menu"
      );
    }

    // Wire up clicks for each of the six sidebar navigation items
    navButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        const pageName = button.getAttribute("data-page");
        if (pageName) {
          showPage(pageName);
          // Close the mobile drawer after selecting a page
          setMobileMenuOpen(false);
        }
      });
    });

    // Wire up Live Map layer toggle controls
    mapLayerButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        const layerName = button.getAttribute("data-layer");
        if (!layerName) {
          return;
        }
        const currentlyVisible = Boolean(liveMapState.visibleLayers[layerName]);
        setMapLayerVisibility(layerName, !currentlyVisible);
      });
    });

    // Wire up Reset Map control to restore India view and show all layers
    if (resetMapButton) {
      resetMapButton.addEventListener("click", function () {
        Object.keys(liveMapState.visibleLayers).forEach(function (layerName) {
          setMapLayerVisibility(layerName, true);
        });

        if (liveMapState.map) {
          liveMapState.map.fitBounds(INDIA_BOUNDS, { padding: [12, 12] });
          liveMapState.map.closePopup();
        }
      });
    }

    // Wire up the Refresh button on the Dashboard
    if (refreshButton) {
      refreshButton.addEventListener("click", function () {
        showDashboardMessage("Dashboard refreshed.");
      });
    }

    // Wire up the Simulate Flood button on the Dashboard
    if (simulateFloodButton) {
      simulateFloodButton.addEventListener("click", function () {
        showDashboardMessage("Flood simulation will be added in a later task.");
      });
    }

    // Wire up mobile menu open/close interactions
    if (menuToggleButton) {
      menuToggleButton.addEventListener("click", function () {
        const isCurrentlyOpen = sidebar && sidebar.classList.contains("is-open");
        setMobileMenuOpen(!isCurrentlyOpen);
      });
    }

    if (sidebarBackdrop) {
      sidebarBackdrop.addEventListener("click", function () {
        setMobileMenuOpen(false);
      });
    }

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        setMobileMenuOpen(false);
      }
    });

    window.addEventListener("resize", function () {
      const liveMapPage = document.getElementById("page-live-map");
      if (liveMapState.map && liveMapPage && !liveMapPage.hidden) {
        liveMapState.map.invalidateSize();
      }
    });

    // Ensure Dashboard is shown by default when the page opens
    showPage("dashboard");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initApp);
  } else {
    initApp();
  }
})();
