import os
import json
import time
from datetime import datetime, timezone, timedelta
import requests
from geopy.distance import geodesic

BD_TZ = timezone(timedelta(hours=6))

DSO_WALLETS = [
    "01407065124", "01407065125", "01407065126", "01407065127",
    "01885968249", "01885968250", "01885968251", "01885968252",
    "01885968253", "01885968254", "01885968255", "01885968256",
    "01885968257", "01885968258", "01885968259", "01885968260",
    "01885968261", "01885968271", "01885968275", "01885968276",
    "01885968277", "01885968278", "01885968281", "01885968282",
    "01885968286", "01885968287", "01885968295", "01885968297",
    "01958174480", "01958174483", "01958174484"
]

BASE_HOST = "https" + "://geo.bkash" + ".com"
TRACKING_API_URL = BASE_HOST + "/api/getDsoTracking"
DSO_EVENT_API_URL = BASE_HOST + "/api/getDsoEvent"
PROXIMITY_API_URL = BASE_HOST + "/api/geo-bmw/v1/events/filter-by-proximity"
SHOP_RADIUS_M = 100

def normalize_wallet(w):
    s = str(w or '').strip()
    if s.startswith("880") and len(s) == 13:
        return s.removeprefix("88")
    return s

def load_credentials():
    token, cookie = "", ""
    if os.path.exists("config.json"):
        with open("config.json", "r", encoding="utf-8") as f:
            cfg = json.load(f)
            token = cfg.get("BKASH_TOKEN", "").strip()
            cookie = cfg.get("BKASH_COOKIE", "").strip()
    if not token:
        token = os.environ.get("BKASH_TOKEN", "").strip()
    if not cookie:
        cookie = os.environ.get("BKASH_COOKIE", "").strip()
    return token, cookie

BEARER_TOKEN, COOKIE_STRING = load_credentials()

def get_headers():
    return {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9,bn;q=0.8",
        "authorization": f"Bearer {BEARER_TOKEN}",
        "content-type": "application/json",
        "cookie": COOKIE_STRING,
        "origin": BASE_HOST,
        "referer": BASE_HOST + "/geo-sales",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
    }

def get_nearest_agent_details(lat, lon, agent_list):
    if not agent_list:
        return "N/A", "N/A", "Unknown Area", 0.0
    closest_agent = None
    min_dist = float('inf')
    for agent in agent_list:
        geom = agent.get("geometry")
        if isinstance(geom, dict) and "coordinates" in geom:
            coords = geom["coordinates"]
            if isinstance(coords, list) and len(coords) >= 2:
                a_lon, a_lat = coords[0], coords[1]
                dist = geodesic((lat, lon), (a_lat, a_lon)).meters
                if dist < min_dist:
                    min_dist = dist
                    closest_agent = agent
    if closest_agent:
        wallet = normalize_wallet(closest_agent.get('agents', 'N/A'))
        shop = closest_agent.get('agent_shop_name', 'N/A')
        area = f"{closest_agent.get('shop_address', '')}, {closest_agent.get('thana', '')}".strip(", ")
        return wallet, shop, area, round(min_dist, 1)
    return "N/A", "N/A", "Unknown Area", 0.0

