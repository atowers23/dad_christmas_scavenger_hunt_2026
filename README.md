# Dad's Christmas Scavenger Hunt 2026

## Phone call clue

`escape_room_call.py` rings a phone through Twilio and plays `escape_room_message_final.mp3`.

### Setup
1. Upload `escape_room_message_final.mp3` to Twilio (Functions & Assets → Assets) as **Public** and copy its URL.
2. On a trial account, verify the phone you'll call under Phone Numbers → Verified Caller IDs.
3. Set your credentials in the terminal. **Never commit them to this repo — it's public.**

Mac/Linux:
```bash
export TWILIO_ACCOUNT_SID="AC..."
export TWILIO_AUTH_TOKEN="..."
export TWILIO_FROM_NUMBER="+1YOURTWILIONUMBER"
```

Windows:
```bat
set TWILIO_ACCOUNT_SID=AC...
set TWILIO_AUTH_TOKEN=...
set TWILIO_FROM_NUMBER=+1YOURTWILIONUMBER
```

### Run
```bash
python3 escape_room_call.py --to +1PHONETOCALL --audio "https://YOUR-ASSET-URL.mp3"
```

Useful options:
- `--wait` — get ready, then press Enter to trigger the call at the right moment
- `--loop 0` — repeat the message until they hang up
- `--dry-run` — show what would be sent without calling

No extra Python packages needed.
