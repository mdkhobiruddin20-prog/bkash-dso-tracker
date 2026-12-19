import os
import json
import time
from datetime import datetime, timezone, timedelta
import requests

# বাংলাদেশ সময় (GMT+6)
BD_TZ = timezone(timedelta(hours=6))

# আপনার ৩১টি হোয়াইটলিস্ট DSO ওয়ালেট নম্বর
DSO_WALLETS = [
    "01407065124",
    "01407065125",
    "01407065126",
    "01407065127",
    "01885968249",
    "01885968250",
    "01885968251",
    "01885968252",
    "01885968253",
    "01885968254",
    "01885968255",
    "01885968256",
    "01885968257",
    "01885968258",
    "01885968259",
    "01885968260",
    "01885968261",
    "01885968271",
    "01885968275",
    "01885968276",
    "01885968277",
    "01885968278",
    "01885968281",
    "01885968282",
    "01885968286",
    "01885968287",
    "01885968295",
    "01885968297",
    "01958174480",
    "01958174483",
    "01958174484",
]

# GitHub Secrets থেকে টোকেন ও কুকি নেওয়া হবে
BEARER_TOKEN = os.environ.get("BKASH_TOKEN", "").strip()
COOKIE_STRING = os.environ.get("BKASH_COOKIE", "").strip()

def get_headers():
    return {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9,bn;q=0.8",
        "authorization": f"Bearer {BEARER_TOKEN}",
        "content-type": "application/json",
        "cookie": COOKIE_STRING,
        "origin": "https://geo.bkash.com",
        "referer": "https://geo.bkash.com",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
    }

def fetch_dso(wallet, today_str):
    url = "https://geo.bkash.com"
    payload = {
        "query": """
        query GetDsoTrackingIndividual($dso: String!, $from: Timestamp!, $to: Timestamp!) {
          data:GetDsoTrackingIndividual(dso: $dso, from: $from, to: $to) {
            trackingData {
              dso_wallet
              longitude
              latitude
              location_time_bst:location_time
            }
          }
        }
        """,
        "variables": {
            "dso": wallet,
            "from": f"{today_str} 08:00",
            "to": f"{today_str} 20:00"
        }
    }
    try:
        res = requests.post(url, json=payload, headers=get_headers(), timeout=15)
        if res.status_code == 200:
            tracking_list = res.json().get("data", {}).get("data", {}).get("trackingData", [])
            if tracking_list:
                latest = tracking_list[-1]
                return {
                    "wallet": wallet,
                    "lat": float(latest["latitude"]),
                    "lng": float(latest["longitude"]),
                    "time": latest["location_time_bst"],
                    "status": "Active"
                }
            return {"wallet": wallet, "status": "No Data Today"}
        elif res.status_code in (401, 403):
            return {"wallet": wallet, "status": "Token Expired"}
        return {"wallet": wallet, "status": f"Error {res.status_code}"}
    except Exception as e:
        return {"wallet": wallet, "status": f"Fetch Error: {str(e)}"}

def main():
    now_bd = datetime.now(BD_TZ)
    today_str = now_bd.strftime("%Y-%m-%d")
    updated_at = now_bd.strftime("%I:%M:%S %p")

    os.makedirs("data/history", exist_ok=True)
    results = []

    for wallet in DSO_WALLETS:
        info = fetch_dso(wallet, today_str)
        info["date"] = today_str
        info["captured_at"] = updated_at
        results.append(info)
        time.sleep(0.2)

    # ১. আজকের লাইভ ডেটা সেভ (দিন বদলালে অটোমেটিক নতুন দিনের ডেটা ওভাররাইট হবে)
    live_payload = {
        "date": today_str,
        "last_updated": updated_at,
        "dsos": results
    }
    with open("data/live_today.json", "w", encoding="utf-8") as f:
        json.dump(live_payload, f, ensure_ascii=False, indent=2)

    # ২. তারিখ অনুযায়ী হিস্ট্রি ফাইলে সেভ (ডুপ্লিকেট ডেটা বাদ দিয়ে)
    history_file = f"data/history/{today_str}.json"
    history_data = []
    if os.path.exists(history_file):
        with open(history_file, "r", encoding="utf-8") as f:
            try:
                history_data = json.load(f)
            except Exception:
                history_data = []

    # ইতিমধ্যে সেভ হওয়া (DSO_Wallet + Location_Time) চেক করার সেট
    existing_entries = {(row.get("DSO_Wallet"), row.get("Location_Time")) for row in history_data}

    for item in results:
        if item.get("status") == "Active":
            entry_key = (item["wallet"], item["time"])
            if entry_key not in existing_entries:
                history_data.append({
                    "Date": today_str,
                    "DSO_Wallet": item["wallet"],
                    "Latitude": item["lat"],
                    "Longitude": item["lng"],
                    "Location_Time": item["time"],
                    "Captured_At": updated_at
                })
                existing_entries.add(entry_key)

    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(history_data, f, ensure_ascii=False, indent=2)

    print(f"[{updated_at}] ৩১ জন DSO-এর ডেটা সফলভাবে আপডেট হয়েছে।")

if __name__ == "__main__":
    main()
