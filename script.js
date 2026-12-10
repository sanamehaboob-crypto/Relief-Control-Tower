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

    const kpiRequests = document.getElementById("kpi-requests");
    const kpiVehicles = document.getElementById("kpi-vehicles");
    const kpiSuppliers = document.getElementById("kpi-suppliers");
    const kpiHazards = document.getElementById("kpi-hazards");

    const requestsList = document.getElementById("dashboard-requests-list");
    const requestsBadge = document.getElementById("dashboard-requests-badge");
    const requestsNote = document.getElementById("dashboard-requests-note");
    const activityList = document.getElementById("dashboard-activity-list");
    const activityBadge = document.getElementById("dashboard-activity-badge");
    const activityNote = document.getElementById("dashboard-activity-note");

    const requestsTableBody = document.getElementById("requests-table-body");
    const requestsSearchInput = document.getElementById("requests-search");
    const requestsFilterPriority = document.getElementById("requests-filter-priority");
    const requestsFilterStatus = document.getElementById("requests-filter-status");
    const requestsCountSummary = document.getElementById("requests-count-summary");
    const requestsFeedback = document.getElementById("requests-feedback");
    const refreshRequestsButton = document.getElementById("btn-refresh-requests");
    const openRequestModalButton = document.getElementById("btn-open-request-modal");

    const createRequestModal = document.getElementById("create-request-modal");
    const closeRequestModalButton = document.getElementById("btn-close-request-modal");
    const cancelRequestModalButton = document.getElementById("btn-cancel-request-modal");
    const createRequestForm = document.getElementById("create-request-form");
    const requestFormFeedback = document.getElementById("request-form-feedback");
    const requestCampInput = document.getElementById("request-camp");
    const requestSupplyInput = document.getElementById("request-supply");
    const requestQuantityInput = document.getElementById("request-quantity");
    const requestPrioritySelect = document.getElementById("request-priority");
    const submitRequestButton = document.getElementById("btn-submit-request");

    const invKpiWarehouses = document.getElementById("inv-kpi-warehouses");
    const invKpiItems = document.getElementById("inv-kpi-items");
    const invKpiUnits = document.getElementById("inv-kpi-units");
    const invKpiLowStock = document.getElementById("inv-kpi-low-stock");
    const inventoryFeedback = document.getElementById("inventory-feedback");
    const warehouseCardsGrid = document.getElementById("warehouse-cards-grid");
    const inventoryTableBody = document.getElementById("inventory-table-body");
    const inventorySearchInput = document.getElementById("inventory-search");
    const inventoryFilterWarehouse = document.getElementById("inventory-filter-warehouse");
    const inventoryFilterStatus = document.getElementById("inventory-filter-status");
    const inventoryCountSummary = document.getElementById("inventory-count-summary");
    const refreshInventoryButton = document.getElementById("btn-refresh-inventory");
    const openRestockModalButton = document.getElementById("btn-open-restock-modal");

    const restockModal = document.getElementById("restock-modal");
    const closeRestockModalButton = document.getElementById("btn-close-restock-modal");
    const cancelRestockModalButton = document.getElementById("btn-cancel-restock-modal");
    const restockForm = document.getElementById("restock-form");
    const restockFormFeedback = document.getElementById("restock-form-feedback");
    const restockWarehouseSelect = document.getElementById("restock-warehouse");
    const restockItemInput = document.getElementById("restock-item");
    const restockQuantityInput = document.getElementById("restock-quantity");
    const restockUnitInput = document.getElementById("restock-unit");
    const submitRestockButton = document.getElementById("btn-submit-restock");

    const fleetKpiTotal = document.getElementById("fleet-kpi-total");
    const fleetKpiAvailable = document.getElementById("fleet-kpi-available");
    const fleetKpiActive = document.getElementById("fleet-kpi-active");
    const fleetKpiCompleted = document.getElementById("fleet-kpi-completed");
    const vehiclesFeedback = document.getElementById("vehicles-feedback");
    const vehiclesTableBody = document.getElementById("vehicles-table-body");
    const vehiclesSearchInput = document.getElementById("vehicles-search");
    const vehiclesFilterStatus = document.getElementById("vehicles-filter-status");
    const vehiclesCountSummary = document.getElementById("vehicles-count-summary");
    const dispatchesTableBody = document.getElementById("dispatches-table-body");
    const dispatchesSearchInput = document.getElementById("dispatches-search");
    const dispatchesFilterStatus = document.getElementById("dispatches-filter-status");
    const dispatchesCountSummary = document.getElementById("dispatches-count-summary");
    const refreshVehiclesButton = document.getElementById("btn-refresh-vehicles");
    const stepSimulationButton = document.getElementById("btn-step-simulation");
    const openDispatchModalButton = document.getElementById("btn-open-dispatch-modal");

    const dispatchModal = document.getElementById("dispatch-modal");
    const closeDispatchModalButton = document.getElementById("btn-close-dispatch-modal");
    const cancelDispatchModalButton = document.getElementById("btn-cancel-dispatch-modal");
    const dispatchForm = document.getElementById("dispatch-form");
    const dispatchFormFeedback = document.getElementById("dispatch-form-feedback");
    const dispatchRequestSelect = document.getElementById("dispatch-request");
    const dispatchWarehouseSelect = document.getElementById("dispatch-warehouse");
    const dispatchVehicleSelect = document.getElementById("dispatch-vehicle");
    const dispatchQuantityInput = document.getElementById("dispatch-quantity");
    const dispatchPreviewDetails = document.getElementById("dispatch-preview-details");
    const submitDispatchButton = document.getElementById("btn-submit-dispatch");

    const activityFeedback = document.getElementById("activity-feedback");
    const actKpiTotal = document.getElementById("act-kpi-total");
    const actKpiSuccess = document.getElementById("act-kpi-success");
    const actKpiWarning = document.getElementById("act-kpi-warning");
    const actKpiFailed = document.getElementById("act-kpi-failed");
    const activitySearchInput = document.getElementById("activity-search");
    const activityFilterAgent = document.getElementById("activity-filter-agent");
    const activityFilterType = document.getElementById("activity-filter-type");
    const activityFilterStatus = document.getElementById("activity-filter-status");
    const activityCountSummary = document.getElementById("activity-count-summary");
    const activityTableBody = document.getElementById("activity-table-body");
    const refreshActivityLogButton = document.getElementById("btn-refresh-activity-log");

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
    const mapStepButton = document.getElementById("btn-map-step");
    const resetMapButton = document.getElementById("btn-reset-map");

    const dashboardMapCanvas = document.getElementById("dashboard-map-canvas");
    const dashboardMapStatusBanner = document.getElementById("dashboard-map-status");
    const openFullMapButton = document.getElementById("btn-open-full-map");

    const liveMapState = {
      map: null,
      layers: null,
      tileNoticeShown: false,
      visibleLayers: {
        vehicles: true,
        warehouses: true,
        camps: true,
        floodZones: true,
        routes: true
      }
    };

    const dashboardMapState = {
      map: null,
      layers: null,
      tileNoticeShown: false
    };

    function showMapBanner(bannerEl, message) {
      if (!bannerEl) {
        return;
      }
      bannerEl.textContent = message;
      bannerEl.hidden = false;
    }

    /**
     * Show a helpful status message above the Live Map (for example, if offline).
     * @param {string} message - Plain text notice to display.
     */
    function showMapStatus(message) {
      showMapBanner(mapStatusBanner, message);
    }

    function showDashboardMapStatus(message) {
      showMapBanner(dashboardMapStatusBanner, message);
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
     * Populate (or refresh) all five Leaflet layer groups from backend or fallback demo data.
     * @param {{map: object | null, layers: object | null}} mapObj - Map state wrapper.
     * @param {object | null} backendState - Optional /api/state object.
     */
    function populateMapLayers(mapObj, backendState) {
      if (!mapObj || !mapObj.map || !mapObj.layers || typeof window.L === "undefined") {
        return;
      }
      const L = window.L;
      const layers = mapObj.layers;

      layers.vehicles.clearLayers();
      layers.warehouses.clearLayers();
      layers.camps.clearLayers();
      layers.floodZones.clearLayers();
      layers.routes.clearLayers();

      const vehicles =
        backendState && Array.isArray(backendState.vehicles)
          ? backendState.vehicles
          : SIMULATED_VEHICLES.map(function (v) {
              return {
                vehicle_id: v.vehicleId,
                vehicle_type: v.vehicleType,
                location_name: v.locationName,
                capacity: v.capacity,
                latitude: v.latitude,
                longitude: v.longitude,
                tracking_mode: "SIMULATED GPS",
                last_updated: v.lastUpdated,
                status: v.status,
                assigned_request_id: null
              };
            });

      const warehouses =
        backendState && Array.isArray(backendState.warehouses)
          ? backendState.warehouses
          : SIMULATED_WAREHOUSES.map(function (w) {
              return {
                warehouse_id: w.warehouseId,
                warehouse_name: w.locationName,
                location_name: w.locationName,
                latitude: w.latitude,
                longitude: w.longitude,
                stock_summary: w.stock,
                status: "Operational"
              };
            });

      const camps =
        backendState && Array.isArray(backendState.camps)
          ? backendState.camps
          : SIMULATED_CAMPS.map(function (c) {
              return {
                camp_id: c.campId,
                location_name: c.locationName,
                latitude: c.latitude,
                longitude: c.longitude,
                supplies: c.supplies,
                priority: c.priority
              };
            });

      const floodZones =
        backendState && Array.isArray(backendState.flood_zones)
          ? backendState.flood_zones
          : SIMULATED_FLOOD_ZONES.map(function (z) {
              return {
                zone_id: z.zoneId,
                name: z.name,
                latitude: z.latitude,
                longitude: z.longitude,
                radius_meters: z.radiusMeters,
                note: z.note
              };
            });

      const dispatches =
        backendState && Array.isArray(backendState.dispatches)
          ? backendState.dispatches
          : [];

      // 1. Vehicles (supports simulated GPS coordinate movement & live status)
      vehicles.forEach(function (vehicle) {
        const vehicleId = vehicle.vehicle_id || vehicle.vehicleId;
        const statusText = vehicle.status || "Available";
        const statusTone =
          statusText === "Available" || statusText === "Delivered"
            ? "normal"
            : statusText === "Maintenance"
              ? "critical"
              : "info";

        const marker = L.marker([vehicle.latitude, vehicle.longitude], {
          icon: createMarkerIcon("marker-vehicle", MARKER_ICONS.vehicle, vehicleId),
          title: vehicleId + " (" + statusText + ")"
        });

        const rows = [
          { label: "Type", valueHtml: vehicle.vehicle_type || "Relief Vehicle" },
          { label: "Carrying Capacity", valueHtml: vehicle.capacity || "—" },
          { label: "Status", valueHtml: buildPopupPill(statusText, statusTone) },
          {
            label: "Assigned Request",
            valueHtml: vehicle.assigned_request_id || "None"
          },
          {
            label: "Tracking Mode",
            valueHtml: (vehicle.tracking_mode || "SIMULATED GPS")
          },
          {
            label: "Simulated Coords",
            valueHtml:
              Number(vehicle.latitude).toFixed(4) +
              ", " +
              Number(vehicle.longitude).toFixed(4)
          },
          { label: "Last Updated", valueHtml: vehicle.last_updated || "—" }
        ];

        marker.bindPopup(
          buildPopupHtml("Vehicle", vehicleId, vehicle.location_name || "India Sector", rows)
        );
        marker.addTo(layers.vehicles);
      });

      // 2. Warehouses
      warehouses.forEach(function (warehouse) {
        const whId = warehouse.warehouse_id || warehouse.warehouseId;
        const marker = L.marker([warehouse.latitude, warehouse.longitude], {
          icon: createMarkerIcon("marker-warehouse", MARKER_ICONS.warehouse, whId),
          title: whId
        });

        marker.bindPopup(
          buildPopupHtml("Warehouse", whId, warehouse.location_name || warehouse.warehouse_name, [
            { label: "Sample Stock", valueHtml: warehouse.stock_summary || "Operational inventory" },
            { label: "Status", valueHtml: buildPopupPill(warehouse.status || "Operational", "normal") }
          ])
        );
        marker.addTo(layers.warehouses);
      });

      // 3. Relief Camps
      camps.forEach(function (camp) {
        const campId = camp.camp_id || camp.campId;
        const marker = L.marker([camp.latitude, camp.longitude], {
          icon: createMarkerIcon("marker-camp", MARKER_ICONS.camp, campId),
          title: campId
        });

        const priorityTone = (camp.priority || "Normal").toLowerCase();
        marker.bindPopup(
          buildPopupHtml("Relief Camp", campId, camp.location_name, [
            { label: "Required Supplies", valueHtml: camp.supplies },
            { label: "Priority", valueHtml: buildPopupPill(camp.priority, priorityTone) }
          ])
        );
        marker.addTo(layers.camps);
      });

      // 4. Flood Zones (translucent red overlays with visible dashed boundaries & labels)
      floodZones.forEach(function (zone) {
        const zoneId = zone.zone_id || zone.zoneId;
        const area = L.circle([zone.latitude, zone.longitude], {
          radius: zone.radius_meters || zone.radiusMeters || 70000,
          color: "#b91c1c",
          weight: 2.5,
          dashArray: "6 4",
          fillColor: "#ef4444",
          fillOpacity: 0.28
        });

        area.bindPopup(
          buildPopupHtml("Simulated Hazard", zoneId, zone.name, [
            { label: "Status", valueHtml: buildPopupPill(zone.water_level_status || "Simulated Flood Zone", "critical") },
            { label: "Notice", valueHtml: zone.note }
          ])
        );
        area.bindTooltip(zoneId + " — Simulated Flood Zone", {
          sticky: true
        });
        area.addTo(layers.floodZones);

        const labelMarker = L.marker([zone.latitude, zone.longitude], {
          interactive: false,
          icon: L.divIcon({
            className: "flood-zone-marker",
            html: '<span class="flood-zone-label">' + zoneId + "</span>",
            iconSize: [0, 0],
            iconAnchor: [0, 0]
          })
        });
        labelMarker.addTo(layers.floodZones);
      });

      // 5. Assigned Safe Dispatch Routes (flood-avoidance bypass polylines)
      dispatches.forEach(function (dispatch) {
        if (!Array.isArray(dispatch.route_points) || dispatch.route_points.length < 2) {
          return;
        }
        const isDelivered = dispatch.status === "Delivered";
        const routeLine = L.polyline(dispatch.route_points, {
          color: isDelivered ? "#64748b" : "#0d9488",
          weight: isDelivered ? 2.5 : 3.5,
          opacity: isDelivered ? 0.55 : 0.9,
          dashArray: isDelivered ? "4 6" : "8 6"
        });

        routeLine.bindPopup(
          buildPopupHtml("Assigned Route (SIMULATED GPS)", dispatch.dispatch_id, dispatch.warehouse_id + " → " + dispatch.camp_id, [
            { label: "Vehicle", valueHtml: dispatch.vehicle_id },
            { label: "Request", valueHtml: dispatch.request_id + " (" + dispatch.quantity + " units)" },
            { label: "Status", valueHtml: buildPopupPill(dispatch.status, isDelivered ? "normal" : "info") },
            { label: "Distance", valueHtml: dispatch.distance_km + " km" },
            { label: "Routing Agent", valueHtml: dispatch.route_summary || "Safe corridor" }
          ])
        );
        routeLine.bindTooltip(
          dispatch.dispatch_id + " (" + dispatch.vehicle_id + " → " + dispatch.camp_id + ")",
          { sticky: true }
        );
        routeLine.addTo(layers.routes);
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
     * Initialize (or resize and re-sync) a Leaflet map instance inside the given container.
     * Prevents duplicate Leaflet instances on repeated page navigation.
     */
    function initLeafletMapInstance(containerEl, mapObj, statusFn) {
      if (!containerEl) {
        return;
      }

      if (mapObj.map) {
        if (latestBackendState) {
          populateMapLayers(mapObj, latestBackendState);
        }
        window.setTimeout(function () {
          mapObj.map.invalidateSize();
        }, 0);
        return;
      }

      if (typeof window.L === "undefined") {
        statusFn(
          "Map library could not be loaded. Please check your internet connection and reload the page."
        );
        containerEl.innerHTML =
          '<div class="map-fallback-message">Interactive map is unavailable offline because the Leaflet library could not be loaded.</div>';
        return;
      }

      const L = window.L;
      const map = L.map(containerEl, {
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
        if (!mapObj.tileNoticeShown) {
          mapObj.tileNoticeShown = true;
          statusFn(
            "Map background tiles could not be loaded (internet connection may be unavailable). Simulated demo markers remain active."
          );
        }
      });

      osmTiles.addTo(map);
      L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);

      if (window.location.protocol === "file:") {
        mapObj.tileNoticeShown = true;
        statusFn(
          "Opened via file:// — browsers do not send a Referer header from local files, so OpenStreetMap may block map tiles. Run the local server and open http://localhost:8000 instead."
        );
      } else if (typeof navigator !== "undefined" && navigator.onLine === false) {
        mapObj.tileNoticeShown = true;
        statusFn(
          "You appear to be offline, so OpenStreetMap background tiles may not appear. Simulated demo markers remain active."
        );
      }

      mapObj.map = map;
      mapObj.layers = {
        vehicles: L.layerGroup().addTo(map),
        warehouses: L.layerGroup().addTo(map),
        camps: L.layerGroup().addTo(map),
        floodZones: L.layerGroup().addTo(map),
        routes: L.layerGroup().addTo(map)
      };

      populateMapLayers(mapObj, latestBackendState);

      function syncZoomClass() {
        containerEl.classList.toggle("is-zoomed-in", map.getZoom() >= 6);
      }

      map.on("zoomend", syncZoomClass);

      window.setTimeout(function () {
        map.invalidateSize();
        map.fitBounds(INDIA_BOUNDS, { padding: [12, 12] });
        syncZoomClass();
      }, 0);
    }

    /**
     * Initialize or refresh the Live Emergency Map when its section is visible.
     */
    function ensureLiveMapInitialized() {
      const livePage = document.getElementById("page-live-map");
      if (!livePage || livePage.hidden) {
        return;
      }
      initLeafletMapInstance(mapCanvas, liveMapState, showMapStatus);
    }

    /**
     * Initialize or refresh the compact Dashboard Emergency Map preview only when visible.
     */
    function ensureDashboardMapInitialized() {
      const dashPage = document.getElementById("page-dashboard");
      if (!dashPage || dashPage.hidden) {
        return;
      }
      initLeafletMapInstance(dashboardMapCanvas, dashboardMapState, showDashboardMapStatus);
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

      // Initialize or refresh active section from backend
      if (pageName === "dashboard") {
        ensureDashboardMapInitialized();
      } else if (pageName === "live-map") {
        ensureLiveMapInitialized();
      } else if (pageName === "requests") {
        if (latestBackendState) {
          renderRequestsTableFromState(latestBackendState);
        } else {
          loadDashboardFromBackend({
            loadingMessage: "Loading relief requests from backend..."
          });
        }
      } else if (pageName === "inventory") {
        loadInventoryFromBackend({
          loadingMessage: "Loading warehouse inventory from backend..."
        });
      } else if (pageName === "vehicles") {
        loadVehiclesFromBackend({
          loadingMessage: "Loading fleet & dispatch records from backend..."
        });
      } else if (pageName === "activity-log") {
        loadActivityFromBackend({
          loadingMessage: "Loading emergency operations audit trail from /api/activity..."
        });
      }
    }

    /**
     * Display a status message on the Dashboard ("success", "loading", or "error").
     * @param {string} message - Text to show in the status banner.
     * @param {string} [variant="success"] - Visual state: "success", "loading", or "error".
     */
    function showDashboardMessage(message, variant) {
      if (!statusBanner) {
        return;
      }
      const mode = variant || "success";
      statusBanner.classList.toggle("is-loading", mode === "loading");
      statusBanner.classList.toggle("is-error", mode === "error");
      statusBanner.textContent = message;
      statusBanner.hidden = false;
    }

    /**
     * Hide the Dashboard status banner.
     */
    function hideDashboardMessage() {
      if (!statusBanner) {
        return;
      }
      statusBanner.hidden = true;
      statusBanner.classList.remove("is-loading", "is-error");
      statusBanner.textContent = "";
    }

    /**
     * Enable or disable Dashboard action buttons while an API request is running.
     * @param {boolean} isDisabled - True while loading, false when idle.
     */
    function setDashboardButtonsDisabled(isDisabled) {
      if (refreshButton) {
        refreshButton.disabled = isDisabled;
      }
      if (simulateFloodButton) {
        simulateFloodButton.disabled = isDisabled;
      }
    }

    /**
     * Replace a list container with a single loading, empty, or error message item.
     * @param {HTMLElement | null} listEl - Target <ul> element.
     * @param {string} message - Message to display.
     * @param {boolean} isError - True to style as an error row.
     */
    function renderListStateMessage(listEl, message, isError) {
      if (!listEl) {
        return;
      }
      listEl.innerHTML = "";
      const li = document.createElement("li");
      li.className = isError ? "list-state-message is-error" : "list-state-message";
      li.textContent = message;
      listEl.appendChild(li);
    }

    /**
     * Clear stale KPI and list content and show an explicit error state if API calls fail.
     * @param {string} message - User-friendly error explanation.
     */
    function renderDashboardError(message) {
      if (kpiRequests) kpiRequests.textContent = "—";
      if (kpiVehicles) kpiVehicles.textContent = "—";
      if (kpiSuppliers) kpiSuppliers.textContent = "—";
      if (kpiHazards) kpiHazards.textContent = "—";

      if (requestsNote) {
        requestsNote.textContent = "Backend data unavailable.";
      }
      if (activityNote) {
        activityNote.textContent = "Backend data unavailable.";
      }

      renderListStateMessage(requestsList, "Unable to load priority requests from /api/state.", true);
      renderListStateMessage(activityList, "Unable to load agent activity from /api/state.", true);
      showDashboardMapStatus("Live backend map data unavailable; displaying simulated baseline preview.");
      showDashboardMessage(message, "error");
    }

    /**
     * Render the Priority Requests list from backend state.
     * @param {Array<object>} requests - Array of request objects from /api/state.
     */
    function renderPriorityRequests(requests) {
      if (!requestsList) {
        return;
      }

      if (!requests.length) {
        renderListStateMessage(requestsList, "No active relief requests recorded.", false);
        return;
      }

      const priorityRank = { Critical: 0, High: 1, Normal: 2 };
      const sorted = requests.slice().sort(function (a, b) {
        const rankA = Object.prototype.hasOwnProperty.call(priorityRank, a.priority)
          ? priorityRank[a.priority]
          : 9;
        const rankB = Object.prototype.hasOwnProperty.call(priorityRank, b.priority)
          ? priorityRank[b.priority]
          : 9;
        return rankA - rankB;
      });

      requestsList.innerHTML = "";

      sorted.slice(0, 5).forEach(function (req) {
        const li = document.createElement("li");
        li.className = "request-item";

        const infoDiv = document.createElement("div");
        infoDiv.className = "request-info";

        const campSpan = document.createElement("span");
        campSpan.className = "request-camp";
        campSpan.textContent = req.camp_id || req.request_id || "CAMP";

        const suppliesSpan = document.createElement("span");
        suppliesSpan.className = "request-supplies";
        const quantityLabel = typeof req.quantity === "number" ? " (" + req.quantity + " units)" : "";
        suppliesSpan.textContent = (req.supply_type || "Supplies") + quantityLabel;

        infoDiv.appendChild(campSpan);
        infoDiv.appendChild(suppliesSpan);

        const priorityText = req.priority || "Normal";
        const normalized = priorityText.toLowerCase();
        const badgeClass =
          normalized === "critical" || normalized === "high" || normalized === "normal"
            ? "priority-" + normalized
            : "priority-normal";

        const badgeSpan = document.createElement("span");
        badgeSpan.className = "priority-badge " + badgeClass;
        badgeSpan.textContent = priorityText;

        li.appendChild(infoDiv);
        li.appendChild(badgeSpan);
        requestsList.appendChild(li);
      });
    }

    /**
     * Render Recent Agent Activity from backend activity_log (newest first).
     * @param {Array<object>} activityLog - Array of activity events from /api/state.
     */
    function renderAgentActivity(activityLog) {
      if (!activityList) {
        return;
      }

      if (!activityLog.length) {
        renderListStateMessage(activityList, "No agent activity events recorded yet.", false);
        return;
      }

      activityList.innerHTML = "";

      activityLog
        .slice()
        .reverse()
        .slice(0, 5)
        .forEach(function (entry) {
          const li = document.createElement("li");
          li.className = "activity-item";

          const headerDiv = document.createElement("div");
          headerDiv.className = "activity-header";

          const agentSpan = document.createElement("span");
          agentSpan.className = "activity-agent";
          agentSpan.textContent = entry.agent || "System Agent";

          headerDiv.appendChild(agentSpan);

          if (entry.timestamp) {
            const timeSpan = document.createElement("span");
            timeSpan.className = "activity-time";
            timeSpan.textContent = entry.timestamp;
            headerDiv.appendChild(timeSpan);
          }

          const messageSpan = document.createElement("span");
          messageSpan.className = "activity-message";
          messageSpan.textContent = entry.message || "";

          li.appendChild(headerDiv);
          li.appendChild(messageSpan);
          activityList.appendChild(li);
        });
    }

    /**
     * Populate all Dashboard KPI cards and panels from a validated /api/state payload.
     * @param {object} state - Backend response object from GET /api/state.
     */
    function renderDashboardState(state) {
      if (
        !state ||
        !state.summary ||
        !Array.isArray(state.requests) ||
        !Array.isArray(state.activity_log)
      ) {
        throw new Error("Unexpected response format from /api/state.");
      }

      const summary = state.summary;
      if (kpiRequests) kpiRequests.textContent = String(summary.relief_requests ?? 0);
      if (kpiVehicles) kpiVehicles.textContent = String(summary.available_vehicles ?? 0);
      if (kpiSuppliers) kpiSuppliers.textContent = String(summary.warehouses ?? 0);
      if (kpiHazards) kpiHazards.textContent = String(summary.active_hazards ?? 0);

      const labelText = state.data_label || "SIMULATED DEMO DATA";
      if (requestsBadge) requestsBadge.textContent = labelText;
      if (activityBadge) activityBadge.textContent = labelText;

      if (requestsNote) {
        requestsNote.textContent = state.flood_simulation_active
          ? "Simulated flood scenario active — prioritized backend requests."
          : "Live simulated requests from backend.";
      }
      if (activityNote) {
        activityNote.textContent = "Latest events recorded by the backend (" + labelText + ").";
      }

      renderPriorityRequests(state.requests);
      renderAgentActivity(state.activity_log);
    }

    let latestBackendState = null;

    /**
     * Show a status message in the Requests page feedback banner.
     * @param {string} message - Text to display.
     * @param {string} [variant="success"] - "success", "loading", or "error".
     */
    function showRequestsFeedback(message, variant) {
      if (!requestsFeedback) {
        return;
      }
      const mode = variant || "success";
      requestsFeedback.classList.toggle("is-loading", mode === "loading");
      requestsFeedback.classList.toggle("is-error", mode === "error");
      requestsFeedback.textContent = message;
      requestsFeedback.hidden = false;
    }

    /**
     * Hide the Requests page feedback banner.
     */
    function hideRequestsFeedback() {
      if (!requestsFeedback) {
        return;
      }
      requestsFeedback.hidden = true;
      requestsFeedback.classList.remove("is-loading", "is-error");
      requestsFeedback.textContent = "";
    }

    /**
     * Render a single full-width state row inside the Requests table.
     * @param {string} message - Loading, empty, or error message.
     * @param {boolean} isError - True to style as an error row.
     */
    function renderRequestsTableState(message, isError) {
      if (!requestsTableBody) {
        return;
      }
      requestsTableBody.innerHTML = "";
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 8;
      td.className = isError ? "table-state-cell is-error" : "table-state-cell";
      td.textContent = message;
      tr.appendChild(td);
      requestsTableBody.appendChild(tr);
    }

    /**
     * Display clear error state on the Requests page when backend calls fail.
     * @param {string} message - Error summary.
     */
    function renderRequestsError(message) {
      if (requestsCountSummary) {
        requestsCountSummary.textContent = "Data unavailable";
      }
      renderRequestsTableState("Unable to load relief requests from /api/state.", true);
      showRequestsFeedback(message, "error");
    }

    /**
     * Filter and render the Requests table using backend state as source of truth.
     * @param {object | null} state - Latest state returned by GET /api/state.
     */
    function renderRequestsTableFromState(state) {
      if (!requestsTableBody) {
        return;
      }

      if (!state || !Array.isArray(state.requests)) {
        renderRequestsError("Relief requests could not be loaded from backend.");
        return;
      }

      const allRequests = state.requests;
      const searchQuery = requestsSearchInput
        ? requestsSearchInput.value.trim().toLowerCase()
        : "";
      const priorityFilter = requestsFilterPriority
        ? requestsFilterPriority.value
        : "ALL";
      const statusFilter = requestsFilterStatus
        ? requestsFilterStatus.value
        : "ALL";

      const filtered = allRequests.filter(function (req) {
        const matchesPriority =
          priorityFilter === "ALL" || req.priority === priorityFilter;
        const matchesStatus =
          statusFilter === "ALL" || req.status === statusFilter;

        if (!matchesPriority || !matchesStatus) {
          return false;
        }

        if (!searchQuery) {
          return true;
        }

        const haystack = [
          req.request_id,
          req.camp_id,
          req.location_name,
          req.supply_type
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();

        return haystack.includes(searchQuery);
      });

      if (requestsCountSummary) {
        requestsCountSummary.textContent =
          "Showing " + filtered.length + " of " + allRequests.length + " requests";
      }

      if (!allRequests.length) {
        renderRequestsTableState("No relief requests recorded in the backend.", false);
        return;
      }

      if (!filtered.length) {
        renderRequestsTableState(
          "No relief requests match your current search or filters.",
          false
        );
        return;
      }

      requestsTableBody.innerHTML = "";

      filtered.forEach(function (req) {
        const tr = document.createElement("tr");

        // 1. Request ID
        const idTd = document.createElement("td");
        idTd.className = "table-id";
        idTd.textContent = req.request_id || "—";

        // 2. Camp / Location
        const campTd = document.createElement("td");
        const campWrap = document.createElement("div");
        campWrap.className = "table-camp-cell";
        const campIdSpan = document.createElement("span");
        campIdSpan.className = "table-camp-id";
        campIdSpan.textContent = req.camp_id || "—";
        campWrap.appendChild(campIdSpan);
        if (req.location_name && req.location_name !== req.camp_id) {
          const locSpan = document.createElement("span");
          locSpan.className = "table-camp-location";
          locSpan.textContent = req.location_name;
          campWrap.appendChild(locSpan);
        }
        campTd.appendChild(campWrap);

        // 3. Requested Supplies
        const supplyTd = document.createElement("td");
        supplyTd.textContent = req.supply_type || "—";

        // 4. Quantity
        const qtyTd = document.createElement("td");
        qtyTd.textContent =
          typeof req.quantity === "number" ? req.quantity + " units" : "—";

        // 5. Priority
        const priorityTd = document.createElement("td");
        const priorityText = req.priority || "Normal";
        const priorityNorm = priorityText.toLowerCase();
        const priorityClass =
          priorityNorm === "critical" ||
          priorityNorm === "high" ||
          priorityNorm === "normal"
            ? "priority-" + priorityNorm
            : "priority-normal";
        const priorityBadge = document.createElement("span");
        priorityBadge.className = "priority-badge " + priorityClass;
        priorityBadge.textContent = priorityText;
        priorityTd.appendChild(priorityBadge);

        // 6. Inventory Availability (read-only check from backend)
        const availTd = document.createElement("td");
        const availWrap = document.createElement("div");
        availWrap.className = "availability-cell";
        const availObj = req.availability || { status: "Not Found", available_quantity: 0, matching_warehouses: [] };
        const availStatus = availObj.status || "Not Found";
        const availSlug = availStatus.toLowerCase().replace(/\s+/g, "-");

        const availBadge = document.createElement("span");
        availBadge.className = "avail-badge avail-" + availSlug;
        availBadge.textContent = availStatus;
        availWrap.appendChild(availBadge);

        if (availStatus !== "Not Found") {
          const availDetail = document.createElement("span");
          availDetail.className = "avail-detail";
          const whList = Array.isArray(availObj.matching_warehouses) && availObj.matching_warehouses.length
            ? " (" + availObj.matching_warehouses.join(", ") + ")"
            : "";
          availDetail.textContent =
            (typeof availObj.available_quantity === "number" ? availObj.available_quantity.toLocaleString() : "0") +
            " units" +
            whList;
          availWrap.appendChild(availDetail);
        }
        availTd.appendChild(availWrap);

        // 7. Status
        const statusTd = document.createElement("td");
        const statusText = req.status || "Pending";
        const statusSlug = statusText.toLowerCase().replace(/\s+/g, "-");
        const statusPill = document.createElement("span");
        statusPill.className = "status-pill status-" + statusSlug;
        statusPill.textContent = statusText;
        statusTd.appendChild(statusPill);

        // 8. Created Time
        const timeTd = document.createElement("td");
        timeTd.className = "table-time";
        timeTd.textContent = req.created_at || "—";

        tr.appendChild(idTd);
        tr.appendChild(campTd);
        tr.appendChild(supplyTd);
        tr.appendChild(qtyTd);
        tr.appendChild(priorityTd);
        tr.appendChild(availTd);
        tr.appendChild(statusTd);
        tr.appendChild(timeTd);
        requestsTableBody.appendChild(tr);
      });
    }

    /**
     * Show or hide inline error feedback inside the Create Request modal form.
     * @param {string | null} message - Error text or null to hide.
     */
    function setRequestFormError(message) {
      if (!requestFormFeedback) {
        return;
      }
      if (!message) {
        requestFormFeedback.hidden = true;
        requestFormFeedback.textContent = "";
        return;
      }
      requestFormFeedback.textContent = message;
      requestFormFeedback.hidden = false;
    }

    /**
     * Open the Create Request modal dialog.
     */
    function openRequestModal() {
      if (!createRequestModal) {
        return;
      }
      setRequestFormError(null);
      createRequestModal.hidden = false;
      if (requestCampInput) {
        requestCampInput.focus();
      }
    }

    /**
     * Close the Create Request modal dialog.
     */
    function closeRequestModal() {
      if (!createRequestModal) {
        return;
      }
      createRequestModal.hidden = true;
      setRequestFormError(null);
    }

    /**
     * Extract a readable error string from a FastAPI error response.
     * @param {Response} response - Fetch response object.
     * @returns {Promise<string>} Human-readable error message.
     */
    async function extractApiErrorMessage(response) {
      let errDetail = "HTTP " + response.status;
      try {
        const errJson = await response.json();
        if (errJson && errJson.detail) {
          if (Array.isArray(errJson.detail)) {
            errDetail = errJson.detail
              .map(function (item) {
                const field =
                  Array.isArray(item.loc) && item.loc.length
                    ? item.loc[item.loc.length - 1]
                    : "field";
                return field + ": " + (item.msg || "invalid value");
              })
              .join("; ");
          } else {
            errDetail = String(errJson.detail);
          }
        }
      } catch {}
      return errDetail;
    }

    /**
     * Fetch unified state from GET /api/state using a relative URL.
     * @returns {Promise<object>} Parsed state JSON.
     */
    async function fetchApiState() {
      const response = await fetch("/api/state", { cache: "no-store" });
      if (!response.ok) {
        throw new Error("Failed to fetch /api/state (HTTP " + response.status + ").");
      }
      return response.json();
    }

    /**
     * Apply a freshly fetched backend state across Dashboard, Requests, Fleet, Activity Log, and Live Map.
     * @param {object} state - State JSON from GET /api/state.
     */
    function applyBackendState(state) {
      renderDashboardState(state);
      latestBackendState = state;
      renderRequestsTableFromState(state);
      renderFleetFromState(state);
      renderFullActivityLog(state.activity_log);
      if (Array.isArray(state.inventory_items) && Array.isArray(state.warehouses) && state.inventory_summary) {
        applyInventoryPayload({
          data_label: state.data_label,
          summary: state.inventory_summary,
          warehouses: state.warehouses,
          items: state.inventory_items,
          last_updated: state.last_updated
        });
      }
      if (liveMapState.map) {
        populateMapLayers(liveMapState, state);
      }
      if (dashboardMapState.map) {
        populateMapLayers(dashboardMapState, state);
        if (dashboardMapStatusBanner && !dashboardMapState.tileNoticeShown) {
          dashboardMapStatusBanner.hidden = true;
          dashboardMapStatusBanner.textContent = "";
        }
      } else {
        ensureDashboardMapInitialized();
      }
    }

    /**
     * Load or refresh Dashboard and Requests data from the backend.
     * @param {{loadingMessage?: string, successMessage?: string, requestsSuccessMessage?: string}} [options]
     */
    async function loadDashboardFromBackend(options) {
      const opts = options || {};
      setDashboardButtonsDisabled(true);
      if (refreshRequestsButton) {
        refreshRequestsButton.disabled = true;
      }

      if (opts.loadingMessage) {
        showDashboardMessage(opts.loadingMessage, "loading");
        showRequestsFeedback(opts.loadingMessage, "loading");
      }

      try {
        const state = await fetchApiState();
        applyBackendState(state);

        if (opts.successMessage) {
          showDashboardMessage(opts.successMessage, "success");
        } else {
          hideDashboardMessage();
        }

        if (opts.requestsSuccessMessage) {
          showRequestsFeedback(opts.requestsSuccessMessage, "success");
        } else {
          hideRequestsFeedback();
        }
      } catch (error) {
        latestBackendState = null;
        const detail = error && error.message ? error.message : "Network error.";
        const errMsg = "Could not load data from backend (" + detail + ").";
        renderDashboardError(errMsg);
        renderRequestsError(errMsg);
      } finally {
        setDashboardButtonsDisabled(false);
        if (refreshRequestsButton) {
          refreshRequestsButton.disabled = false;
        }
      }
    }

    /**
     * Validate and submit a new relief request to POST /api/requests, then refresh backend state.
     * @param {SubmitEvent} event - Form submit event.
     */
    async function handleCreateRequestSubmit(event) {
      event.preventDefault();
      setRequestFormError(null);

      const campValue = requestCampInput ? requestCampInput.value.trim() : "";
      const supplyValue = requestSupplyInput ? requestSupplyInput.value.trim() : "";
      const rawQuantity = requestQuantityInput ? requestQuantityInput.value.trim() : "";
      const parsedQuantity = Number(rawQuantity);
      const priorityValue = requestPrioritySelect ? requestPrioritySelect.value : "Auto";

      if (!campValue) {
        setRequestFormError("Please enter a Camp or Location.");
        if (requestCampInput) requestCampInput.focus();
        return;
      }

      if (!supplyValue) {
        setRequestFormError("Please enter the requested supply or item name.");
        if (requestSupplyInput) requestSupplyInput.focus();
        return;
      }

      if (
        !rawQuantity ||
        !Number.isInteger(parsedQuantity) ||
        parsedQuantity <= 0 ||
        parsedQuantity > 100000
      ) {
        setRequestFormError("Quantity must be a positive whole number between 1 and 100,000.");
        if (requestQuantityInput) requestQuantityInput.focus();
        return;
      }

      if (submitRequestButton) {
        submitRequestButton.disabled = true;
        submitRequestButton.textContent = "Submitting...";
      }

      try {
        const response = await fetch("/api/requests", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json"
          },
          body: JSON.stringify({
            camp_id: campValue,
            supply_type: supplyValue,
            quantity: parsedQuantity,
            priority: priorityValue === "Auto" ? null : priorityValue
          })
        });

        if (!response.ok) {
          const detail = await extractApiErrorMessage(response);
          throw new Error(detail);
        }

        const result = await response.json();
        const created = result && result.request ? result.request : null;

        // Refresh state from backend so Requests table and Dashboard stay completely in sync
        const freshState = await fetchApiState();
        applyBackendState(freshState);

        if (createRequestForm) {
          createRequestForm.reset();
        }
        closeRequestModal();

        const createdLabel = created
          ? created.request_id + " for " + created.camp_id + " (" + created.priority + " priority)"
          : "New relief request";
        showRequestsFeedback(
          createdLabel + " submitted and synced with backend.",
          "success"
        );
        showDashboardMessage(
          "New request (" + createdLabel + ") recorded. Dashboard updated.",
          "success"
        );
      } catch (error) {
        const detail = error && error.message ? error.message : "Network error.";
        setRequestFormError("Could not submit request: " + detail);
      } finally {
        if (submitRequestButton) {
          submitRequestButton.disabled = false;
          submitRequestButton.textContent = "Submit Request";
        }
      }
    }

    /**
     * Trigger POST /api/simulate-flood and then reload /api/state to refresh Dashboard & Requests.
     */
    async function triggerFloodSimulation() {
      setDashboardButtonsDisabled(true);
      showDashboardMessage("Activating simulated flood scenario...", "loading");

      try {
        const simResponse = await fetch("/api/simulate-flood", {
          method: "POST",
          headers: { Accept: "application/json" }
        });

        if (!simResponse.ok) {
          const errDetail = await extractApiErrorMessage(simResponse);
          throw new Error("Flood simulation failed (" + errDetail + ").");
        }

        const state = await fetchApiState();
        applyBackendState(state);
        showDashboardMessage(
          "Simulated flood scenario activated. Dashboard updated from backend.",
          "success"
        );
      } catch (error) {
        latestBackendState = null;
        const detail = error && error.message ? error.message : "Network error.";
        const errMsg = "Could not complete flood simulation (" + detail + ").";
        renderDashboardError(errMsg);
        renderRequestsError(errMsg);
      } finally {
        setDashboardButtonsDisabled(false);
      }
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

    // Wire up the Refresh button on the Dashboard to re-fetch /api/state
    if (refreshButton) {
      refreshButton.addEventListener("click", function () {
        loadDashboardFromBackend({
          loadingMessage: "Refreshing dashboard data from backend...",
          successMessage: "Dashboard refreshed from backend."
        });
      });
    }

    // Wire up the Simulate Flood button to call POST /api/simulate-flood then reload /api/state
    if (simulateFloodButton) {
      simulateFloodButton.addEventListener("click", function () {
        triggerFloodSimulation();
      });
    }

    // Wire up Requests Management search, filters, refresh, and modal form
    if (requestsSearchInput) {
      requestsSearchInput.addEventListener("input", function () {
        if (latestBackendState) {
          renderRequestsTableFromState(latestBackendState);
        }
      });
    }

    if (requestsFilterPriority) {
      requestsFilterPriority.addEventListener("change", function () {
        if (latestBackendState) {
          renderRequestsTableFromState(latestBackendState);
        }
      });
    }

    if (requestsFilterStatus) {
      requestsFilterStatus.addEventListener("change", function () {
        if (latestBackendState) {
          renderRequestsTableFromState(latestBackendState);
        }
      });
    }

    if (refreshRequestsButton) {
      refreshRequestsButton.addEventListener("click", function () {
        loadDashboardFromBackend({
          loadingMessage: "Refreshing relief requests from backend...",
          requestsSuccessMessage: "Relief requests refreshed from backend."
        });
      });
    }

    if (openRequestModalButton) {
      openRequestModalButton.addEventListener("click", function () {
        openRequestModal();
      });
    }

    if (closeRequestModalButton) {
      closeRequestModalButton.addEventListener("click", function () {
        closeRequestModal();
      });
    }

    if (cancelRequestModalButton) {
      cancelRequestModalButton.addEventListener("click", function () {
        closeRequestModal();
      });
    }

    if (createRequestModal) {
      createRequestModal.addEventListener("click", function (event) {
        if (event.target === createRequestModal) {
          closeRequestModal();
        }
      });
    }

    if (createRequestForm) {
      createRequestForm.addEventListener("submit", handleCreateRequestSubmit);
    }

    // ========================================================================
    // Inventory Management Module (GET /api/inventory & POST /api/inventory/restock)
    // ========================================================================

    let latestInventoryPayload = null;

    /**
     * Show a status banner on the Inventory page ("success", "loading", or "error").
     * @param {string} message - Message to display.
     * @param {string} [variant="success"] - Visual state.
     */
    function showInventoryFeedback(message, variant) {
      if (!inventoryFeedback) {
        return;
      }
      const mode = variant || "success";
      inventoryFeedback.classList.toggle("is-loading", mode === "loading");
      inventoryFeedback.classList.toggle("is-error", mode === "error");
      inventoryFeedback.textContent = message;
      inventoryFeedback.hidden = false;
    }

    /**
     * Hide the Inventory page status banner.
     */
    function hideInventoryFeedback() {
      if (!inventoryFeedback) {
        return;
      }
      inventoryFeedback.hidden = true;
      inventoryFeedback.classList.remove("is-loading", "is-error");
      inventoryFeedback.textContent = "";
    }

    /**
     * Render a single full-width state row inside the Inventory table.
     * @param {string} message - Loading, empty, or error message.
     * @param {boolean} isError - True for error styling.
     */
    function renderInventoryTableState(message, isError) {
      if (!inventoryTableBody) {
        return;
      }
      inventoryTableBody.innerHTML = "";
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = isError ? "table-state-cell is-error" : "table-state-cell";
      td.textContent = message;
      tr.appendChild(td);
      inventoryTableBody.appendChild(tr);
    }

    /**
     * Clear stale KPI, warehouse, and table values and display an error state.
     * @param {string} message - Error summary.
     */
    function renderInventoryError(message) {
      if (invKpiWarehouses) invKpiWarehouses.textContent = "—";
      if (invKpiItems) invKpiItems.textContent = "—";
      if (invKpiUnits) invKpiUnits.textContent = "—";
      if (invKpiLowStock) invKpiLowStock.textContent = "—";

      if (warehouseCardsGrid) {
        warehouseCardsGrid.innerHTML = "";
        const errBox = document.createElement("div");
        errBox.className = "panel list-state-message is-error";
        errBox.textContent = "Unable to load warehouse overview from /api/inventory.";
        warehouseCardsGrid.appendChild(errBox);
      }

      if (inventoryCountSummary) {
        inventoryCountSummary.textContent = "Data unavailable";
      }
      renderInventoryTableState("Unable to load supply inventory from /api/inventory.", true);
      showInventoryFeedback(message, "error");
    }

    /**
     * Populate warehouse dropdowns (filter + restock modal) from backend warehouses.
     * @param {Array<object>} warehouses - Warehouse array from /api/inventory.
     */
    function populateWarehouseDropdowns(warehouses) {
      if (inventoryFilterWarehouse) {
        const previousFilter = inventoryFilterWarehouse.value || "ALL";
        inventoryFilterWarehouse.innerHTML = "";
        const allOpt = document.createElement("option");
        allOpt.value = "ALL";
        allOpt.textContent = "All Warehouses";
        inventoryFilterWarehouse.appendChild(allOpt);

        warehouses.forEach(function (wh) {
          const opt = document.createElement("option");
          opt.value = wh.warehouse_id;
          opt.textContent = wh.warehouse_id + " — " + (wh.warehouse_name || wh.location_name);
          inventoryFilterWarehouse.appendChild(opt);
        });

        const hasPrevious = Array.from(inventoryFilterWarehouse.options).some(function (o) {
          return o.value === previousFilter;
        });
        inventoryFilterWarehouse.value = hasPrevious ? previousFilter : "ALL";
      }

      if (restockWarehouseSelect) {
        const previousRestock = restockWarehouseSelect.value || "";
        restockWarehouseSelect.innerHTML = "";
        const promptOpt = document.createElement("option");
        promptOpt.value = "";
        promptOpt.textContent = "Select a warehouse...";
        restockWarehouseSelect.appendChild(promptOpt);

        warehouses.forEach(function (wh) {
          const opt = document.createElement("option");
          opt.value = wh.warehouse_id;
          opt.textContent = wh.warehouse_id + " — " + (wh.warehouse_name || wh.location_name);
          restockWarehouseSelect.appendChild(opt);
        });

        const hasPrevRestock = Array.from(restockWarehouseSelect.options).some(function (o) {
          return o.value === previousRestock;
        });
        restockWarehouseSelect.value = hasPrevRestock ? previousRestock : "";
      }
    }

    /**
     * Render the three warehouse management cards from backend warehouse data.
     * @param {Array<object>} warehouses - Warehouse list from /api/inventory.
     */
    function renderWarehouseCards(warehouses) {
      if (!warehouseCardsGrid) {
        return;
      }

      if (!warehouses.length) {
        warehouseCardsGrid.innerHTML = "";
        const emptyBox = document.createElement("div");
        emptyBox.className = "panel list-state-message";
        emptyBox.textContent = "No warehouses found in backend.";
        warehouseCardsGrid.appendChild(emptyBox);
        return;
      }

      warehouseCardsGrid.innerHTML = "";

      warehouses.forEach(function (wh) {
        const card = document.createElement("article");
        card.className = "warehouse-card";

        const header = document.createElement("div");
        header.className = "warehouse-card-header";

        const titleWrap = document.createElement("div");
        const idEl = document.createElement("div");
        idEl.className = "warehouse-id";
        idEl.textContent = wh.warehouse_id || "—";

        const nameEl = document.createElement("div");
        nameEl.className = "warehouse-name";
        nameEl.textContent = wh.warehouse_name || wh.location_name || "Warehouse";

        const locEl = document.createElement("div");
        locEl.className = "warehouse-location";
        locEl.textContent = wh.location_name || "—";

        titleWrap.appendChild(idEl);
        titleWrap.appendChild(nameEl);
        titleWrap.appendChild(locEl);

        const statusBadge = document.createElement("span");
        statusBadge.className = "status-pill status-fulfilled";
        statusBadge.textContent = wh.status || "Operational";

        header.appendChild(titleWrap);
        header.appendChild(statusBadge);

        const metrics = document.createElement("div");
        metrics.className = "warehouse-metrics";

        const itemsMetric = document.createElement("div");
        itemsMetric.className = "warehouse-metric";
        const itemsLbl = document.createElement("div");
        itemsLbl.className = "warehouse-metric-label";
        itemsLbl.textContent = "Supply Items";
        const itemsVal = document.createElement("div");
        itemsVal.className = "warehouse-metric-value";
        itemsVal.textContent = String(wh.item_count ?? 0);
        itemsMetric.appendChild(itemsLbl);
        itemsMetric.appendChild(itemsVal);

        const unitsMetric = document.createElement("div");
        unitsMetric.className = "warehouse-metric";
        const unitsLbl = document.createElement("div");
        unitsLbl.className = "warehouse-metric-label";
        unitsLbl.textContent = "Total Stock";
        const unitsVal = document.createElement("div");
        unitsVal.className = "warehouse-metric-value";
        unitsVal.textContent =
          typeof wh.total_units === "number" ? wh.total_units.toLocaleString() : "0";
        unitsMetric.appendChild(unitsLbl);
        unitsMetric.appendChild(unitsVal);

        const lowMetric = document.createElement("div");
        lowMetric.className = "warehouse-metric";
        const lowLbl = document.createElement("div");
        lowLbl.className = "warehouse-metric-label";
        lowLbl.textContent = "Low Stock";
        const lowVal = document.createElement("div");
        const lowCount = Number(wh.low_stock_count || 0);
        lowVal.className =
          lowCount > 0 ? "warehouse-metric-value has-alert" : "warehouse-metric-value";
        lowVal.textContent = String(lowCount);
        lowMetric.appendChild(lowLbl);
        lowMetric.appendChild(lowVal);

        metrics.appendChild(itemsMetric);
        metrics.appendChild(unitsMetric);
        metrics.appendChild(lowMetric);

        card.appendChild(header);
        card.appendChild(metrics);
        warehouseCardsGrid.appendChild(card);
      });
    }

    /**
     * Filter and render the Inventory table from backend inventory payload.
     * @param {object | null} payload - Response from GET /api/inventory.
     */
    function renderInventoryTableFromPayload(payload) {
      if (!inventoryTableBody) {
        return;
      }

      if (!payload || !Array.isArray(payload.items)) {
        renderInventoryError("Inventory items could not be loaded from backend.");
        return;
      }

      const allItems = payload.items;
      const searchQuery = inventorySearchInput
        ? inventorySearchInput.value.trim().toLowerCase()
        : "";
      const warehouseFilter = inventoryFilterWarehouse
        ? inventoryFilterWarehouse.value
        : "ALL";
      const statusFilter = inventoryFilterStatus
        ? inventoryFilterStatus.value
        : "ALL";

      const filtered = allItems.filter(function (item) {
        const matchesWarehouse =
          warehouseFilter === "ALL" || item.warehouse_id === warehouseFilter;
        const matchesStatus =
          statusFilter === "ALL" || item.status === statusFilter;

        if (!matchesWarehouse || !matchesStatus) {
          return false;
        }

        if (!searchQuery) {
          return true;
        }

        const haystack = [
          item.warehouse_id,
          item.warehouse_name,
          item.item_name,
          item.unit
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();

        return haystack.includes(searchQuery);
      });

      if (inventoryCountSummary) {
        inventoryCountSummary.textContent =
          "Showing " + filtered.length + " of " + allItems.length + " items";
      }

      if (!allItems.length) {
        renderInventoryTableState("No inventory items recorded in the backend.", false);
        return;
      }

      if (!filtered.length) {
        renderInventoryTableState(
          "No inventory items match your current search or filters.",
          false
        );
        return;
      }

      inventoryTableBody.innerHTML = "";

      filtered.forEach(function (item) {
        const tr = document.createElement("tr");

        // 1. Warehouse
        const whTd = document.createElement("td");
        const whWrap = document.createElement("div");
        whWrap.className = "table-camp-cell";
        const whIdSpan = document.createElement("span");
        whIdSpan.className = "table-camp-id";
        whIdSpan.textContent = item.warehouse_id || "—";
        whWrap.appendChild(whIdSpan);
        if (item.warehouse_name) {
          const whNameSpan = document.createElement("span");
          whNameSpan.className = "table-camp-location";
          whNameSpan.textContent = item.warehouse_name;
          whWrap.appendChild(whNameSpan);
        }
        whTd.appendChild(whWrap);

        // 2. Item / Supply Name
        const itemTd = document.createElement("td");
        itemTd.className = "table-id";
        itemTd.textContent = item.item_name || "—";

        // 3. Available Quantity
        const qtyTd = document.createElement("td");
        qtyTd.textContent =
          typeof item.quantity === "number" ? item.quantity.toLocaleString() : "—";

        // 4. Unit
        const unitTd = document.createElement("td");
        unitTd.textContent = item.unit || "—";

        // 5. Low Stock Threshold
        const thrTd = document.createElement("td");
        thrTd.textContent =
          typeof item.low_stock_threshold === "number"
            ? item.low_stock_threshold.toLocaleString()
            : "—";

        // 6. Stock Status
        const statusTd = document.createElement("td");
        const statusText = item.status || "In Stock";
        const statusSlug = statusText.toLowerCase().replace(/\s+/g, "-");
        const statusBadge = document.createElement("span");
        statusBadge.className = "stock-badge stock-" + statusSlug;
        statusBadge.textContent = statusText;
        statusTd.appendChild(statusBadge);

        tr.appendChild(whTd);
        tr.appendChild(itemTd);
        tr.appendChild(qtyTd);
        tr.appendChild(unitTd);
        tr.appendChild(thrTd);
        tr.appendChild(statusTd);
        inventoryTableBody.appendChild(tr);
      });
    }

    /**
     * Render all Inventory KPI cards, warehouse cards, dropdowns, and table from /api/inventory.
     * @param {object} payload - Response from GET /api/inventory.
     */
    function applyInventoryPayload(payload) {
      if (
        !payload ||
        !payload.summary ||
        !Array.isArray(payload.warehouses) ||
        !Array.isArray(payload.items)
      ) {
        throw new Error("Unexpected response format from /api/inventory.");
      }

      latestInventoryPayload = payload;
      const summary = payload.summary;

      if (invKpiWarehouses) {
        invKpiWarehouses.textContent = String(summary.total_warehouses ?? 0);
      }
      if (invKpiItems) {
        invKpiItems.textContent = String(summary.total_supply_items ?? 0);
      }
      if (invKpiUnits) {
        const units = Number(summary.total_available_units ?? 0);
        invKpiUnits.textContent = units.toLocaleString();
      }
      if (invKpiLowStock) {
        invKpiLowStock.textContent = String(summary.low_stock_alerts ?? 0);
      }

      populateWarehouseDropdowns(payload.warehouses);
      renderWarehouseCards(payload.warehouses);
      renderInventoryTableFromPayload(payload);
    }

    /**
     * Fetch warehouse inventory from GET /api/inventory using a relative URL.
     * @returns {Promise<object>} Parsed inventory JSON.
     */
    async function fetchInventoryApi() {
      const response = await fetch("/api/inventory", { cache: "no-store" });
      if (!response.ok) {
        throw new Error("Failed to fetch /api/inventory (HTTP " + response.status + ").");
      }
      return response.json();
    }

    /**
     * Load or refresh Inventory Management page from backend.
     * @param {{loadingMessage?: string, successMessage?: string}} [options]
     */
    async function loadInventoryFromBackend(options) {
      const opts = options || {};
      if (refreshInventoryButton) {
        refreshInventoryButton.disabled = true;
      }

      if (opts.loadingMessage) {
        showInventoryFeedback(opts.loadingMessage, "loading");
      }

      try {
        const payload = await fetchInventoryApi();
        applyInventoryPayload(payload);

        if (opts.successMessage) {
          showInventoryFeedback(opts.successMessage, "success");
        } else {
          hideInventoryFeedback();
        }
      } catch (error) {
        latestInventoryPayload = null;
        const detail = error && error.message ? error.message : "Network error.";
        renderInventoryError(
          "Could not load inventory data from backend (" + detail + ")."
        );
      } finally {
        if (refreshInventoryButton) {
          refreshInventoryButton.disabled = false;
        }
      }
    }

    /**
     * Show or hide inline validation error inside the Restock modal form.
     * @param {string | null} message - Error text or null to clear.
     */
    function setRestockFormError(message) {
      if (!restockFormFeedback) {
        return;
      }
      if (!message) {
        restockFormFeedback.hidden = true;
        restockFormFeedback.textContent = "";
        return;
      }
      restockFormFeedback.textContent = message;
      restockFormFeedback.hidden = false;
    }

    /**
     * Open the Restock Stock modal dialog.
     */
    function openRestockModal() {
      if (!restockModal) {
        return;
      }
      setRestockFormError(null);
      restockModal.hidden = false;
      if (restockWarehouseSelect) {
        restockWarehouseSelect.focus();
      }
    }

    /**
     * Close the Restock Stock modal dialog.
     */
    function closeRestockModal() {
      if (!restockModal) {
        return;
      }
      restockModal.hidden = true;
      setRestockFormError(null);
    }

    /**
     * Validate and submit a warehouse restock request to POST /api/inventory/restock.
     * Refreshes Inventory, Requests availability, and Dashboard KPIs/Activity Log.
     * @param {SubmitEvent} event - Form submit event.
     */
    async function handleRestockSubmit(event) {
      event.preventDefault();
      setRestockFormError(null);

      const warehouseId = restockWarehouseSelect ? restockWarehouseSelect.value.trim() : "";
      const itemName = restockItemInput ? restockItemInput.value.trim() : "";
      const rawQty = restockQuantityInput ? restockQuantityInput.value.trim() : "";
      const parsedQty = Number(rawQty);
      const unitValue = restockUnitInput ? restockUnitInput.value.trim() : "";

      if (!warehouseId) {
        setRestockFormError("Please select a warehouse.");
        if (restockWarehouseSelect) restockWarehouseSelect.focus();
        return;
      }

      if (!itemName) {
        setRestockFormError("Please enter the supply or item name.");
        if (restockItemInput) restockItemInput.focus();
        return;
      }

      if (
        !rawQty ||
        !Number.isInteger(parsedQty) ||
        parsedQty <= 0 ||
        parsedQty > 1000000
      ) {
        setRestockFormError("Quantity to add must be a positive whole number between 1 and 1,000,000.");
        if (restockQuantityInput) restockQuantityInput.focus();
        return;
      }

      if (!unitValue) {
        setRestockFormError("Please enter a unit (for example: packs, kits, units).");
        if (restockUnitInput) restockUnitInput.focus();
        return;
      }

      if (submitRestockButton) {
        submitRestockButton.disabled = true;
        submitRestockButton.textContent = "Restocking...";
      }

      try {
        const response = await fetch("/api/inventory/restock", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json"
          },
          body: JSON.stringify({
            warehouse_id: warehouseId,
            item_name: itemName,
            quantity: parsedQty,
            unit: unitValue
          })
        });

        if (!response.ok) {
          const errDetail = await extractApiErrorMessage(response);
          throw new Error(errDetail);
        }

        const result = await response.json();

        // Reload both Inventory and unified State so Inventory, Requests availability, and Dashboard stay synced
        const [freshInventory, freshState] = await Promise.all([
          fetchInventoryApi(),
          fetchApiState()
        ]);
        applyInventoryPayload(freshInventory);
        applyBackendState(freshState);

        if (restockForm) {
          restockForm.reset();
        }
        closeRestockModal();

        showInventoryFeedback(
          result && result.message
            ? result.message
            : "Stock restocked and synced with backend.",
          "success"
        );
      } catch (error) {
        const detail = error && error.message ? error.message : "Network error.";
        setRestockFormError("Could not restock supply: " + detail);
      } finally {
        if (submitRestockButton) {
          submitRestockButton.disabled = false;
          submitRestockButton.textContent = "Confirm Restock";
        }
      }
    }

    // Wire up Inventory Management search, filters, refresh, and Restock modal
    if (inventorySearchInput) {
      inventorySearchInput.addEventListener("input", function () {
        if (latestInventoryPayload) {
          renderInventoryTableFromPayload(latestInventoryPayload);
        }
      });
    }

    if (inventoryFilterWarehouse) {
      inventoryFilterWarehouse.addEventListener("change", function () {
        if (latestInventoryPayload) {
          renderInventoryTableFromPayload(latestInventoryPayload);
        }
      });
    }

    if (inventoryFilterStatus) {
      inventoryFilterStatus.addEventListener("change", function () {
        if (latestInventoryPayload) {
          renderInventoryTableFromPayload(latestInventoryPayload);
        }
      });
    }

    if (refreshInventoryButton) {
      refreshInventoryButton.addEventListener("click", function () {
        loadInventoryFromBackend({
          loadingMessage: "Refreshing warehouse inventory from backend...",
          successMessage: "Warehouse inventory refreshed from backend."
        });
      });
    }

    if (openRestockModalButton) {
      openRestockModalButton.addEventListener("click", function () {
        openRestockModal();
      });
    }

    if (closeRestockModalButton) {
      closeRestockModalButton.addEventListener("click", function () {
        closeRestockModal();
      });
    }

    if (cancelRestockModalButton) {
      cancelRestockModalButton.addEventListener("click", function () {
        closeRestockModal();
      });
    }

    if (restockModal) {
      restockModal.addEventListener("click", function (event) {
        if (event.target === restockModal) {
          closeRestockModal();
        }
      });
    }

    if (restockForm) {
      restockForm.addEventListener("submit", handleRestockSubmit);
    }

    // ========================================================================
    // Vehicles & Dispatch Management Module + Full Activity Log
    // ========================================================================

    function showVehiclesFeedback(message, variant) {
      if (!vehiclesFeedback) {
        return;
      }
      const mode = variant || "success";
      vehiclesFeedback.classList.toggle("is-loading", mode === "loading");
      vehiclesFeedback.classList.toggle("is-error", mode === "error");
      vehiclesFeedback.textContent = message;
      vehiclesFeedback.hidden = false;
    }

    function hideVehiclesFeedback() {
      if (!vehiclesFeedback) {
        return;
      }
      vehiclesFeedback.hidden = true;
      vehiclesFeedback.classList.remove("is-loading", "is-error");
      vehiclesFeedback.textContent = "";
    }

    function renderSimpleTableState(tbody, colSpan, message, isError) {
      if (!tbody) {
        return;
      }
      tbody.innerHTML = "";
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = colSpan;
      td.className = isError ? "table-state-cell is-error" : "table-state-cell";
      td.textContent = message;
      tr.appendChild(td);
      tbody.appendChild(tr);
    }

    function renderVehiclesError(message) {
      if (fleetKpiTotal) fleetKpiTotal.textContent = "—";
      if (fleetKpiAvailable) fleetKpiAvailable.textContent = "—";
      if (fleetKpiActive) fleetKpiActive.textContent = "—";
      if (fleetKpiCompleted) fleetKpiCompleted.textContent = "—";
      if (vehiclesCountSummary) vehiclesCountSummary.textContent = "Data unavailable";
      if (dispatchesCountSummary) dispatchesCountSummary.textContent = "Data unavailable";

      renderSimpleTableState(vehiclesTableBody, 7, "Unable to load vehicle fleet from backend.", true);
      renderSimpleTableState(dispatchesTableBody, 7, "Unable to load dispatches from backend.", true);
      showVehiclesFeedback(message, "error");
    }

    let latestActivityPayload = null;

    function showActivityFeedback(message, variant) {
      if (!activityFeedback) {
        return;
      }
      const mode = variant || "success";
      activityFeedback.classList.toggle("is-loading", mode === "loading");
      activityFeedback.classList.toggle("is-error", mode === "error");
      activityFeedback.textContent = message;
      activityFeedback.hidden = false;
    }

    function hideActivityFeedback() {
      if (!activityFeedback) {
        return;
      }
      activityFeedback.hidden = true;
      activityFeedback.classList.remove("is-loading", "is-error");
      activityFeedback.textContent = "";
    }

    function renderActivityError(message) {
      if (actKpiTotal) actKpiTotal.textContent = "—";
      if (actKpiSuccess) actKpiSuccess.textContent = "—";
      if (actKpiWarning) actKpiWarning.textContent = "—";
      if (actKpiFailed) actKpiFailed.textContent = "—";
      if (activityCountSummary) activityCountSummary.textContent = "Data unavailable";

      renderSimpleTableState(activityTableBody, 7, "Unable to load operational audit trail from /api/activity.", true);
      showActivityFeedback(message, "error");
    }

    function populateActivityAgentFilter(agents) {
      if (!activityFilterAgent) {
        return;
      }
      const prev = activityFilterAgent.value || "ALL";
      activityFilterAgent.innerHTML = "";
      const allOpt = document.createElement("option");
      allOpt.value = "ALL";
      allOpt.textContent = "All Agents";
      activityFilterAgent.appendChild(allOpt);

      agents.forEach(function (agentName) {
        const opt = document.createElement("option");
        opt.value = agentName;
        opt.textContent = agentName;
        activityFilterAgent.appendChild(opt);
      });

      const hasPrev = Array.from(activityFilterAgent.options).some(function (o) {
        return o.value === prev;
      });
      activityFilterAgent.value = hasPrev ? prev : "ALL";
    }

    function renderActivityAuditTableFromPayload(payload) {
      if (!activityTableBody) {
        return;
      }
      if (!payload || !Array.isArray(payload.events)) {
        renderActivityError("Activity events could not be loaded from backend.");
        return;
      }

      const allEvents = payload.events;
      const searchQuery = activitySearchInput ? activitySearchInput.value.trim().toLowerCase() : "";
      const agentFilter = activityFilterAgent ? activityFilterAgent.value : "ALL";
      const typeFilter = activityFilterType ? activityFilterType.value : "ALL";
      const statusFilter = activityFilterStatus ? activityFilterStatus.value : "ALL";

      const filtered = allEvents.filter(function (ev) {
        if (agentFilter !== "ALL" && ev.agent !== agentFilter) {
          return false;
        }
        if (typeFilter !== "ALL" && ev.event_type !== typeFilter) {
          return false;
        }
        if (statusFilter !== "ALL" && ev.status !== statusFilter) {
          return false;
        }
        if (!searchQuery) {
          return true;
        }
        const haystack = [
          ev.action,
          ev.agent,
          ev.actor_type,
          ev.event_type,
          ev.message,
          ev.request_id,
          ev.vehicle_id,
          ev.dispatch_id,
          ev.warehouse_id
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        return haystack.includes(searchQuery);
      });

      if (activityCountSummary) {
        activityCountSummary.textContent =
          "Showing " + filtered.length + " of " + allEvents.length + " events";
      }

      if (!allEvents.length) {
        renderSimpleTableState(activityTableBody, 7, "No audit trail events recorded in the backend.", false);
        return;
      }

      if (!filtered.length) {
        renderSimpleTableState(activityTableBody, 7, "No audit events match your current search or filters.", false);
        return;
      }

      activityTableBody.innerHTML = "";
      filtered.forEach(function (ev) {
        const tr = document.createElement("tr");

        // 1. Timestamp (ISO 8601)
        const timeTd = document.createElement("td");
        timeTd.className = "audit-timestamp";
        timeTd.textContent = ev.timestamp || "—";

        // 2. Agent / Actor
        const agentTd = document.createElement("td");
        const agentWrap = document.createElement("div");
        agentWrap.className = "table-camp-cell";
        const agentNameSpan = document.createElement("span");
        agentNameSpan.className = "table-camp-id";
        agentNameSpan.textContent = ev.agent || "System Agent";
        const actorTypeText = ev.actor_type || "Automated Agent";
        const actorBadge = document.createElement("span");
        actorBadge.className =
          actorTypeText.toLowerCase().includes("operator")
            ? "actor-badge actor-operator"
            : "actor-badge actor-automated";
        actorBadge.textContent = actorTypeText;
        agentWrap.appendChild(agentNameSpan);
        agentWrap.appendChild(actorBadge);
        agentTd.appendChild(agentWrap);

        // 3. Action & Event Type
        const actionTd = document.createElement("td");
        const actionWrap = document.createElement("div");
        actionWrap.className = "table-camp-cell";
        const actionTitle = document.createElement("span");
        actionTitle.className = "table-camp-id";
        actionTitle.textContent = ev.action || "Event";
        const typeTag = document.createElement("span");
        typeTag.className = "event-type-tag";
        typeTag.textContent = ev.event_type || "System";
        actionWrap.appendChild(actionTitle);
        actionWrap.appendChild(typeTag);
        actionTd.appendChild(actionWrap);

        // 4. Description
        const descTd = document.createElement("td");
        descTd.className = "audit-desc-cell";
        descTd.textContent = ev.message || "—";

        // 5. Related Request
        const reqTd = document.createElement("td");
        reqTd.className = "table-id";
        reqTd.textContent = ev.request_id || "—";

        // 6. Related Vehicle
        const vehTd = document.createElement("td");
        vehTd.className = "table-id";
        vehTd.textContent = ev.vehicle_id || "—";

        // 7. Status
        const stTd = document.createElement("td");
        const stText = ev.status || "Success";
        const stSlug = stText.toLowerCase();
        const stBadge = document.createElement("span");
        stBadge.className = "audit-status-badge audit-status-" + stSlug;
        stBadge.textContent = stText;
        stTd.appendChild(stBadge);

        tr.appendChild(timeTd);
        tr.appendChild(agentTd);
        tr.appendChild(actionTd);
        tr.appendChild(descTd);
        tr.appendChild(reqTd);
        tr.appendChild(vehTd);
        tr.appendChild(stTd);
        activityTableBody.appendChild(tr);
      });
    }

    function applyActivityPayload(payload) {
      if (!payload || !Array.isArray(payload.events)) {
        throw new Error("Unexpected response format from /api/activity.");
      }
      latestActivityPayload = payload;
      const summary = payload.summary || {
        total: payload.events.length,
        success: payload.events.filter(function (e) { return (e.status || "Success") === "Success"; }).length,
        warning: payload.events.filter(function (e) { return e.status === "Warning"; }).length,
        failed: payload.events.filter(function (e) { return e.status === "Failed"; }).length
      };

      if (actKpiTotal) actKpiTotal.textContent = String(summary.total ?? payload.events.length);
      if (actKpiSuccess) actKpiSuccess.textContent = String(summary.success ?? 0);
      if (actKpiWarning) actKpiWarning.textContent = String(summary.warning ?? 0);
      if (actKpiFailed) actKpiFailed.textContent = String(summary.failed ?? 0);

      const agents =
        payload.filters && Array.isArray(payload.filters.agents)
          ? payload.filters.agents
          : Array.from(new Set(payload.events.map(function (e) { return e.agent; }).filter(Boolean))).sort();
      populateActivityAgentFilter(agents);
      renderActivityAuditTableFromPayload(payload);
    }

    function renderFullActivityLog(activityLog) {
      if (!Array.isArray(activityLog)) {
        return;
      }
      const newestFirst = activityLog.slice().reverse();
      applyActivityPayload({
        events: newestFirst,
        summary: {
          total: newestFirst.length,
          success: newestFirst.filter(function (e) { return (e.status || "Success") === "Success"; }).length,
          warning: newestFirst.filter(function (e) { return e.status === "Warning"; }).length,
          failed: newestFirst.filter(function (e) { return e.status === "Failed"; }).length
        }
      });
    }

    async function fetchActivityApi() {
      const response = await fetch("/api/activity", { cache: "no-store" });
      if (!response.ok) {
        throw new Error("Failed to fetch /api/activity (HTTP " + response.status + ").");
      }
      return response.json();
    }

    async function loadActivityFromBackend(options) {
      const opts = options || {};
      if (refreshActivityLogButton) {
        refreshActivityLogButton.disabled = true;
      }

      if (opts.loadingMessage) {
        showActivityFeedback(opts.loadingMessage, "loading");
      }

      try {
        const payload = await fetchActivityApi();
        applyActivityPayload(payload);

        // Keep Dashboard Recent Agent Activity synchronized with /api/activity
        const chronological = payload.events.slice().reverse();
        renderAgentActivity(chronological);
        if (latestBackendState) {
          latestBackendState.activity_log = chronological;
        }

        if (opts.successMessage) {
          showActivityFeedback(opts.successMessage, "success");
        } else {
          hideActivityFeedback();
        }
      } catch (error) {
        latestActivityPayload = null;
        const detail = error && error.message ? error.message : "Network error.";
        renderActivityError("Could not load operational audit trail (" + detail + ").");
      } finally {
        if (refreshActivityLogButton) {
          refreshActivityLogButton.disabled = false;
        }
      }
    }

    function renderVehiclesTableFromState(state) {
      if (!vehiclesTableBody) {
        return;
      }
      const allVehicles = Array.isArray(state.vehicles) ? state.vehicles : [];
      const searchQuery = vehiclesSearchInput ? vehiclesSearchInput.value.trim().toLowerCase() : "";
      const statusFilter = vehiclesFilterStatus ? vehiclesFilterStatus.value : "ALL";

      const filtered = allVehicles.filter(function (v) {
        if (statusFilter !== "ALL" && v.status !== statusFilter) {
          return false;
        }
        if (!searchQuery) {
          return true;
        }
        const haystack = [
          v.vehicle_id,
          v.vehicle_type,
          v.location_name,
          v.assigned_request_id,
          v.status
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        return haystack.includes(searchQuery);
      });

      if (vehiclesCountSummary) {
        vehiclesCountSummary.textContent =
          "Showing " + filtered.length + " of " + allVehicles.length + " vehicles";
      }

      if (!allVehicles.length) {
        renderSimpleTableState(vehiclesTableBody, 7, "No vehicles registered in backend.", false);
        return;
      }

      if (!filtered.length) {
        renderSimpleTableState(vehiclesTableBody, 7, "No vehicles match your search or filter.", false);
        return;
      }

      vehiclesTableBody.innerHTML = "";
      filtered.forEach(function (v) {
        const tr = document.createElement("tr");

        const idTd = document.createElement("td");
        idTd.className = "table-id";
        idTd.textContent = v.vehicle_id || "—";

        const typeTd = document.createElement("td");
        typeTd.textContent = v.vehicle_type || "—";

        const capTd = document.createElement("td");
        capTd.textContent = v.capacity || (v.capacity_kg ? v.capacity_kg.toLocaleString() + " units" : "—");

        const locTd = document.createElement("td");
        const locWrap = document.createElement("div");
        locWrap.className = "table-camp-cell";
        const locName = document.createElement("span");
        locName.className = "table-camp-id";
        locName.textContent = v.location_name || "—";
        locWrap.appendChild(locName);
        if (typeof v.latitude === "number" && typeof v.longitude === "number") {
          const coordSpan = document.createElement("span");
          coordSpan.className = "table-camp-location";
          coordSpan.textContent =
            v.latitude.toFixed(4) + ", " + v.longitude.toFixed(4);
          locWrap.appendChild(coordSpan);
        }
        locTd.appendChild(locWrap);

        const reqTd = document.createElement("td");
        reqTd.textContent = v.assigned_request_id
          ? v.assigned_request_id + (v.assigned_dispatch_id ? " (" + v.assigned_dispatch_id + ")" : "")
          : "Unassigned";

        const statusTd = document.createElement("td");
        const st = v.status || "Available";
        const stSlug = st.toLowerCase().replace(/\s+/g, "-");
        const stBadge = document.createElement("span");
        stBadge.className = "vehicle-status-badge vs-" + stSlug;
        stBadge.textContent = st;
        statusTd.appendChild(stBadge);

        const trackTd = document.createElement("td");
        const gpsBadge = document.createElement("span");
        gpsBadge.className = "gps-pill";
        gpsBadge.textContent = v.tracking_mode || "SIMULATED GPS";
        trackTd.appendChild(gpsBadge);

        tr.appendChild(idTd);
        tr.appendChild(typeTd);
        tr.appendChild(capTd);
        tr.appendChild(locTd);
        tr.appendChild(reqTd);
        tr.appendChild(statusTd);
        tr.appendChild(trackTd);
        vehiclesTableBody.appendChild(tr);
      });
    }

    function renderDispatchesTableFromState(state) {
      if (!dispatchesTableBody) {
        return;
      }
      const allDispatches = Array.isArray(state.dispatches) ? state.dispatches : [];
      const searchQuery = dispatchesSearchInput ? dispatchesSearchInput.value.trim().toLowerCase() : "";
      const statusFilter = dispatchesFilterStatus ? dispatchesFilterStatus.value : "ALL";

      const filtered = allDispatches.filter(function (d) {
        if (statusFilter !== "ALL" && d.status !== statusFilter) {
          return false;
        }
        if (!searchQuery) {
          return true;
        }
        const haystack = [
          d.dispatch_id,
          d.request_id,
          d.camp_id,
          d.camp_location,
          d.warehouse_id,
          d.vehicle_id,
          d.supply_type,
          d.status
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        return haystack.includes(searchQuery);
      });

      if (dispatchesCountSummary) {
        dispatchesCountSummary.textContent =
          "Showing " + filtered.length + " of " + allDispatches.length + " dispatches";
      }

      if (!allDispatches.length) {
        renderSimpleTableState(
          dispatchesTableBody,
          7,
          "No relief dispatches created yet. Click \"Dispatch Relief\" to assign a pending request.",
          false
        );
        return;
      }

      if (!filtered.length) {
        renderSimpleTableState(dispatchesTableBody, 7, "No dispatches match your search or filter.", false);
        return;
      }

      dispatchesTableBody.innerHTML = "";
      filtered
        .slice()
        .reverse()
        .forEach(function (d) {
          const tr = document.createElement("tr");

          // 1. Dispatch ID
          const idTd = document.createElement("td");
          idTd.className = "table-id";
          idTd.textContent = d.dispatch_id || "—";

          // 2. Request & Camp
          const reqTd = document.createElement("td");
          const reqWrap = document.createElement("div");
          reqWrap.className = "table-camp-cell";
          const reqTop = document.createElement("span");
          reqTop.className = "table-camp-id";
          reqTop.textContent = (d.request_id || "—") + " → " + (d.camp_id || "—");
          reqWrap.appendChild(reqTop);
          if (d.camp_location) {
            const locSub = document.createElement("span");
            locSub.className = "table-camp-location";
            locSub.textContent = d.camp_location;
            reqWrap.appendChild(locSub);
          }
          reqTd.appendChild(reqWrap);

          // 3. Supplies & Qty
          const supTd = document.createElement("td");
          supTd.textContent = (d.supply_type || "Supplies") + " (" + Number(d.quantity || 0).toLocaleString() + " units)";

          // 4. Warehouse & Vehicle
          const resTd = document.createElement("td");
          const resWrap = document.createElement("div");
          resWrap.className = "table-camp-cell";
          const vehSpan = document.createElement("span");
          vehSpan.className = "table-camp-id";
          vehSpan.textContent = d.vehicle_id || "—";
          const whSpan = document.createElement("span");
          whSpan.className = "table-camp-location";
          whSpan.textContent = "From " + (d.warehouse_id || "—");
          resWrap.appendChild(vehSpan);
          resWrap.appendChild(whSpan);
          resTd.appendChild(resWrap);

          // 5. Safe Route
          const routeTd = document.createElement("td");
          const routeWrap = document.createElement("div");
          routeWrap.className = "route-meta";
          const routeBadge = document.createElement("span");
          routeBadge.className = d.flood_avoidance_applied
            ? "route-badge route-badge-bypass"
            : "route-badge route-badge-direct";
          routeBadge.textContent = d.flood_avoidance_applied
            ? "Flood Bypass"
            : "Direct Safe";
          const routeSub = document.createElement("span");
          routeSub.className = "route-subtext";
          routeSub.textContent =
            (d.distance_km ? d.distance_km + " km • " : "") +
            "Step " + (d.route_step_index ?? 0) + "/" + (d.total_steps ?? 5);
          routeWrap.appendChild(routeBadge);
          routeWrap.appendChild(routeSub);
          routeTd.appendChild(routeWrap);

          // 6. Delivery Status
          const stTd = document.createElement("td");
          const dsText = d.status || "Pending";
          const dsSlug = dsText.toLowerCase().replace(/\s+/g, "-");
          const dsBadge = document.createElement("span");
          dsBadge.className = "dispatch-status-badge ds-" + dsSlug;
          dsBadge.textContent = dsText;
          stTd.appendChild(dsBadge);

          // 7. Workflow Action
          const actTd = document.createElement("td");
          const nextMap = {
            Pending: { status: "Dispatched", label: "Mark Dispatched", cls: "btn btn-secondary btn-sm" },
            Dispatched: { status: "In Transit", label: "Start Transit", cls: "btn btn-primary btn-sm" },
            "In Transit": { status: "Delivered", label: "Mark Delivered", cls: "btn btn-primary btn-sm" }
          };
          const transition = nextMap[dsText];
          if (transition) {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = transition.cls;
            btn.textContent = transition.label;
            btn.setAttribute("data-dispatch-id", d.dispatch_id);
            btn.setAttribute("data-next-status", transition.status);
            btn.addEventListener("click", function () {
              handleDispatchStatusTransition(d.dispatch_id, transition.status, btn);
            });
            actTd.appendChild(btn);
          } else {
            const doneSpan = document.createElement("span");
            doneSpan.className = "table-time";
            doneSpan.textContent = "Fulfilled";
            actTd.appendChild(doneSpan);
          }

          tr.appendChild(idTd);
          tr.appendChild(reqTd);
          tr.appendChild(supTd);
          tr.appendChild(resTd);
          tr.appendChild(routeTd);
          tr.appendChild(stTd);
          tr.appendChild(actTd);
          dispatchesTableBody.appendChild(tr);
        });
    }

    function updateDispatchReadinessPreview() {
      if (!dispatchPreviewDetails) {
        return;
      }
      if (!latestBackendState) {
        dispatchPreviewDetails.textContent = "Loading backend readiness checks...";
        return;
      }

      const reqId = dispatchRequestSelect ? dispatchRequestSelect.value : "";
      const whId = dispatchWarehouseSelect ? dispatchWarehouseSelect.value : "";
      const vehId = dispatchVehicleSelect ? dispatchVehicleSelect.value : "";
      const qtyVal = dispatchQuantityInput ? Number(dispatchQuantityInput.value) : 0;

      const req = (latestBackendState.requests || []).find(function (r) { return r.request_id === reqId; });
      const wh = (latestBackendState.warehouses || []).find(function (w) { return w.warehouse_id === whId; });
      const veh = (latestBackendState.vehicles || []).find(function (v) { return v.vehicle_id === vehId; });

      if (!req && !wh && !veh) {
        dispatchPreviewDetails.textContent =
          "Select a pending request, warehouse, and vehicle to verify priority, stock availability, and vehicle capacity.";
        return;
      }

      const rows = [];
      if (req) {
        const reqAvail = req.availability || { status: "Unknown", matching_warehouses: [] };
        rows.push(
          '<div class="dispatch-preview-row"><span><strong>Request:</strong> ' +
            req.request_id +
            " (" +
            req.camp_id +
            ")</span><span><strong>Priority:</strong> " +
            req.priority +
            " | Need: " +
            req.quantity +
            " " +
            req.supply_type +
            "</span></div>"
        );
        rows.push(
          '<div class="dispatch-preview-row"><span><strong>Matching Warehouses:</strong> ' +
            ((reqAvail.matching_warehouses && reqAvail.matching_warehouses.length)
              ? reqAvail.matching_warehouses.join(", ")
              : "None matched") +
            "</span><span><strong>Availability:</strong> " +
            reqAvail.status +
            "</span></div>"
        );
      }
      if (wh) {
        const isMatchedWh =
          req &&
          req.availability &&
          Array.isArray(req.availability.matching_warehouses) &&
          req.availability.matching_warehouses.includes(wh.warehouse_id);
        const whClass = req ? (isMatchedWh ? "dispatch-preview-ok" : "dispatch-preview-warn") : "";
        rows.push(
          '<div class="dispatch-preview-row"><span><strong>Warehouse:</strong> ' +
            wh.warehouse_id +
            " (" +
            (wh.warehouse_name || wh.location_name) +
            ')</span><span class="' +
            whClass +
            '">' +
            (wh.stock_summary || "Operational") +
            "</span></div>"
        );
      }
      if (veh) {
        const capNum = Number(veh.capacity_kg || 0);
        const isAvail = veh.status === "Available";
        const capOk = !qtyVal || qtyVal <= capNum;
        const vehStatusClass = isAvail && capOk ? "dispatch-preview-ok" : "dispatch-preview-warn";
        const noteText = !isAvail
          ? "Status: " + veh.status + " (Unavailable)"
          : capOk
            ? "Available • Capacity " + capNum.toLocaleString() + " units"
            : "Capacity exceeded (" + qtyVal + " > " + capNum + ")";
        rows.push(
          '<div class="dispatch-preview-row"><span><strong>Vehicle:</strong> ' +
            veh.vehicle_id +
            " (" +
            veh.vehicle_type +
            ')</span><span class="' +
            vehStatusClass +
            '">' +
            noteText +
            "</span></div>"
        );
      }
      dispatchPreviewDetails.innerHTML = rows.join("");
    }

    function populateDispatchModalOptions(state) {
      if (!state) {
        return;
      }
      const requests = Array.isArray(state.requests) ? state.requests : [];
      const warehouses = Array.isArray(state.warehouses) ? state.warehouses : [];
      const vehicles = Array.isArray(state.vehicles) ? state.vehicles : [];
      const dispatches = Array.isArray(state.dispatches) ? state.dispatches : [];

      const activeRequestIds = new Set(
        dispatches.map(function (d) { return d.request_id; })
      );
      const pendingRequests = requests.filter(function (r) {
        return r.status === "Pending" && !activeRequestIds.has(r.request_id);
      });

      if (dispatchRequestSelect) {
        const prevReq = dispatchRequestSelect.value;
        dispatchRequestSelect.innerHTML = "";
        const defOpt = document.createElement("option");
        defOpt.value = "";
        defOpt.textContent = pendingRequests.length
          ? "Select a pending relief request..."
          : "No pending requests available";
        dispatchRequestSelect.appendChild(defOpt);

        pendingRequests.forEach(function (r) {
          const opt = document.createElement("option");
          opt.value = r.request_id;
          opt.textContent =
            r.request_id +
            " — " +
            r.camp_id +
            " | " +
            r.supply_type +
            " (" +
            r.quantity +
            " units) [" +
            r.priority +
            "]";
          dispatchRequestSelect.appendChild(opt);
        });

        const hasPrev = pendingRequests.some(function (r) { return r.request_id === prevReq; });
        if (hasPrev) {
          dispatchRequestSelect.value = prevReq;
        }
      }

      if (dispatchWarehouseSelect) {
        const prevWh = dispatchWarehouseSelect.value;
        dispatchWarehouseSelect.innerHTML = "";
        const defWh = document.createElement("option");
        defWh.value = "";
        defWh.textContent = "Select a source warehouse...";
        dispatchWarehouseSelect.appendChild(defWh);

        warehouses.forEach(function (w) {
          const opt = document.createElement("option");
          opt.value = w.warehouse_id;
          opt.textContent =
            w.warehouse_id +
            " — " +
            (w.warehouse_name || w.location_name) +
            " (" +
            Number(w.total_units || 0).toLocaleString() +
            " units)";
          dispatchWarehouseSelect.appendChild(opt);
        });

        if (warehouses.some(function (w) { return w.warehouse_id === prevWh; })) {
          dispatchWarehouseSelect.value = prevWh;
        }
      }

      if (dispatchVehicleSelect) {
        const prevVeh = dispatchVehicleSelect.value;
        dispatchVehicleSelect.innerHTML = "";
        const defVeh = document.createElement("option");
        defVeh.value = "";
        defVeh.textContent = "Select a vehicle...";
        dispatchVehicleSelect.appendChild(defVeh);

        vehicles.forEach(function (v) {
          const opt = document.createElement("option");
          opt.value = v.vehicle_id;
          opt.textContent =
            v.vehicle_id +
            " — " +
            v.vehicle_type +
            " (Cap: " +
            Number(v.capacity_kg || 0).toLocaleString() +
            " units | " +
            v.status +
            ")";
          dispatchVehicleSelect.appendChild(opt);
        });

        if (vehicles.some(function (v) { return v.vehicle_id === prevVeh; })) {
          dispatchVehicleSelect.value = prevVeh;
        }
      }

      updateDispatchReadinessPreview();
    }

    function renderFleetFromState(state) {
      if (!state || !state.summary || !Array.isArray(state.vehicles)) {
        return;
      }
      const summary = state.summary;
      if (fleetKpiTotal) fleetKpiTotal.textContent = String(summary.total_vehicles ?? state.vehicles.length);
      if (fleetKpiAvailable) fleetKpiAvailable.textContent = String(summary.available_vehicles ?? 0);
      if (fleetKpiActive) fleetKpiActive.textContent = String(summary.vehicles_on_delivery ?? 0);
      if (fleetKpiCompleted) fleetKpiCompleted.textContent = String(summary.completed_deliveries ?? 0);

      renderVehiclesTableFromState(state);
      renderDispatchesTableFromState(state);
      populateDispatchModalOptions(state);
    }

    async function fetchVehiclesApi() {
      const response = await fetch("/api/vehicles", { cache: "no-store" });
      if (!response.ok) {
        throw new Error("Failed to fetch /api/vehicles (HTTP " + response.status + ").");
      }
      return response.json();
    }

    async function loadVehiclesFromBackend(options) {
      const opts = options || {};
      if (refreshVehiclesButton) refreshVehiclesButton.disabled = true;
      if (stepSimulationButton) stepSimulationButton.disabled = true;

      if (opts.loadingMessage) {
        showVehiclesFeedback(opts.loadingMessage, "loading");
      }

      try {
        const [state, vehiclesPayload] = await Promise.all([
          fetchApiState(),
          fetchVehiclesApi()
        ]);
        if (vehiclesPayload && Array.isArray(vehiclesPayload.vehicles)) {
          state.vehicles = vehiclesPayload.vehicles;
        }
        if (vehiclesPayload && Array.isArray(vehiclesPayload.dispatches)) {
          state.dispatches = vehiclesPayload.dispatches;
        }
        applyBackendState(state);
        if (opts.successMessage) {
          showVehiclesFeedback(opts.successMessage, "success");
        } else {
          hideVehiclesFeedback();
        }
      } catch (error) {
        const detail = error && error.message ? error.message : "Network error.";
        renderVehiclesError("Could not load fleet and dispatch data (" + detail + ").");
      } finally {
        if (refreshVehiclesButton) refreshVehiclesButton.disabled = false;
        if (stepSimulationButton) stepSimulationButton.disabled = false;
      }
    }

    function setDispatchFormError(message) {
      if (!dispatchFormFeedback) {
        return;
      }
      if (!message) {
        dispatchFormFeedback.hidden = true;
        dispatchFormFeedback.textContent = "";
        return;
      }
      dispatchFormFeedback.textContent = message;
      dispatchFormFeedback.hidden = false;
    }

    function openDispatchModal() {
      if (!dispatchModal) {
        return;
      }
      setDispatchFormError(null);
      if (latestBackendState) {
        populateDispatchModalOptions(latestBackendState);
      }
      dispatchModal.hidden = false;
      if (dispatchRequestSelect) {
        dispatchRequestSelect.focus();
      }
    }

    function closeDispatchModal() {
      if (!dispatchModal) {
        return;
      }
      dispatchModal.hidden = true;
      setDispatchFormError(null);
    }

    async function handleDispatchSubmit(event) {
      event.preventDefault();
      setDispatchFormError(null);

      const reqId = dispatchRequestSelect ? dispatchRequestSelect.value.trim() : "";
      const whId = dispatchWarehouseSelect ? dispatchWarehouseSelect.value.trim() : "";
      const vehId = dispatchVehicleSelect ? dispatchVehicleSelect.value.trim() : "";
      const rawQty = dispatchQuantityInput ? dispatchQuantityInput.value.trim() : "";
      const parsedQty = Number(rawQty);

      if (!reqId) {
        setDispatchFormError("Please select a pending relief request.");
        if (dispatchRequestSelect) dispatchRequestSelect.focus();
        return;
      }
      if (!whId) {
        setDispatchFormError("Please select a warehouse.");
        if (dispatchWarehouseSelect) dispatchWarehouseSelect.focus();
        return;
      }
      if (!vehId) {
        setDispatchFormError("Please select a vehicle.");
        if (dispatchVehicleSelect) dispatchVehicleSelect.focus();
        return;
      }
      if (!rawQty || !Number.isInteger(parsedQty) || parsedQty <= 0 || parsedQty > 100000) {
        setDispatchFormError("Dispatch quantity must be a positive whole number between 1 and 100,000.");
        if (dispatchQuantityInput) dispatchQuantityInput.focus();
        return;
      }

      if (latestBackendState) {
        const selectedReq = (latestBackendState.requests || []).find(function (r) {
          return r.request_id === reqId;
        });
        const selectedVehicle = (latestBackendState.vehicles || []).find(function (v) {
          return v.vehicle_id === vehId;
        });

        if (selectedReq && parsedQty > Number(selectedReq.quantity || 0)) {
          setDispatchFormError(
            "Dispatch quantity (" + parsedQty + ") cannot exceed requested quantity (" + selectedReq.quantity + ")."
          );
          if (dispatchQuantityInput) dispatchQuantityInput.focus();
          return;
        }
        if (selectedVehicle && selectedVehicle.status !== "Available") {
          setDispatchFormError(
            "Vehicle '" + selectedVehicle.vehicle_id + "' is currently '" + selectedVehicle.status + "' and is not Available for dispatch."
          );
          if (dispatchVehicleSelect) dispatchVehicleSelect.focus();
          return;
        }
        if (selectedVehicle && parsedQty > Number(selectedVehicle.capacity_kg || 0)) {
          setDispatchFormError(
            "Dispatch quantity (" + parsedQty + " units) exceeds " + selectedVehicle.vehicle_id + " capacity (" + selectedVehicle.capacity_kg + " units)."
          );
          if (dispatchQuantityInput) dispatchQuantityInput.focus();
          return;
        }
      }

      if (submitDispatchButton) {
        submitDispatchButton.disabled = true;
        submitDispatchButton.textContent = "Dispatching...";
      }

      try {
        const response = await fetch("/api/dispatch", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json"
          },
          body: JSON.stringify({
            request_id: reqId,
            warehouse_id: whId,
            vehicle_id: vehId,
            quantity: parsedQty
          })
        });

        if (!response.ok) {
          const errDetail = await extractApiErrorMessage(response);
          throw new Error(errDetail);
        }

        const result = await response.json();
        const freshState = await fetchApiState();
        applyBackendState(freshState);

        if (dispatchForm) {
          dispatchForm.reset();
        }
        closeDispatchModal();

        showVehiclesFeedback(
          result && result.message
            ? result.message
            : "Relief dispatch created and synchronized across Inventory, Fleet, and Map.",
          "success"
        );
      } catch (error) {
        const detail = error && error.message ? error.message : "Network error.";
        setDispatchFormError(detail);
      } finally {
        if (submitDispatchButton) {
          submitDispatchButton.disabled = false;
          submitDispatchButton.textContent = "Confirm Dispatch";
        }
      }
    }

    async function handleDispatchStatusTransition(dispatchId, nextStatus, buttonEl) {
      if (buttonEl) {
        buttonEl.disabled = true;
      }
      showVehiclesFeedback("Updating " + dispatchId + " status to " + nextStatus + "...", "loading");

      try {
        const response = await fetch(
          "/api/dispatches/" + encodeURIComponent(dispatchId) + "/status",
          {
            method: "PATCH",
            headers: {
              "Content-Type": "application/json",
              Accept: "application/json"
            },
            body: JSON.stringify({ status: nextStatus })
          }
        );

        if (!response.ok) {
          const errDetail = await extractApiErrorMessage(response);
          throw new Error(errDetail);
        }

        const result = await response.json();
        const freshState = await fetchApiState();
        applyBackendState(freshState);

        showVehiclesFeedback(
          result && result.message
            ? result.message
            : dispatchId + " updated to " + nextStatus + ".",
          "success"
        );
      } catch (error) {
        const detail = error && error.message ? error.message : "Network error.";
        showVehiclesFeedback("Status transition failed: " + detail, "error");
        if (buttonEl) {
          buttonEl.disabled = false;
        }
      }
    }

    async function triggerSimulateMovementStep() {
      if (stepSimulationButton) stepSimulationButton.disabled = true;
      if (mapStepButton) mapStepButton.disabled = true;

      try {
        const response = await fetch("/api/vehicles/simulate-step", {
          method: "POST",
          headers: { Accept: "application/json" }
        });
        if (!response.ok) {
          const errDetail = await extractApiErrorMessage(response);
          throw new Error(errDetail);
        }

        const result = await response.json();
        const freshState = await fetchApiState();
        applyBackendState(freshState);

        const msg =
          result && result.message
            ? result.message
            : "Simulated GPS step processed.";
        showVehiclesFeedback(msg, "success");
        if (mapStatusBanner && document.getElementById("page-live-map") && !document.getElementById("page-live-map").hidden) {
          showMapStatus("SIMULATED GPS: " + msg);
        }
      } catch (error) {
        const detail = error && error.message ? error.message : "Network error.";
        showVehiclesFeedback("Movement simulation failed: " + detail, "error");
      } finally {
        if (stepSimulationButton) stepSimulationButton.disabled = false;
        if (mapStepButton) mapStepButton.disabled = false;
      }
    }

    // Wire up Fleet & Dispatch filters, buttons, and modal events
    if (vehiclesSearchInput) {
      vehiclesSearchInput.addEventListener("input", function () {
        if (latestBackendState) renderVehiclesTableFromState(latestBackendState);
      });
    }
    if (vehiclesFilterStatus) {
      vehiclesFilterStatus.addEventListener("change", function () {
        if (latestBackendState) renderVehiclesTableFromState(latestBackendState);
      });
    }
    if (dispatchesSearchInput) {
      dispatchesSearchInput.addEventListener("input", function () {
        if (latestBackendState) renderDispatchesTableFromState(latestBackendState);
      });
    }
    if (dispatchesFilterStatus) {
      dispatchesFilterStatus.addEventListener("change", function () {
        if (latestBackendState) renderDispatchesTableFromState(latestBackendState);
      });
    }

    if (refreshVehiclesButton) {
      refreshVehiclesButton.addEventListener("click", function () {
        loadVehiclesFromBackend({
          loadingMessage: "Refreshing vehicle fleet & dispatches from backend...",
          successMessage: "Vehicle fleet and dispatches refreshed from backend."
        });
      });
    }

    if (stepSimulationButton) {
      stepSimulationButton.addEventListener("click", function () {
        triggerSimulateMovementStep();
      });
    }

    if (mapStepButton) {
      mapStepButton.addEventListener("click", function () {
        triggerSimulateMovementStep();
      });
    }

    if (refreshActivityLogButton) {
      refreshActivityLogButton.addEventListener("click", function () {
        loadActivityFromBackend({
          loadingMessage: "Refreshing operational audit trail from /api/activity...",
          successMessage: "Operational audit trail refreshed from backend."
        });
      });
    }

    if (activitySearchInput) {
      activitySearchInput.addEventListener("input", function () {
        if (latestActivityPayload) {
          renderActivityAuditTableFromPayload(latestActivityPayload);
        }
      });
    }
    if (activityFilterAgent) {
      activityFilterAgent.addEventListener("change", function () {
        if (latestActivityPayload) {
          renderActivityAuditTableFromPayload(latestActivityPayload);
        }
      });
    }
    if (activityFilterType) {
      activityFilterType.addEventListener("change", function () {
        if (latestActivityPayload) {
          renderActivityAuditTableFromPayload(latestActivityPayload);
        }
      });
    }
    if (activityFilterStatus) {
      activityFilterStatus.addEventListener("change", function () {
        if (latestActivityPayload) {
          renderActivityAuditTableFromPayload(latestActivityPayload);
        }
      });
    }

    if (openDispatchModalButton) {
      openDispatchModalButton.addEventListener("click", openDispatchModal);
    }
    if (closeDispatchModalButton) {
      closeDispatchModalButton.addEventListener("click", closeDispatchModal);
    }
    if (cancelDispatchModalButton) {
      cancelDispatchModalButton.addEventListener("click", closeDispatchModal);
    }
    if (dispatchModal) {
      dispatchModal.addEventListener("click", function (event) {
        if (event.target === dispatchModal) {
          closeDispatchModal();
        }
      });
    }

    if (dispatchRequestSelect) {
      dispatchRequestSelect.addEventListener("change", function () {
        if (latestBackendState && dispatchQuantityInput) {
          const selected = (latestBackendState.requests || []).find(function (r) {
            return r.request_id === dispatchRequestSelect.value;
          });
          if (selected) {
            dispatchQuantityInput.value = String(selected.quantity || "");
          }
        }
        updateDispatchReadinessPreview();
      });
    }
    if (dispatchWarehouseSelect) {
      dispatchWarehouseSelect.addEventListener("change", updateDispatchReadinessPreview);
    }
    if (dispatchVehicleSelect) {
      dispatchVehicleSelect.addEventListener("change", updateDispatchReadinessPreview);
    }
    if (dispatchQuantityInput) {
      dispatchQuantityInput.addEventListener("input", updateDispatchReadinessPreview);
    }
    if (dispatchForm) {
      dispatchForm.addEventListener("submit", handleDispatchSubmit);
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
        closeRequestModal();
        closeRestockModal();
        closeDispatchModal();
      }
    });

    if (openFullMapButton) {
      openFullMapButton.addEventListener("click", function () {
        showPage("live-map");
      });
    }

    window.addEventListener("resize", function () {
      const liveMapPage = document.getElementById("page-live-map");
      if (liveMapState.map && liveMapPage && !liveMapPage.hidden) {
        liveMapState.map.invalidateSize();
      }
      const dashPage = document.getElementById("page-dashboard");
      if (dashboardMapState.map && dashPage && !dashPage.hidden) {
        dashboardMapState.map.invalidateSize();
      }
    });

    // Ensure Dashboard is shown by default and load live backend state
    showPage("dashboard");
    loadDashboardFromBackend({
      loadingMessage: "Loading dashboard data from backend..."
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initApp);
  } else {
    initApp();
  }
})();
