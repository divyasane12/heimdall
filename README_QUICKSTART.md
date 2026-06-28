# Heimdall Quickstart (Demo Run)

Minimal steps to run the updated realtime notebook flow.

## 1) Install dependencies

```bash
py -m pip install -r requirements.txt
```

## 2) Build baseline (Phase 3)

Open `heimdall_phase3_baseline_profiling.ipynb` and run:

- setup/import cells
- realtime cell (`BaselineProfilerRealTime`)
- type normally until baseline locks

Stop capture:

```python
phase3_rt.stop()
```

## 3) Train/export anomaly artifacts (Phase 4)

Open `heimdall_phase4_anomaly_detection.ipynb` and run:

- training/inference cells
- artifact export cell (creates files below)

Required artifacts:

- `heimdall_lstmae.pt`
- `heimdall_ocsvm.pkl`
- `heimdall_fusion_config.json`

## 4) Run realtime decisioning (Phase 5)

Open `heimdall_phase5_decision_layer.ipynb` and run:

- core setup cells
- realtime cell (Cell 24)
- artifact loader cell (Cell 25)

Start loop:

```python
while True:
    rt_p5.step()
    time.sleep(0.05)
```

Stop capture:

```python
rt_p5.stop_capture()
```

## 5) Optional: Phase 1 and Phase 2 realtime wrappers

- `heimdall_phase1_authentication.ipynb` -> `Phase1RealTimeProcessor`
- `heimdall_phase2_swipeformer.ipynb` -> `SwipeFormerRealTime`

Use these if you want full entry-to-behavior demo in one session.

## 6) Optional API mode

```bash
py -m uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

---

If keyboard capture does not start, run with elevated permissions and verify `pynput` is installed.
