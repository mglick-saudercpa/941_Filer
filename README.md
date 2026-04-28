# 941 Multi-Client Form Helper

This project provides a lightweight web app you can run locally to manage **multiple clients** and prepare Form 941 line amounts quickly.

## What it does

- Stores multiple client/quarter records.
- Provides a data-entry form for common 941 wage/tax lines.
- Calculates core 941 tax lines for each client.
- Shows a review screen with balance due/overpayment preview.

> This is a preparation helper only. Review against official IRS Form 941 instructions before filing.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

## Data storage

Client data is stored in `data/clients.json`.

## Notes

- The app currently focuses on core lines (2, 3, 5a/5b/5c, 6, 8, 10, 13, 14, 15).
- Add your own fields for full Schedule B/semiweekly workflow as needed.