def fetch_dso_data(dso, today_str):
    # হেডারে বাংলা বা নন-ASCII ক্যারেক্টার আছে কি না তা যাচাই
    try:
        BEARER_TOKEN.encode('latin-1')
        COOKIE_STRING.encode('latin-1')
    except UnicodeEncodeError:
        return {"wallet": dso, "status": "Invalid Token (Non-English text in config.json)"}

    # ১. getDsoTracking API
    t_payload = {
        "query": """
        query GetDsoTrackingIndividual($dso: String!, $from: Timestamp!, $to: Timestamp!) {
          data:GetDsoTrackingIndividual(dso: $dso, from: $from, to: $to) {
            agentData { agents agent_shop_name shop_address thana geometry }
            trackingData { dso_wallet longitude latitude location_time_bst:location_time }
          }
        }
        """,
        "variables": {"dso": str(dso), "from": f"{today_str} 00:00", "to": f"{today_str} 23:59"}
    }

    try:
        res = requests.post(TRACKING_API_URL, json=t_payload, headers=get_headers(), timeout=15)
        if res.status_code in (401, 403):
            return {"wallet": dso, "status": "Token Expired"}
        if res.status_code != 200:
            return {"wallet": dso, "status": f"HTTP Error {res.status_code}"}

        res_json = res.json()
        if "errors" in res_json:
            err_msg = str(res_json["errors"])
            if "Token Expired" in err_msg or "JWT" in err_msg:
                return {"wallet": dso, "status": "Token Expired"}
            return {"wallet": dso, "status": f"API Error: {err_msg[:60]}"}

        data = res_json.get("data", {}).get("data", {})
        tracking_list = data.get("trackingData", [])
        agent_list = data.get("agentData", [])

        if not tracking_list:
            return {"wallet": dso, "status": "No Data Today"}

        latest = tracking_list[-1]
        lat, lon = float(latest["latitude"]), float(latest["longitude"])
        exact_time = latest["location_time_bst"]

        a_wal, a_shop, area, dist_m = get_nearest_agent_details(lat, lon, agent_list)
        is_in_shop = (a_wal != "N/A" and dist_m <= SHOP_RADIUS_M)
        visit_status = f"In Shop (<{SHOP_RADIUS_M}m)" if is_in_shop else "On Route / Outside"

        # ২. getDsoEvent API
        dso_ev_count = 0
        try:
            ev_payload = {
                "query": """
                query GetDsoEventData($dso: String!, $eventType: String!, $from: String!, $to: String!) {
                  data: GetDsoEventData(dso: $dso, eventType: $eventType, from: $from, to: $to) {
                    dso_wallet event_type location_time trx_wallet
                  }
                }
                """,
                "variables": {"dso": str(dso), "eventType": "ALL", "from": f"{today_str} 00:00", "to": f"{today_str} 23:59"}
            }
            ev_res = requests.post(DSO_EVENT_API_URL, json=ev_payload, headers=get_headers(), timeout=10)
            if ev_res.status_code == 200:
                gql_events = ev_res.json().get("data", {}).get("data", [])
                if isinstance(gql_events, list):
                    dso_ev_count = len(gql_events)
        except Exception:
            pass

        # ৩. Proximity Event API
        prox_ev_count = 0
        try:
            prox_payload = {
                "dso": str(dso), "eventType": "ALL",
                "from": f"{today_str} 00:00", "to": f"{today_str} 23:59",
                "proximity": SHOP_RADIUS_M
            }
            prox_res = requests.post(PROXIMITY_API_URL, json=prox_payload, headers=get_headers(), timeout=10)
            if prox_res.status_code == 200:
                p_json = prox_res.json()
                if isinstance(p_json, list):
                    prox_ev_count = len(p_json)
                elif isinstance(p_json, dict) and isinstance(p_json.get("data"), list):
                    prox_ev_count = len(p_json["data"])
        except Exception:
            pass

        return {
            "wallet": dso,
            "lat": lat,
            "lng": lon,
            "time": exact_time,
            "nearest_agent": a_wal,
            "shop_name": a_shop,
            "distance_m": dist_m,
            "visit_status": visit_status,
            "area": area,
            "total_events": dso_ev_count,
            "proximity_events": prox_ev_count,
            "status": "Active"
        }
    except Exception as e:
        return {"wallet": dso, "status": f"Fetch Error: {str(e)}"}

def main():
    now_bd = datetime.now(BD_TZ)
    today_str = now_bd.strftime("%Y-%m-%d")
    updated_at = now_bd.strftime("%I:%M:%S %p")

    os.makedirs("data/history", exist_ok=True)
    results = []

    for wallet in DSO_WALLETS:
        info = fetch_dso_data(wallet, today_str)
        info["date"] = today_str
        info["captured_at"] = updated_at
        results.append(info)
        time.sleep(0.25)

    # আজকের লাইভ ম্যাপ ডেটা সেভ
    live_payload = {
        "date": today_str,
        "last_updated": updated_at,
        "dsos": results
    }
    with open("data/live_today.json", "w", encoding="utf-8") as f:
        json.dump(live_payload, f, ensure_ascii=False, indent=2)

    # হিস্ট্রি ফাইলে সেভ (Excel রিপোর্টের জন্য)
    history_file = f"data/history/{today_str}.json"
    history_data = []
    if os.path.exists(history_file):
        with open(history_file, "r", encoding="utf-8") as f:
            try:
                history_data = json.load(f)
            except Exception:
                history_data = []

    existing_entries = {(row.get("DSO_Wallet"), row.get("Location_Time")) for row in history_data}
    map_base = "https" + "://www.google" + ".com/maps?q="

    for item in results:
        if item.get("status") == "Active":
            entry_key = (item["wallet"], item["time"])
            if entry_key not in existing_entries:
                history_data.append({
                    "Date": today_str,
                    "DSO_Wallet": item["wallet"],
                    "Location_Time": item["time"],
                    "Nearest_Agent_Wallet": item["nearest_agent"],
                    "Agent_Shop_Name": item["shop_name"],
                    "Distance_Meters": item["distance_m"],
                    "Visit_Status": item["visit_status"],
                    "Area_Address": item["area"],
                    "Total_DSO_Events": item["total_events"],
                    "Proximity_Events": item["proximity_events"],
                    "Latitude": item["lat"],
                    "Longitude": item["lng"],
                    "Google_Maps_Link": f"{map_base}{item['lat']},{item['lng']}",
                    "Captured_At": updated_at
                })
                existing_entries.add(entry_key)

    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(history_data, f, ensure_ascii=False, indent=2)

    print(f"[{updated_at}] Processed {len(results)} DSOs.")

if __name__ == "__main__":
    main()
