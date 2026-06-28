from __future__ import annotations

import json
import math
import threading
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Optional


@dataclass
class BaselineProfile:
    user_id: str
    mu_dwell: float = 90.0
    sigma_dwell: float = 15.0
    mu_flight: float = 130.0
    sigma_flight: float = 25.0
    adaptation_rate: float = 0.08
    sample_count: int = 0
    updated_at: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["updated_at"] = self.updated_at or time.time()
        return out


class ProfileStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, user_id: str) -> Path:
        safe = "".join(ch for ch in user_id if ch.isalnum() or ch in ("_", "-")) or "user"
        return self.root / f"{safe}.json"

    def load(self, user_id: str) -> BaselineProfile:
        p = self.path_for(user_id)
        if not p.exists():
            return BaselineProfile(user_id=user_id)
        data = json.loads(p.read_text(encoding="utf-8"))
        return BaselineProfile(**data)

    def save(self, profile: BaselineProfile) -> None:
        p = self.path_for(profile.user_id)
        p.write_text(json.dumps(profile.to_dict(), indent=2), encoding="utf-8")


class SessionBuffer:
    """
    Per-session incremental feature builder.
    Keeps keydown/keyup timing and emits lightweight windows.
    """

    def __init__(self, window_size: int = 24):
        self.window_size = window_size
        self.last_key_down_ts: Optional[float] = None
        self.last_key_up_ts: Optional[float] = None
        self.open_keys: dict[str, float] = {}
        self.dwell: list[float] = []
        self.flight: list[float] = []

    def ingest(self, event: dict[str, Any]) -> Optional[dict[str, float]]:
        etype = str(event.get("event_type", "")).lower()
        ts = float(event.get("ts", time.time() * 1000.0))
        key = str(event.get("key", ""))

        if etype == "keydown":
            self.open_keys[key] = ts
            if self.last_key_up_ts is not None:
                self.flight.append(max(0.0, ts - self.last_key_up_ts))
            self.last_key_down_ts = ts
        elif etype == "keyup":
            start = self.open_keys.pop(key, None)
            if start is not None:
                self.dwell.append(max(0.0, ts - start))
            self.last_key_up_ts = ts

        if len(self.dwell) >= self.window_size and len(self.flight) >= self.window_size:
            dw = self.dwell[-self.window_size :]
            fl = self.flight[-self.window_size :]
            return {
                "mean_dwell": sum(dw) / len(dw),
                "mean_flight": sum(fl) / len(fl),
            }
        return None


def _zscore(x: float, mu: float, sigma: float) -> float:
    s = max(sigma, 1e-6)
    return abs((x - mu) / s)


class OnlineRiskAndTrainer:
    def __init__(self, store: ProfileStore):
        self.store = store
        self._profiles: dict[str, BaselineProfile] = {}
        self._sessions: dict[str, SessionBuffer] = {}
        self._lock = threading.Lock()

    def _profile(self, user_id: str) -> BaselineProfile:
        if user_id not in self._profiles:
            self._profiles[user_id] = self.store.load(user_id)
        return self._profiles[user_id]

    def _session(self, session_id: str) -> SessionBuffer:
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionBuffer()
        return self._sessions[session_id]

    def ingest_event(
        self,
        *,
        user_id: str,
        session_id: str,
        event: dict[str, Any],
        trusted_signal: bool = False,
    ) -> dict[str, Any]:
        """
        Realtime scoring + online baseline adaptation.
        trusted_signal=True can come from MFA success/device trust.
        """
        with self._lock:
            prof = self._profile(user_id)
            buf = self._session(session_id)
            feat = buf.ingest(event)
            if feat is None:
                return {
                    "status": "buffering",
                    "risk": None,
                    "updated": False,
                    "profile_samples": prof.sample_count,
                }

            z_d = _zscore(feat["mean_dwell"], prof.mu_dwell, prof.sigma_dwell)
            z_f = _zscore(feat["mean_flight"], prof.mu_flight, prof.sigma_flight)
            risk = max(0.0, min(1.0, 1.0 - math.exp(-(0.55 * z_d + 0.45 * z_f))))

            # Train only on trusted/low-risk windows to avoid poisoning.
            should_update = trusted_signal or risk < 0.35
            if should_update:
                a = prof.adaptation_rate
                old_mu_d, old_mu_f = prof.mu_dwell, prof.mu_flight
                prof.mu_dwell = (1.0 - a) * prof.mu_dwell + a * feat["mean_dwell"]
                prof.mu_flight = (1.0 - a) * prof.mu_flight + a * feat["mean_flight"]

                # Simple online sigma adaptation (EMA of absolute deviation)
                dev_d = abs(feat["mean_dwell"] - old_mu_d)
                dev_f = abs(feat["mean_flight"] - old_mu_f)
                prof.sigma_dwell = max(3.0, (1.0 - a) * prof.sigma_dwell + a * dev_d)
                prof.sigma_flight = max(3.0, (1.0 - a) * prof.sigma_flight + a * dev_f)
                prof.sample_count += 1
                prof.updated_at = time.time()
                self.store.save(prof)

            return {
                "status": "scored",
                "risk": round(risk, 4),
                "updated": should_update,
                "features": feat,
                "profile": {
                    "mu_dwell": round(prof.mu_dwell, 3),
                    "mu_flight": round(prof.mu_flight, 3),
                    "sigma_dwell": round(prof.sigma_dwell, 3),
                    "sigma_flight": round(prof.sigma_flight, 3),
                    "sample_count": prof.sample_count,
                },
            }

    def get_profile(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            return self._profile(user_id).to_dict()

    def reset_session(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

