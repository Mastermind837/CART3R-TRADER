# CART3R MT5 bridge deployment notes

## Architecture
Android APK -> HTTPS relay (this FastAPI service) <- MT5 Expert Advisor
The MT5 desktop terminal must run on a Windows PC/VPS logged into the broker.
The Android phone does not run the MT5 terminal or broker execution engine.

## Run for local development
Python 3.11+
  python -m venv .venv
  source .venv/bin/activate  # Windows: .venv\Scripts\activate
  pip install -r requirements.txt
  export CART3R_APP_TOKEN="$(python -c 'import secrets;print(secrets.token_urlsafe(48))')"
  export CART3R_EA_TOKEN="$(python -c 'import secrets;print(secrets.token_urlsafe(48))')"
  uvicorn app:app --host 127.0.0.1 --port 8000

Production: put behind a correctly configured HTTPS reverse proxy, firewall the origin,
use separate long random APP and EA tokens, rotate tokens, add persistent database/queue,
rate limiting, audit logging, and monitoring. Do not expose plain HTTP to the internet.
The in-memory queue resets on restart and is a development scaffold only.

## MT5 setup
1. Compile CART3R_MT5_Bridge.mq5 in MetaEditor.
2. In MT5: Tools > Options > Expert Advisors, allow WebRequest for the exact HTTPS relay origin.
3. Attach the EA to one chart.
4. Set RelayBaseUrl and EaBearerToken.
5. Leave EnableLiveTrading=false while testing connectivity and reports.
6. Check MT5 Experts and Journal tabs.

## Live account warning
This integration supports an MT5 live account technically, but the EA defaults to
EnableLiveTrading=false, paused=true, with tight example exposure caps. Do not enable
live trading until broker symbol names, contract specifications, volume steps, stop
distances, margin requirements, execution modes, and account permissions are verified.
The EA is a starter bridge, not a certified risk system. Stop/close commands are best
effort and cannot guarantee fills during outages or market closure.
