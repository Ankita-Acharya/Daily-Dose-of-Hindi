#!/usr/bin/env python3
"""
Hindi_word_bot.py
Send "word of the day" from Google Sheets to Telegram on schedule.
Supports a --once arg to send immediately for testing.
"""
import os
import argparse
import random
import time
import logging
from datetime import datetime

import gspread
from google.oauth2.service_account import Credentials
from telegram import Bot
import schedule

import asyncio
from telegram import Bot

# logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# Config via env
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")          # string or number
CREDENTIALS_FILE = os.getenv("CREDENTIALS_FILE", "credentials.json")
SPREADSHEET_NAME = os.getenv("SPREADSHEET_NAME", "HindiWords")
SHEET_WORKSHEET = os.getenv("SHEET_WORKSHEET", None)  # default first sheet when None
SEND_TIME = os.getenv("SEND_TIME", "09:00")  # daily time HH:MM, container local tz

if not BOT_TOKEN or not CHAT_ID:
    logger.error("BOT_TOKEN and CHAT_ID must be set via environment variables.")
    raise SystemExit(1)

bot = Bot(token=BOT_TOKEN)

# Google Sheets auth and client
def get_sheet_client():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets.readonly",
        "https://www.googleapis.com/auth/drive.readonly",
    ]
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scopes)
    client = gspread.authorize(creds)
    return client

def fetch_all_rows():
    client = get_sheet_client()
    spreadsheet = client.open(SPREADSHEET_NAME)
    worksheet = spreadsheet.sheet1 if not SHEET_WORKSHEET else spreadsheet.worksheet(SHEET_WORKSHEET)
    records = worksheet.get_all_records()  # list of dicts
    logger.info("Fetched %d rows from sheet '%s'", len(records), SPREADSHEET_NAME)
    return records

def choose_word_by_day(rows):
    if not rows:
        return None
    # deterministic selection based on day of year so it rotates predictably:
    index = datetime.now().timetuple().tm_yday % len(rows)
    return rows[index]

def format_message(row):
    # expect keys: word, meaning, example, audio (case-insensitive)
    # normalize keys
    def get(k):
        for candidate in (k, k.capitalize(), k.lower()):
            if candidate in row and row[candidate]:
                return row[candidate]
        return None

    word = row.get("word") or row.get("Word") or row.get("WORD") or row.get("word".lower())
    meaning = row.get("meaning") or row.get("Meaning") or ""
    example = row.get("example") or row.get("Example") or ""
    audio = row.get("audio") or row.get("Audio") or ""

    # Build a markdown message
    text_lines = [
        "*Word of the Day!*",
        "",
        f"🗣  *{word}*" if word else "",
        f"📖 Meaning: {meaning}" if meaning else "",
        f"💬 Example: {example}" if example else "",
    ]
    if audio:
        text_lines.append(f"🎧 [Listen here]({audio})")

    # filter empty lines
    return "\n".join([l for l in text_lines if l])

async def send_message_async(message):
    bot = Bot(token=BOT_TOKEN)
    await bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="Markdown")

def send_message(message):
    asyncio.run(send_message_async(message))

# def send_message(message):
#     try:
#         logger.info("Sending message to chat_id=%s", CHAT_ID)
#         bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="Markdown")
#         logger.info("Message sent.")
#     except Exception as e:
#         logger.exception("Failed to send message: %s", e)

def job_send_daily_word():
    rows = fetch_all_rows()
    row = choose_word_by_day(rows)
    if not row:
        send_message("No words found in Google Sheet.")
        return
    msg = format_message(row)
    send_message(msg)

def main(args):
    if args.once:
        logger.info("Running once (immediate send).")
        job_send_daily_word()
        return

    # schedule daily at SEND_TIME (HH:MM)
    schedule_time = SEND_TIME.strip()
    logger.info("Scheduling daily job at %s (container timezone)", schedule_time)
    schedule.every().day.at(schedule_time).do(job_send_daily_word)

    # run forever
    logger.info("Scheduler started. Waiting...")
    while True:
        schedule.run_pending()
        time.sleep(30)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Run the job once and exit (helpful for testing)")
    args = parser.parse_args()
    main(args)
