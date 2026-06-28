# Heimdall

Heimdall is a research/demo project for continuous authentication and behavioral security. It includes phase-based notebooks, realtime FastAPI utilities, dashboard assets, baseline templates, and exported model artifacts.

## Quickstart

See [README_QUICKSTART.md](README_QUICKSTART.md) for the notebook flow and [README_REALTIME.md](README_REALTIME.md) for realtime mode.

## Install

```bash
pip install -r requirements.txt
```

## Run API Mode

```bash
uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```
