# JXE Glory

Free Fire BR rank glory automation panel built with Python and aiohttp.

## Run

```bash
pip install -r requirements.txt
python3 app.py
```

The server listens on port `25573` by default. Set `PORT` to use another
port.

## Public API

The panel exposes two unauthenticated JSON endpoints:

```text
POST /api/v1/launch
GET  /api/v1/info
```

Launch body:

```json
{"guild_id":"1234567890","count":4,"region":"IND"}
```

Runtime JSON files contain local accounts, devices, tokens, and state. They
are intentionally ignored and must be supplied or generated on the host.
