# Heimdall Realtime Guide

This document covers the current real-time flow after the latest updates across:

- `heimdall_phase1_authentication.ipynb`
- `heimdall_phase2_swipeformer.ipynb`
- `heimdall_phase3_baseline_profiling.ipynb`
- `heimdall_phase4_anomaly_detection.ipynb`
- `heimdall_phase5_decision_layer.ipynb`

It also remains compatible with the optional FastAPI realtime server (`server.py`).

---

## What is now real-time

- **Phase 1**: streaming login-attempt processor (`Phase1RealTimeProcessor`)
- **Phase 2**: streaming swipe verification wrapper (`SwipeFormerRealTime`)
- **Phase 3**: live keyboard baseline profiler (`BaselineProfilerRealTime`)
- **Phase 4**: live keystroke anomaly scoring (`HeimdallRealTimeRunner`)
- **Phase 5**: live decision loop (`HeimdallPhase5RealTime`)

All new realtime cells preserve feature ordering and threshold behavior from their phase logic.

---

## Install

```bash
py -m pip install -r requirements.txt
```

> If global key capture fails, run your notebook/session with elevated permissions.

---

## Notebook-first realtime workflow (recommended)

### 1) Phase 3 baseline capture
Run the realtime cell in `heimdall_phase3_baseline_profiling.ipynb`:

- starts keyboard hook capture via `pynput`
- continuously feeds `BaselineProfiler.on_keydown/on_keyup`
- locks baseline when stability threshold is met

Stop with:

```python
phase3_rt.stop()
```

### 2) Phase 4 realtime scoring
Run the realtime cell in `heimdall_phase4_anomaly_detection.ipynb`:

- captures keystrokes
- extracts the exact 10-D Phase 4 feature schema
- calls `pipeline.analyze(fv)` in rolling windows

Loop:

```python
while True:
    rt.step()
    time.sleep(0.05)
```

### 3) Phase 5 realtime decisioning
Run realtime cells in `heimdall_phase5_decision_layer.ipynb`:

- Cell 24: realtime event-to-decision loop
- Cell 25: load Phase 4 artifacts for standalone scoring

Artifacts expected in working directory:

- `heimdall_lstmae.pt`
- `heimdall_ocsvm.pkl`
- `heimdall_fusion_config.json`

Loop:

```python
while True:
    rt_p5.step()
    time.sleep(0.05)
```

Stop with:

```python
rt_p5.stop_capture()
```

---

## Optional API/server mode

You can still run the FastAPI realtime trainer:

```bash
py -m uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

Available endpoints (legacy server flow):

- `GET /health`
- `POST /event`
- `GET /profile/{user_id}`
- `POST /session/{session_id}/reset`

---

## Safety rules (online learning)

Learning/update components should only update from safe observations:

- low risk windows (for example `< 0.30` / configured threshold), or
- explicit trusted signal after successful challenge/MFA

This reduces model-poisoning risk.

---

## Data and model files

- Realtime profile state (server mode): `realtime_state/profiles/<user_id>.json`
- Phase 4 model artifacts:
  - `heimdall_lstmae.pt`
  - `heimdall_ocsvm.pkl`
  - `heimdall_fusion_config.json`

---

## Troubleshooting

- **`ImportError: pynput`**
  - Install requirements again.
- **No key events captured**
  - Run with elevated permissions / ensure OS allows global input hooks.
- **Phase 5 says artifact missing**
  - Re-run Phase 4 artifact export cell or place files in current working directory.

