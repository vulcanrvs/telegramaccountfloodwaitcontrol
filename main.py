import os
import csv
import json
from datetime import datetime

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.errors import FloodWaitError

load_dotenv()

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_NAME = os.environ.get("SESSION_NAME", "session")

REPORT_DIR = "reports"
os.makedirs(REPORT_DIR, exist_ok=True)

def now_iso():
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def write_json(report: dict):
    path = os.path.join(REPORT_DIR, "last_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

def append_csv(report: dict):
    path = os.path.join(REPORT_DIR, "history.csv")
    file_exists = os.path.exists(path)
    fieldnames = ["timestamp", "status", "flood_wait_seconds", "note"]
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            w.writeheader()
        w.writerow({k: report.get(k, "") for k in fieldnames})

async def check_floodwait(client: TelegramClient) -> dict:
    ts = now_iso()

    try:
        # Zararsız/ufak istekler: kimliğini al, 1 sohbet çek
        await client.get_me()
        await client.get_dialogs(limit=1)

        report = {
            "timestamp": ts,
            "status": "OK",
            "flood_wait_seconds": 0,
            "note": "No FloodWait encountered on minimal calls."
        }
        return report

    except FloodWaitError as e:
        # e.seconds: beklemen gereken süre
        report = {
            "timestamp": ts,
            "status": "FLOOD_WAIT",
            "flood_wait_seconds": int(e.seconds),
            "note": "Rate limit hit. Back off and retry later."
        }
        return report

async def main():
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    await client.start()  # İlk çalıştırmada telefon kodu ister (kendi hesabın için)

    report = await check_floodwait(client)

    write_json(report)
    append_csv(report)

    print("Report:", report)

    await client.disconnect()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
