(function () {
  try {
    if (document.getElementById("bkash-geo-pro-panel")) {
      document.getElementById("bkash-geo-pro-panel").style.display = "block";
      return;
    }

    let capturedToken = "";
    let capturedEmail = "";

    function handleCapturedAuth(authHeader, bodyStr) {
      if (authHeader && authHeader.includes("eyJ")) {
        const m = authHeader.match(/eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+/);
        if (m && m[0] !== capturedToken) {
          capturedToken = m[0];
          const inp = document.getElementById("bgp-token");
          if (inp) {
            inp.value = capturedToken;
            if (window.bgpAutoInit) window.bgpAutoInit();
          }
        }
      }
      if (bodyStr && typeof bodyStr === "string" && bodyStr.includes("@")) {
        const em = bodyStr.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/);
        if (em) capturedEmail = em[0];
      }
    }

    const origFetch = window.fetch;
    window.fetch = async function (...args) {
      try {
        const opts = args[1] || {};
        const h = opts.headers || {};
        const auth = h.authorization || h.Authorization || (h.get && h.get("authorization"));
        handleCapturedAuth(auth, opts.body);
      } catch (e) {}
      return origFetch.apply(this, args);
    };

    const origSetHeader = XMLHttpRequest.prototype.setRequestHeader;
    XMLHttpRequest.prototype.setRequestHeader = function (k, v) {
      try {
        if (k && k.toLowerCase() === "authorization") handleCapturedAuth(v, "");
      } catch (e) {}
      return origSetHeader.apply(this, arguments);
    };

    if (!window.XLSX) {
      const xlsxScript = document.createElement("script");
      xlsxScript.src = "https://" + "cdn.sheetjs" + ".com/xlsx-0.20.3/package/dist/xlsx.full.min.js";
      document.head.appendChild(xlsxScript);
    }
    const panel = document.createElement("div");
    panel.id = "bkash-geo-pro-panel";
    panel.style.cssText = "position:fixed;top:12px;right:12px;width:820px;max-width:95vw;max-height:94vh;overflow-y:auto;background:#170912;color:#f8e8f0;z-index:999999;padding:18px;border-radius:12px;box-shadow:0 12px 40px rgba(226,19,110,0.45);border:2px solid #E2136E;font-family:'Segoe UI',sans-serif;font-size:13px;";

    const yesterday = new Date(Date.now() - 86400000).toISOString().split("T")[0];

    panel.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;background:#E2136E;padding:10px 14px;border-radius:8px;margin-bottom:12px;">
        <strong style="color:#ffffff;font-size:15px;">⚡ bKash Master Geo & Events Extractor (All 4 APIs)</strong>
        <button id="bgp-close" style="background:#ffffff;color:#E2136E;border:none;padding:4px 10px;border-radius:5px;font-weight:bold;cursor:pointer;">✕ Hide</button>
      </div>

      <div style="background:#26101d;padding:10px;border-radius:7px;margin-bottom:10px;border:1px solid #4a1c36;">
        <label style="display:block;margin-bottom:5px;color:#ffd1e3;cursor:pointer;"><input type="radio" name="bgp-mode" value="hourly" style="accent-color:#E2136E;"> RA / DSO Wise Hourly & Daily Summary</label>
        <label style="display:block;margin-bottom:5px;color:#ff9ec4;cursor:pointer;"><input type="radio" name="bgp-mode" value="agent_minute" style="accent-color:#E2136E;"> All Agents, Minute Log, Events & Master Database</label>
        <label style="display:block;color:#ffffff;font-weight:bold;cursor:pointer;"><input type="radio" name="bgp-mode" value="both" checked style="accent-color:#E2136E;"> Everything (All Reports + All 4 APIs Complete Data)</label>
      </div>

      <div style="background:#26101d;padding:10px;border-radius:7px;margin-bottom:10px;border:1px solid #4a1c36;">
        <div style="display:flex;gap:8px;align-items:center;">
          <input type="text" id="bgp-token" placeholder="Select a DSO or type in Search box to auto-fill token..." style="flex:1;background:#12060e;border:1px solid #6b244b;color:#fff;padding:7px;border-radius:5px;" />
          <button id="bgp-reload" style="background:#E2136E;color:#ffffff;border:none;padding:7px 14px;border-radius:5px;font-weight:bold;cursor:pointer;">🔄 Sync DSOs</button>
        </div>
      </div>

      <div style="background:#26101d;padding:10px;border-radius:7px;margin-bottom:10px;border:1px solid #4a1c36;display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:8px;">
        <div><label style="font-size:11px;color:#e2b6cb;">From Date:</label><input type="date" id="bgp-from" value="${yesterday}" style="width:100%;background:#12060e;border:1px solid #6b244b;color:#fff;padding:6px;border-radius:5px;" /></div>
        <div><label style="font-size:11px;color:#e2b6cb;">To Date:</label><input type="date" id="bgp-to" value="${yesterday}" style="width:100%;background:#12060e;border:1px solid #6b244b;color:#fff;padding:6px;border-radius:5px;" /></div>
        <div><label style="font-size:11px;color:#ff85b3;font-weight:bold;">Shop Radius (Meters):</label><input type="number" id="bgp-radius" value="100" min="1" style="width:100%;background:#12060e;border:1px solid #E2136E;color:#fff;padding:6px;border-radius:5px;font-weight:bold;" /></div>
        <div><label style="font-size:11px;color:#ff85b3;font-weight:bold;">Min Move (Meters):</label><input type="number" id="bgp-minmove" value="15" min="0" style="width:100%;background:#12060e;border:1px solid #E2136E;color:#fff;padding:6px;border-radius:5px;font-weight:bold;" /></div>
      </div>

      <div style="background:#26101d;padding:10px;border-radius:7px;margin-bottom:10px;border:1px solid #4a1c36;display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;">
        <div><label style="font-size:11px;color:#e2b6cb;">Region:</label><input type="text" id="bgp-reg" style="width:100%;background:#12060e;border:1px solid #6b244b;color:#fff;padding:6px;border-radius:5px;" /></div>
        <div><label style="font-size:11px;color:#e2b6cb;">Area:</label><input type="text" id="bgp-area" style="width:100%;background:#12060e;border:1px solid #6b244b;color:#fff;padding:6px;border-radius:5px;" /></div>
        <div><label style="font-size:11px;color:#e2b6cb;">DH Name:</label><input type="text" id="bgp-dh" style="width:100%;background:#12060e;border:1px solid #6b244b;color:#fff;padding:6px;border-radius:5px;" /></div>
      </div>

      <div style="background:#26101d;padding:10px;border-radius:7px;margin-bottom:10px;border:1px solid #4a1c36;">
        <label style="font-size:11px;color:#e2b6cb;display:block;margin-bottom:4px;">RA / DSO Wallets (Auto-detected from Server):</label>
        <textarea id="bgp-dsos" rows="3" style="width:100%;background:#12060e;border:1px solid #6b244b;color:#fff;padding:6px;border-radius:5px;">${localStorage.getItem("bgp_saved_dsos") || ""}</textarea>
      </div>

      <button id="bgp-start" style="width:100%;background:#E2136E;color:#ffffff;border:none;padding:11px;border-radius:7px;font-weight:bold;font-size:14px;cursor:pointer;margin-bottom:10px;">EXTRACT MAX DATA & EXPORT EXCEL</button>

      <div id="bgp-log" style="background:#0f050b;color:#ff85b3;font-family:Consolas,monospace;font-size:11px;height:160px;overflow-y:auto;padding:8px;border-radius:6px;white-space:pre-wrap;border:1px solid #59203d;">Initializing...\n</div>
    `;

    document.body.appendChild(panel);
    document.getElementById("bgp-close").onclick = () => (panel.style.display = "none");
    function log(msg) {
      const box = document.getElementById("bgp-log");
      box.textContent += msg;
      box.scrollTop = box.scrollHeight;
    }

    function normalizeWallet(w) {
      const s = String(w || "").trim();
      return s.startsWith("880") && s.length === 13 ? s.slice(2) : s;
    }

    function readPortalScreenInfo() {
      const lines = document.body.innerText.split("\n").map(s => s.trim()).filter(Boolean);
      const getVal = (label) => {
        const idx = lines.findIndex(l => l === label || l.startsWith(label));
        return idx !== -1 && lines[idx + 1] && !lines[idx + 1].endsWith(":") ? lines[idx + 1] : "";
      };
      const reg = getVal("Region:");
      const area = getVal("Area:");
      const dh = getVal("Distributor:");
      if (reg && !document.getElementById("bgp-reg").value) document.getElementById("bgp-reg").value = reg;
      if (area && !document.getElementById("bgp-area").value) document.getElementById("bgp-area").value = area;
      if (dh && !document.getElementById("bgp-dh").value) document.getElementById("bgp-dh").value = dh;

      if (!capturedEmail) {
        const em = document.body.innerText.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/);
        if (em) capturedEmail = em[0];
      }
    }

    async function callGeoApi(path, payload, retry = true) {
      const token = document.getElementById("bgp-token").value.trim();
      const apiBase = "https://" + "geo.bkash" + ".com";
      try {
        const res = await origFetch(apiBase + path, {
          method: "POST",
          headers: {
            "accept": "application/json, text/plain, */*",
            "authorization": token.startsWith("Bearer ") ? token : `Bearer ${token}`,
            "content-type": "application/json"
          },
          body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (retry && (res.status === 401 || JSON.stringify(data).includes("Token Expired"))) {
          log("Token expired (5-min limit). Auto-refreshing from portal...\n");
          const oldToken = token;
          const searchInp = document.querySelector('input[placeholder*="Search"]');
          if (searchInp) {
            searchInp.focus();
            searchInp.value = "01" + Math.floor(Math.random() * 9);
            searchInp.dispatchEvent(new Event("input", { bubbles: true }));
          }
          for (let i = 0; i < 20; i++) {
            await new Promise(r => setTimeout(r, 500));
            const newTok = document.getElementById("bgp-token").value.trim();
            if (newTok && newTok !== oldToken) {
              log("Fresh token captured! Resuming export...\n");
              return await callGeoApi(path, payload, false);
            }
          }
        }
        return data;
      } catch (e) {
        return { error: e.message };
      }
    }

    async function discoverSchemaFields(path, keyword, defaults) {
      const introspectionQuery = `query IntrospectFields { __schema { types { name fields { name type { name kind ofType { name kind } } } } } }`;
      const res = await callGeoApi(path, { query: introspectionQuery });
      const types = res?.data?.__schema?.types || [];
      if (!types.length) return defaults;

      const found = new Set(defaults);
      for (const t of types) {
        const tName = (t.name || "").toLowerCase();
        if (tName.includes(keyword)) {
          for (const f of t.fields || []) {
            const kind = f?.type?.kind;
            if (kind === "SCALAR" || kind === "NON_NULL" || f.name === "geometry" || f.name === "geom") {
              found.add(f.name);
            }
          }
        }
      }
      return Array.from(found);
    }
    window.bgpAutoInit = async function () {
      readPortalScreenInfo();
      const token = document.getElementById("bgp-token").value.trim();
      if (!token) {
        log("Ready! Now select a DSO from left dropdown or type in Search box once...\n");
        return;
      }

      let dhName = document.getElementById("bgp-dh").value.trim();

      if (capturedEmail && !dhName) {
        for (const role of ["ROLE_DM", "ROLE_TM", "ROLE_ACM", "ROLE_SM"]) {
          const rst = await callGeoApi("/gql/v1/graphql", {
            query: `mutation GetRstMapping($u: String!, $r: String!) { RstMapping: hasura_get_rstmapping(args: { user_email: $u, user_role: $r }) { area distributor region } }`,
            variables: { u: capturedEmail, r: role }
          });
          const list = rst?.data?.RstMapping || [];
          if (list.length > 0) {
            if (list[0].region) document.getElementById("bgp-reg").value = list[0].region;
            if (list[0].area) document.getElementById("bgp-area").value = list[0].area;
            if (list[0].distributor) {
              dhName = list[0].distributor;
              document.getElementById("bgp-dh").value = dhName;
            }
            break;
          }
        }
      }

      log(`Fetching active DSO wallets for "${dhName || "House"}"...\n`);
      const gqlRes = await callGeoApi("/gql/v1/graphql", {
        query: `query GetDsoList($distributor: String) { pgdata: agent_data(distinct_on: new_bsa, where: {distributor: {_ilike: $distributor}}, order_by: {new_bsa: asc}) { name: new_bsa } }`,
        variables: { distributor: dhName ? `%${dhName}%` : "%%" }
      });
      const rows = gqlRes?.data?.pgdata || [];
      if (rows.length > 0) {
        const dsos = [...new Set(rows.map(r => normalizeWallet(r.name)).filter(Boolean))].sort();
        document.getElementById("bgp-dsos").value = dsos.join(", ");
        localStorage.setItem("bgp_saved_dsos", dsos.join(", "));
        log(`Success! Auto-loaded ${dsos.length} active DSO wallets.\n`);
      } else {
        log("No DSOs returned. Check DH Name or click Sync DSOs.\n");
      }
    };

    document.getElementById("bgp-reload").onclick = () => window.bgpAutoInit();
    function getDistanceMeters(lat1, lon1, lat2, lon2) {
      const R = 6371000;
      const toRad = x => (x * Math.PI) / 180;
      const dLat = toRad(lat2 - lat1);
      const dLon = toRad(lon2 - lon1);
      const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
      return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    }

    function getNearestAgent(lat, lon, agentList) {
      if (!agentList || !agentList.length) return ["N/A", "N/A", "Unknown Area", 0.0];
      let closest = null, minDist = Infinity;
      for (const ag of agentList) {
        const c = ag?.geometry?.coordinates;
        if (Array.isArray(c) && c.length >= 2) {
          const d = getDistanceMeters(lat, lon, c[1], c[0]);
          if (d < minDist) { minDist = d; closest = ag; }
        }
      }
      if (closest) {
        const w = normalizeWallet(closest.agents || "N/A");
        const s = closest.agent_shop_name || "N/A";
        const a = `${closest.shop_address || ""}, ${closest.thana || ""}`.replace(/^,\s*|,\s*$/g, "") || "Unknown Area";
        return [w, s, a, Math.round(minDist * 10) / 10];
      }
      return ["N/A", "N/A", "Unknown Area", 0.0];
    }

    function getDateRange(s, e) {
      const list = [];
      let cur = new Date(s), end = new Date(e);
      while (cur <= end) {
        list.push(cur.toISOString().split("T")[0]);
        cur.setDate(cur.getDate() + 1);
      }
      return list;
    }

    function formatTime12h(dt) {
      return new Date(dt).toLocaleString("en-US", {
        year: "numeric", month: "2-digit", day: "2-digit",
        hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: true
      });
    }

    function formatOnlyTime12h(dt) {
      return new Date(dt).toLocaleTimeString("en-US", {
        hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: true
      });
    }
    document.getElementById("bgp-start").onclick = async function () {
      const fromDate = document.getElementById("bgp-from").value;
      const toDate = document.getElementById("bgp-to").value;
      const token = document.getElementById("bgp-token").value.trim();
      const dsoRaw = document.getElementById("bgp-dsos").value.trim();
      const mode = document.querySelector('input[name="bgp-mode"]:checked').value;
      const reg = document.getElementById("bgp-reg").value.trim() || "N/A";
      const area = document.getElementById("bgp-area").value.trim() || "N/A";
      const dh = document.getElementById("bgp-dh").value.trim() || "N/A";
      const radiusM = parseInt(document.getElementById("bgp-radius").value, 10) || 100;
      const minMoveM = parseInt(document.getElementById("bgp-minmove").value, 10) || 15;

      if (!token) return alert("Token missing! Select a DSO or type in portal Search box first.");
      if (!fromDate || !toDate || fromDate > toDate) return alert("Invalid date range!");
      if (!dsoRaw) return alert("No DSO wallets found!");
      if (!window.XLSX) return alert("Excel library loading, please wait 2 seconds and click again.");

      localStorage.setItem("bgp_saved_dsos", dsoRaw);
      const dateList = getDateRange(fromDate, toDate);
      const dsoList = dsoRaw.split(/[,\s\n]+/).map(x => x.trim()).filter(Boolean);

      const btn = document.getElementById("bgp-start");
      btn.disabled = true;
      btn.textContent = "EXTRACTING ALL 4 APIs...";
      document.getElementById("bgp-log").textContent = "";

      const mapPrefix = "https://" + "www.google" + ".com/maps?q=";
      const dailySummaryData = [], hourlyData = [], minuteData = [], allAgentsReport = [];
      const dsoEventsData = [], proximityEventsData = [], masterHouseAgents = [];

      try {
        log("Scanning servers for all available schema fields...\n");
        const agentFields = await discoverSchemaFields("/api/getDsoTracking", "agent", ["agents", "agent_shop_name", "shop_address", "thana", "geometry"]);
        const trackFields = await discoverSchemaFields("/api/getDsoTracking", "track", ["dso_wallet", "longitude", "latitude", "location_time"]);
        const eventFields = await discoverSchemaFields("/api/getDsoEvent", "event", ["dso_wallet", "longitude", "latitude", "event_type", "location_time", "trx_wallet", "location_provider", "loc_flag", "loc_status"]);

        if (mode === "agent_minute" || mode === "both") {
          let apFields = await discoverSchemaFields("/gql/v1/graphql", "agent_position", ["agents", "agent_shop_name", "shop_address", "dso", "distributor", "ma_area", "ma_region", "thana", "district", "division", "image_path"]);
          apFields = apFields.filter(f => f !== "geom" && f !== "geometry");
          log(`Fetching Master House Agents for ${dh}...\n`);
          const gqlRes = await callGeoApi("/gql/v1/graphql", {
            query: `query GetAllHouseAgents($dh: String!) { pgdata: agent_position(where: {distributor: {_eq: $dh}}) { ${apFields.join(" ")} geometry: geom } }`,
            variables: { dh }
          });
          const pgList = gqlRes?.data?.pgdata || [];
          if (Array.isArray(pgList)) {
            for (const ag of pgList) {
              const c = ag?.geometry?.coordinates;
              const [alon, alat] = Array.isArray(c) && c.length >= 2 ? c : [null, null];
              const rowAg = {
                "Agent Wallet": normalizeWallet(ag.agents || ""),
                "Shop Name": ag.agent_shop_name || "",
                "DSO Wallet": normalizeWallet(ag.dso || ""),
                "Address": ag.shop_address || "",
                "Thana": ag.thana || "",
                "District": ag.district || "",
                "Division": ag.division || "",
                "Latitude": alat,
                "Longitude": alon,
                "Map Link": alat && alon ? `${mapPrefix}${alat},${alon}` : "-"
              };
              for (const [k, v] of Object.entries(ag)) {
                if (!["agents", "agent_shop_name", "dso", "shop_address", "thana", "district", "division", "geometry"].includes(k)) {
                  rowAg[`DB_${k}`] = v;
                }
              }
              masterHouseAgents.push(rowAg);
            }
            log(`Master House Agents Extracted: ${masterHouseAgents.length}\n` + "-".repeat(45) + "\n");
          }
        }
        const agentFieldsStr = agentFields.join(" ");
        const trackFieldsStr = trackFields.filter(f => f !== "location_time").join(" ") + " location_time_bst:location_time";
        const eventFieldsStr = eventFields.join(" ");

        const trackingQuery = `query GetDsoTrackingIndividual($dso: String!, $from: Timestamp!, $to: Timestamp!) { data:GetDsoTrackingIndividual(dso: $dso, from: $from, to: $to) { agentData { ${agentFieldsStr} } trackingData { ${trackFieldsStr} } } }`;
        const eventQuery = `query GetDsoEventData($dso: String!, $eventType: String!, $from: String!, $to: String!) { data: GetDsoEventData(dso: $dso, eventType: $eventType, from: $from, to: $to) { ${eventFieldsStr} } }`;

        for (const targetDate of dateList) {
          log(`\n[Date: ${targetDate}]\n`);
          const masterAgents = {}, agentVisits = {};

          for (const dso of dsoList) {
            let dsoEvCount = 0, proxEvCount = 0;

            if (mode === "agent_minute" || mode === "both") {
              const evRes = await callGeoApi("/api/getDsoEvent", {
                query: eventQuery,
                variables: { dso: String(dso), eventType: "ALL", from: `${targetDate} 00:00`, to: `${targetDate} 23:59` }
              });
              const gqlEvents = evRes?.data?.data || [];
              if (Array.isArray(gqlEvents)) {
                for (const ev of gqlEvents) {
                  const rowEv = { "Date": targetDate, "Region": reg, "Area": area, "DH Name": dh, "RA / DSO Wallet": String(dso) };
                  for (const [k, v] of Object.entries(ev)) {
                    rowEv[k] = (k === "dso_wallet" || k === "trx_wallet") ? normalizeWallet(v) : v;
                  }
                  if (ev.latitude && ev.longitude) rowEv["Google Maps Link"] = `${mapPrefix}${ev.latitude},${ev.longitude}`;
                  dsoEventsData.push(rowEv);
                  dsoEvCount++;
                }
              }

              const proxRes = await callGeoApi("/api/geo-bmw/v1/events/filter-by-proximity", {
                dso: String(dso), eventType: "ALL", from: `${targetDate} 00:00`, to: `${targetDate} 23:59`, proximity: radiusM
              });
              let proxList = Array.isArray(proxRes) ? proxRes : (proxRes?.data || proxRes?.events || proxRes?.result || proxRes?.items || proxRes?.records || []);
              if (!Array.isArray(proxList) && typeof proxList === "object") {
                proxList = proxList.events || proxList.items || proxList.records || proxList.list || [];
              }
              if (Array.isArray(proxList)) {
                for (const ev of proxList) {
                  const rowP = { "Date": targetDate, "Region": reg, "Area": area, "DH Name": dh, "RA / DSO Wallet": String(dso), "Proximity Radius (m)": radiusM };
                  for (const [k, v] of Object.entries(ev)) {
                    rowP[k] = (typeof v === "object" && v !== null) ? JSON.stringify(v) : v;
                  }
                  proximityEventsData.push(rowP);
                  proxEvCount++;
                }
              }
            }

            const resJson = await callGeoApi("/api/getDsoTracking", {
              query: trackingQuery,
              variables: { dso: String(dso), from: `${targetDate} 00:00`, to: `${targetDate} 23:59` }
            });

            if (resJson.errors) {
              log(`Error [${targetDate} | ${dso}]: ${JSON.stringify(resJson.errors)}\n`);
              continue;
            }

            const data = resJson?.data?.data || {};
            const trackingList = data.trackingData || [];
            const agentList = data.agentData || [];

            for (const ag of agentList) {
              const w = normalizeWallet(ag.agents || "");
              if (w && !masterAgents[w]) {
                const c = ag?.geometry?.coordinates;
                const extra = {};
                for (const [k, v] of Object.entries(ag)) {
                  if (!["agents", "agent_shop_name", "shop_address", "thana", "geometry"].includes(k)) extra[k] = v;
                }
                masterAgents[w] = {
                  shop: ag.agent_shop_name || "N/A",
                  addr: `${ag.shop_address || ""}, ${ag.thana || ""}`.replace(/^,\s*|,\s*$/g, ""),
                  assigned_dso: String(dso),
                  lat: Array.isArray(c) ? c[1] : null,
                  lon: Array.isArray(c) ? c[0] : null,
                  raw_extra: extra
                };
              }
            }

            if (!trackingList.length) {
              log(`No tracking [${targetDate} | ${dso}] (Events: ${dsoEvCount}, Prox: ${proxEvCount})\n`);
              continue;
            }

            trackingList.sort((a, b) => new Date(a.location_time_bst) - new Date(b.location_time_bst));

            let totalDayKm = 0.0, idleMinutes = 0;
            const uniqueShopsVisited = new Set();
            for (let i = 1; i < trackingList.length; i++) {
              const stepDist = getDistanceMeters(trackingList[i - 1].latitude, trackingList[i - 1].longitude, trackingList[i].latitude, trackingList[i].longitude);
              if (stepDist >= minMoveM) totalDayKm += stepDist / 1000.0;
              else idleMinutes++;
            }
            const firstPing = formatOnlyTime12h(trackingList[0].location_time_bst);
            const lastPing = formatOnlyTime12h(trackingList[trackingList.length - 1].location_time_bst);
            if (mode === "hourly" || mode === "both") {
              for (let h = 8; h < 20; h++) {
                const rows = trackingList.filter(r => new Date(r.location_time_bst).getHours() === h);
                const slot = `${String(h).padStart(2, "0")}:00 - ${String(h + 1).padStart(2, "0")}:00`;
                if (!rows.length) {
                  hourlyData.push({ "Date": targetDate, "Region": reg, "Area": area, "DH Name": dh, "RA / DSO Wallet": String(dso), "Time Slot": slot, "Status": "Offline", "Route Report": "Offline", "Distance (KM)": 0.0, "Start Area": "-", "End Area": "-", "Nearest Agent Shop (End)": "-" });
                  continue;
                }
                let m = 0;
                for (let i = 1; i < rows.length; i++) {
                  const dStep = getDistanceMeters(rows[i - 1].latitude, rows[i - 1].longitude, rows[i].latitude, rows[i].longitude);
                  if (dStep >= minMoveM) m += dStep;
                }
                const distKm = Math.round((m / 1000) * 100) / 100;
                const routeStatus = distKm >= 1.0 ? "Working In Route" : "Idle In Route";
                const [, , sArea] = getNearestAgent(rows[0].latitude, rows[0].longitude, agentList);
                const [aWal, aShop, eArea, distM] = getNearestAgent(rows[rows.length - 1].latitude, rows[rows.length - 1].longitude, agentList);
                hourlyData.push({ "Date": targetDate, "Region": reg, "Area": area, "DH Name": dh, "RA / DSO Wallet": String(dso), "Time Slot": slot, "Status": "Active", "Route Report": routeStatus, "Distance (KM)": distKm, "Start Area": sArea, "End Area": eArea, "Nearest Agent Shop (End)": `${aShop} (${aWal}) - ${Math.round(distM)}m away` });
              }
            }

            for (const row of trackingList) {
              const exactTime = formatTime12h(row.location_time_bst);
              const [aWal, aShop, addr, distM] = getNearestAgent(row.latitude, row.longitude, agentList);
              const inShop = aWal !== "N/A" && distM <= radiusM;
              if (inShop) {
                uniqueShopsVisited.add(aWal);
                if (!agentVisits[aWal]) agentVisits[aWal] = { dso: String(dso), first_time: exactTime, mins: 1 };
                else agentVisits[aWal].mins += 1;
              }
              if (mode === "agent_minute" || mode === "both") {
                const logEntry = {
                  "Date": targetDate, "Date & Time": exactTime, "Region": reg, "Area": area, "DH Name": dh,
                  "RA / DSO Wallet": String(dso), "Nearest Agent Wallet": aWal, "Agent Shop Name": aShop,
                  "Distance (Meters)": distM, "Visit Status": inShop ? `In Shop (<${radiusM}m)` : "On Route / Outside",
                  "Area / Address": addr, "Latitude": row.latitude, "Longitude": row.longitude,
                  "Google Maps Link": `${mapPrefix}${row.latitude},${row.longitude}`
                };
                for (const [k, v] of Object.entries(row)) {
                  if (!["dso_wallet", "latitude", "longitude", "location_time_bst"].includes(k)) logEntry[`API_${k}`] = v;
                }
                minuteData.push(logEntry);
              }
            }

            dailySummaryData.push({
              "Date": targetDate, "Region": reg, "Area": area, "DH Name": dh, "RA / DSO Wallet": String(dso),
              "First Active Time": firstPing, "Last Active Time": lastPing, "Total GPS Pings": trackingList.length,
              "Total Distance (KM)": Math.round(totalDayKm * 100) / 100,
              [`Unique Shops Visited (<${radiusM}m)`]: uniqueShopsVisited.size,
              "Total DSO Events": dsoEvCount, "Total Proximity Events": proxEvCount,
              "Approx Idle Time (Mins)": idleMinutes
            });

            log(`Done [${targetDate} | ${dso}] -> ${Math.round(totalDayKm * 100) / 100} KM, ${uniqueShopsVisited.size} Shops, ${dsoEvCount} Events, ${proxEvCount} Prox\n`);
          }

          if (mode === "agent_minute" || mode === "both") {
            for (const [agWal, info] of Object.entries(masterAgents)) {
              const v = agentVisits[agWal];
              const agEntry = {
                "Date": targetDate, "Region": reg, "Area": area, "DH Name": dh, "Agent Wallet": agWal,
                "Agent Shop Name": info.shop, "Address / Thana": info.addr, "Assigned DSO": info.assigned_dso,
                "Visit Status": v ? "Visited" : "Not Visited", "Visited By DSO": v ? v.dso : "-",
                "First Visit Time": v ? v.first_time : "-", "Total Stay (Minutes)": v ? v.mins : 0,
                "Latitude": info.lat, "Longitude": info.lon,
                "Shop Map Link": info.lat && info.lon ? `${mapPrefix}${info.lat},${info.lon}` : "-"
              };
              for (const [k, vExtra] of Object.entries(info.raw_extra || {})) agEntry[`API_${k}`] = vExtra;
              allAgentsReport.push(agEntry);
            }
          }
        }

        const tag = dateList.length > 1 ? `${dateList[0]}_to_${dateList[dateList.length - 1]}` : dateList[0];
        const ts = new Date().toTimeString().slice(0, 8).replace(/:/g, "");
        const savedFiles = [];

        if (hourlyData.length || dailySummaryData.length) {
          const wb = XLSX.utils.book_new();
          if (dailySummaryData.length) XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(dailySummaryData), "DSO_Daily_Summary");
          if (hourlyData.length) XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(hourlyData), "RA_Hourly_Report");
          const fName = `RA_Summary_Hourly_${tag}_${ts}.xlsx`;
          XLSX.writeFile(wb, fName);
          savedFiles.push(fName);
        }

        if (allAgentsReport.length || minuteData.length || dsoEventsData.length || proximityEventsData.length || masterHouseAgents.length) {
          const wb = XLSX.utils.book_new();
          if (masterHouseAgents.length) XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(masterHouseAgents), "Master_House_Agents");
          if (allAgentsReport.length) XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(allAgentsReport), "All_Agents_Summary");
          if (dsoEventsData.length) XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(dsoEventsData), "DSO_All_Events");
          if (proximityEventsData.length) XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(proximityEventsData), "DSO_Proximity_Events");
          if (minuteData.length) XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(minuteData), "Minute_By_Minute_Log");
          const fName = `All_Agents_Master_Log_${tag}_${ts}.xlsx`;
          XLSX.writeFile(wb, fName);
          savedFiles.push(fName);
        }

        log(savedFiles.length ? `\nSuccess! Exported:\n${savedFiles.join("\n")}\n` : "\nNo data found.\n");
      } catch (e) {
        log(`\nError: ${e.message}\n`);
      }

      btn.disabled = false;
      btn.textContent = "EXTRACT MAX DATA & EXPORT EXCEL";
    };

    window.bgpAutoInit();
  } catch (globalErr) {
    alert("Tracker Init Error: " + globalErr.message);
  }
})();
