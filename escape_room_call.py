#!/usr/bin/env python3
"""
Escape room phone call: rings a phone and plays your recorded message via Twilio.

No extra packages needed (Python 3.8+ standard library only).

SETUP (one time)
  1. Sign up at twilio.com and get a Twilio phone number.
  2. From the Twilio Console, copy your Account SID and Auth Token.
  3. Upload your recording somewhere Twilio can reach it with a public URL.
     Easiest: Console -> Functions & Assets -> Assets -> upload the .mp3/.wav,
     set it to Public, and copy its URL.
  4. Set these environment variables (or fill in the defaults below):
       TWILIO_ACCOUNT_SID   = ACxxxxxxxx...
       TWILIO_AUTH_TOKEN    = your auth token
       TWILIO_FROM_NUMBER   = your Twilio number, e.g. +15125550100
       CALL_TO_NUMBER       = the phone to ring,  e.g. +15125550199
       AUDIO_URL            = https://.../your-message.mp3

USAGE
  python escape_room_call.py              # call right now
  python escape_room_call.py --wait       # game-master mode: press Enter to trigger the call
  python escape_room_call.py --loop 2     # play the message twice
  python escape_room_call.py --dry-run    # show what would be sent, without calling
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from xml.sax.saxutils import escape

# ---- Fill these in, or set them as environment variables -------------------
ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
FROM_NUMBER = os.environ.get("TWILIO_FROM_NUMBER", "")   # your Twilio number
TO_NUMBER = os.environ.get("CALL_TO_NUMBER", "")         # the phone to ring
AUDIO_URL = os.environ.get("AUDIO_URL", "")              # public link to your recording
# -----------------------------------------------------------------------------

API_BASE = "https://api.twilio.com/2010-04-01"


def build_twiml(audio_url: str, loop: int, pause_before: int) -> str:
    """The instructions Twilio follows once the phone is answered."""
    pause = f'<Pause length="{pause_before}"/>' if pause_before > 0 else ""
    return (
        "<Response>"
        f"{pause}"
        f'<Play loop="{loop}">{escape(audio_url)}</Play>'
        "<Hangup/>"
        "</Response>"
    )


def twilio_request(method: str, path: str, data: dict | None = None) -> dict:
    url = f"{API_BASE}/Accounts/{ACCOUNT_SID}/{path}"
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method)
    token = base64.b64encode(f"{ACCOUNT_SID}:{AUTH_TOKEN}".encode()).decode()
    req.add_header("Authorization", f"Basic {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        try:
            info = json.loads(detail)
            msg = f"Twilio error {info.get('code')}: {info.get('message')}\n  More info: {info.get('more_info')}"
        except json.JSONDecodeError:
            msg = f"HTTP {e.code}: {detail}"
        sys.exit(msg)


def place_call(to: str, twiml: str, ring_timeout: int) -> dict:
    return twilio_request(
        "POST",
        "Calls.json",
        {"To": to, "From": FROM_NUMBER, "Twiml": twiml, "Timeout": str(ring_timeout)},
    )


def watch_call(call_sid: str) -> None:
    """Print status changes until the call ends."""
    last = None
    final = {"completed", "busy", "failed", "no-answer", "canceled"}
    while True:
        status = twilio_request("GET", f"Calls/{call_sid}.json").get("status")
        if status != last:
            print(f"  status: {status}")
            last = status
        if status in final:
            return
        time.sleep(2)


def main() -> None:
    p = argparse.ArgumentParser(description="Ring a phone and play a recorded message.")
    p.add_argument("--to", default=TO_NUMBER, help="Number to call, E.164 format (+1...)")
    p.add_argument("--audio", default=AUDIO_URL, help="Public URL of the .mp3/.wav")
    p.add_argument("--loop", type=int, default=1, help="Times to play the message (0 = repeat until hang-up)")
    p.add_argument("--pause", type=int, default=1, help="Seconds of silence after pickup before playing")
    p.add_argument("--ring", type=int, default=30, help="Seconds to let it ring before giving up")
    p.add_argument("--wait", action="store_true", help="Wait for Enter before calling (game-master trigger)")
    p.add_argument("--no-watch", action="store_true", help="Don't follow the call status")
    p.add_argument("--dry-run", action="store_true", help="Print the request without calling")
    args = p.parse_args()

    missing = [n for n, v in {
        "TWILIO_ACCOUNT_SID": ACCOUNT_SID, "TWILIO_AUTH_TOKEN": AUTH_TOKEN,
        "TWILIO_FROM_NUMBER": FROM_NUMBER, "--to / CALL_TO_NUMBER": args.to,
        "--audio / AUDIO_URL": args.audio,
    }.items() if not v]
    if missing and not args.dry_run:
        sys.exit("Missing settings: " + ", ".join(missing))

    twiml = build_twiml(args.audio, args.loop, args.pause)

    if args.dry_run:
        print("Would POST to:", f"{API_BASE}/Accounts/{ACCOUNT_SID or 'AC...'}/Calls.json")
        print("  To:   ", args.to or "(not set)")
        print("  From: ", FROM_NUMBER or "(not set)")
        print("  Twiml:", twiml)
        return

    if args.wait:
        input(f"Ready. Press Enter to call {args.to} ...")

    call = place_call(args.to, twiml, args.ring)
    print(f"Calling {args.to} (call SID {call.get('sid')})")
    if not args.no_watch:
        watch_call(call["sid"])


if __name__ == "__main__":
    main()
