import os
import json
import math
import requests
from datetime import datetime, timezone, timedelta

BST = timezone(timedelta(hours=6))
KEYCLOAK_URL = "https://" + "keycloak.bkash" + ".com/realms/geoportal/protocol/openid-connect/token"
GEO_BASE = "https://" + "geo.bkash" + ".com"

def normalize_wallet(w):
    s = str(w or "").strip()
    return s[2:] if (s.startswith("880") and len(s) == 13) else s

def get_distance_meters(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def get_nearest_agent(lat, lon, agent_list):
    if not agent_list:
        return "N/A", "N/A", "Unknown Area", 0.0
    closest, min_dist = None, float("inf")
    for ag in agent_list:
        coords = (ag.get("geometry") or {}).get("coordinates")
        if isinstance(coords, list) and len(coords) >= 2:
            d = get_distance_meters(lat, lon, coords[1], coords[0])
            if d < min_dist:
                min_dist, closest = d, ag
    if closest:
        w = normalize_wallet(closest.get("agents", "N/A"))
        s = closest.get("agent_shop_name", "N/A")
        addr = f"{closest.get('shop_address', '')}, {closest.get('thana', '')}".strip(", ") or "Unknown Area"
        return w, s, addr, round(min_dist, 1)
    return "N/A", "N/A", "Unknown Area", 0.0

def get_fresh_access_token():
    ref_token = os.environ.get("BKASH_REFRESH_TOKEN", "").strip()
    direct_token = os.environ.get("BKASH_ACCESS_TOKEN", "").strip()
    if ref_token:
        try:
            r = requests.post(
                KEYCLOAK_URL,
                data={
                    "grant_type": "refresh_token",
                    "client_id": "geoportal-fe-client",
                    "refresh_token": ref_token
                },
                headers={"origin": GEO_BASE, "referer": GEO_BASE + "/"},
                timeout=30
            )
            data = r.json()
            if "access_token" in data:
                return f"Bearer {data['access_token']}"
        except Exception as e:
            print("Keycloak refresh warning:", e)
    if direct_token:
        return direct_token if direct_token.startswith("Bearer ") else f"Bearer {direct_token}"
    return ""

def fetch_dynamic_dsos(headers, cfg):
    manual_dsos = [normalize_wallet(w) for w in cfg.get("dso_wallets", []) if str(w).strip()]
    if manual_dsos:
        return sorted(list(set(manual_dsos)))

    dh_name = str(cfg.get("dh_name", "")).strip()
    user_email = str(cfg.get("user_email", "")).strip()
    user_role = str(cfg.get("user_role", "ROLE_DM")).strip()

    if not dh_name and user_email:
        rst_query = """
        mutation GetRstMapping($u: String!, $r: String!) {
          RstMapping: hasura_get_rstmapping(args: { user_email: $u, user_role: $r }) {
            area distributor region
          }
        }
        """
        try:
            r = requests.post(
                GEO_BASE + "/gql/v1/graphql",
                headers=headers,
                json={"query": rst_query, "variables": {"u": user_email, "r": user_role}},
                timeout=30
            ).json()
            mappings = (r.get("data") or {}).get("RstMapping") or []
            if mappings:
                dh_name = mappings[0].get("distributor", "")
                cfg["dh_name"] = dh_name
                if mappings[0].get("region"):
                    cfg["region"] = mappings[0]["region"]
                if mappings[0].get("area"):
                    cfg["area"] = mappings[0]["area"]
        except Exception as e:
            print("Mapping lookup warning:", e)

    dso_query = """
    query GetDsoList($distributor: String) {
      pgdata: agent_data(distinct_on: new_bsa, where: {distributor: {_ilike: $distributor}}, order_by: {new_bsa: asc}) {
        name: new_bsa
      }
    }
    """
    try:
        res = requests.post(
            GEO_BASE + "/gql/v1/graphql",
            headers=headers,
            json={"query": dso_query, "variables": {"distributor": f"%{dh_name}%" if dh_name else "%%"}},
            timeout=30
        ).json()
        rows = (res.get("data") or {}).get("pgdata") or []
        dynamic_list = sorted(list({normalize_wallet(r.get("name")) for r in rows if r.get("name")}))
        print(f"Auto-detected {len(dynamic_list)} active DSO wallets for {dh_name}")
        return dynamic_list
    except Exception as e:
        print("Dynamic DSO fetch error:", e)
        return []
def main():
    with open("config.json", "r", encoding="utf-8") as f:
        cfg = json.load(f)

    token = get_fresh_access_token()
    if not token:
        print("No valid token found in environment variables.")
        return

    now_bst = datetime.now(BST)
    target_date = os.environ.get("TARGET_DATE", "").strip() or now_bst.strftime("%Y-%m-%d")
    radius_m = int(cfg.get("shop_radius_meters", 100))
    min_move_m = int(cfg.get("min_move_meters", 15))
    work_km = float(cfg.get("working_route_km", 1.0))

    headers = {
        "accept": "application/json, text/plain, */*",
        "authorization": token,
        "content-type": "application/json",
        "origin": GEO_BASE,
        "referer": GEO_BASE + "/geo-sales"
    }

    active_dsos = fetch_dynamic_dsos(headers, cfg)
    if not active_dsos:
        print("No DSO wallets found to process.")
        return

    tracking_query = """
    query GetDsoTrackingIndividual($dso: String!, $from: Timestamp!, $to: Timestamp!) {
      data:GetDsoTrackingIndividual(dso: $dso, from: $from, to: $to) {
        agentData { agents agent_shop_name shop_address thana geometry }
        trackingData { dso_wallet longitude latitude location_time_bst:location_time }
      }
    }
    """

    event_query = """
    query GetDsoEventData($dso: String!, $eventType: String!, $from: String!, $to: String!) {
      data: GetDsoEventData(dso: $dso, eventType: $eventType, from: $from, to: $to) {
        dso_wallet longitude latitude event_type location_time trx_wallet
      }
    }
    """

    daily_summary, hourly_report, all_agents_summary = [], [], []
    master_agents, agent_visits = {}, {}

    for dso_str in active_dsos:
        ev_count, prox_count = 0, 0

        try:
            er = requests.post(
                GEO_BASE + "/api/getDsoEvent",
                headers=headers,
                json={"query": event_query, "variables": {"dso": dso_str, "eventType": "ALL", "from": f"{target_date} 00:00", "to": f"{target_date} 23:59"}},
                timeout=30
            ).json()
            ev_list = (er.get("data") or {}).get("data") or []
            if isinstance(ev_list, list):
                ev_count = len(ev_list)
        except Exception:
            pass

        try:
            pr = requests.post(
                GEO_BASE + "/api/geo-bmw/v1/events/filter-by-proximity",
                headers=headers,
                json={"dso": dso_str, "eventType": "ALL", "from": f"{target_date} 00:00", "to": f"{target_date} 23:59", "proximity": radius_m},
                timeout=30
            ).json()
            if isinstance(pr, list):
                prox_count = len(pr)
            elif isinstance(pr, dict):
                for k in ["data", "events", "result", "items"]:
                    if isinstance(pr.get(k), list):
                        prox_count = len(pr[k])
                        break
        except Exception:
            pass

        try:
            tr = requests.post(
                GEO_BASE + "/api/getDsoTracking",
                headers=headers,
                json={"query": tracking_query, "variables": {"dso": dso_str, "from": f"{target_date} 00:00", "to": f"{target_date} 23:59"}},
                timeout=40
            ).json()
        except Exception as e:
            print(f"Tracking error for {dso_str}:", e)
            continue

        data_block = (tr.get("data") or {}).get("data") or {}
        tracking_list = data_block.get("trackingData") or []
        agent_list = data_block.get("agentData") or []

        for ag in agent_list:
            aw = normalize_wallet(ag.get("agents", ""))
            if aw and aw not in master_agents:
                c = (ag.get("geometry") or {}).get("coordinates")
                master_agents[aw] = {
                    "shop": ag.get("agent_shop_name", "N/A"),
                    "addr": f"{ag.get('shop_address', '')}, {ag.get('thana', '')}".strip(", "),
                    "assigned_dso": dso_str,
                    "lat": c[1] if isinstance(c, list) and len(c) >= 2 else None,
                    "lon": c[0] if isinstance(c, list) and len(c) >= 2 else None
                }

        if not tracking_list:
            daily_summary.append({
                "Date": target_date, "DH Name": cfg["dh_name"], "RA / DSO Wallet": dso_str,
                "Status": "Offline", "First Active": "-", "Last Active": "-",
                "Total Distance (KM)": 0.0, "Shops Visited": 0,
                "Total Events": ev_count, "Proximity Events": prox_count, "Idle Mins": 0
            })
            continue
        tracking_list.sort(key=lambda x: x["location_time_bst"])
        total_km, idle_mins = 0.0, 0
        shops_visited = set()

        for i in range(1, len(tracking_list)):
            d_step = get_distance_meters(
                tracking_list[i-1]["latitude"], tracking_list[i-1]["longitude"],
                tracking_list[i]["latitude"], tracking_list[i]["longitude"]
            )
            if d_step >= min_move_m:
                total_km += d_step / 1000.0
            else:
                idle_mins += 1

        for row in tracking_list:
            aw, shop, addr, dist_m = get_nearest_agent(row["latitude"], row["longitude"], agent_list)
            if aw != "N/A" and dist_m <= radius_m:
                shops_visited.add(aw)
                if aw not in agent_visits:
                    agent_visits[aw] = {"dso": dso_str, "first_time": row["location_time_bst"], "mins": 1}
                else:
                    agent_visits[aw]["mins"] += 1

        for h in range(8, 20):
            h_rows = [r for r in tracking_list if datetime.fromisoformat(r["location_time_bst"]).hour == h]
            slot = f"{h:02d}:00 - {h+1:02d}:00"
            if not h_rows:
                hourly_report.append({
                    "Date": target_date, "RA / DSO Wallet": dso_str, "Time Slot": slot,
                    "Status": "Offline", "Route Report": "Offline", "Distance (KM)": 0.0,
                    "Start Area": "-", "End Area": "-", "Nearest Agent Shop (End)": "-"
                })
                continue
            hm = 0.0
            for i in range(1, len(h_rows)):
                ds = get_distance_meters(h_rows[i-1]["latitude"], h_rows[i-1]["longitude"], h_rows[i]["latitude"], h_rows[i]["longitude"])
                if ds >= min_move_m:
                    hm += ds
            dkm = round(hm / 1000.0, 2)
            r_stat = "Working In Route" if dkm >= work_km else "Idle In Route"
            _, _, s_area, _ = get_nearest_agent(h_rows[0]["latitude"], h_rows[0]["longitude"], agent_list)
            aw, ashop, e_area, dm = get_nearest_agent(h_rows[-1]["latitude"], h_rows[-1]["longitude"], agent_list)
            hourly_report.append({
                "Date": target_date, "RA / DSO Wallet": dso_str, "Time Slot": slot,
                "Status": "Active", "Route Report": r_stat, "Distance (KM)": dkm,
                "Start Area": s_area, "End Area": e_area,
                "Nearest Agent Shop (End)": f"{ashop} ({aw}) - {int(dm)}m away"
            })

        last_pt = tracking_list[-1]
        daily_summary.append({
            "Date": target_date, "DH Name": cfg["dh_name"], "RA / DSO Wallet": dso_str,
            "Status": "Active",
            "First Active": tracking_list[0]["location_time_bst"].split("T")[-1][:8],
            "Last Active": last_pt["location_time_bst"].split("T")[-1][:8],
            "Total Distance (KM)": round(total_km, 2),
            "Shops Visited": len(shops_visited),
            "Total Events": ev_count,
            "Proximity Events": prox_count,
            "Idle Mins": idle_mins,
            "Last Lat": last_pt["latitude"],
            "Last Lon": last_pt["longitude"]
        })

    for aw, info in master_agents.items():
        v = agent_visits.get(aw)
        all_agents_summary.append({
            "Date": target_date, "Agent Wallet": aw, "Agent Shop Name": info["shop"],
            "Address / Thana": info["addr"], "Assigned DSO": info["assigned_dso"],
            "Visit Status": "Visited" if v else "Not Visited",
            "Visited By DSO": v["dso"] if v else "-",
            "First Visit Time": v["first_time"] if v else "-",
            "Total Stay (Minutes)": v["mins"] if v else 0,
            "Latitude": info["lat"], "Longitude": info["lon"]
        })

    output = {
        "updated_at_bst": now_bst.strftime("%Y-%m-%d %I:%M:%S %p"),
        "date": target_date,
        "region": cfg["region"],
        "area": cfg["area"],
        "dh_name": cfg["dh_name"],
        "daily_summary": daily_summary,
        "hourly_report": hourly_report,
        "all_agents_summary": all_agents_summary
    }

    os.makedirs("data/history", exist_ok=True)
    with open("data/live_today.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    with open(f"data/history/{target_date}.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"Successfully updated data for {target_date}")

if __name__ == "__main__":
    main()
