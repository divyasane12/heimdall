from __future__ import annotations

import argparse
import json
import random
import time
import urllib.error
import urllib.request
from typing import Any


def _post_json(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_json(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def simulate_session(
    *,
    base_url: str,
    user_id: str,
    session_id: str,
    events: int,
    profile: str,
    trusted_signal: bool,
) -> None:
    """
    Send synthetic keydown/keyup stream to realtime trainer.
    profile:
      - normal: closer to baseline (lower risk)
      - anomalous: far from baseline (higher risk)
    """
    key_choices = list("asdfjkl;qweruiopzxcvbnm")
    now_ms = time.time() * 1000.0
    scored_count = 0
    updated_count = 0

    for i in range(events):
        key = random.choice(key_choices)
        if profile == "normal":
            dwell = random.uniform(70, 110)
            flight = random.uniform(95, 155)
        else:
            dwell = random.uniform(180, 280)
            flight = random.uniform(15, 50)

        down_ts = now_ms
        up_ts = down_ts + dwell
        next_ts = up_ts + flight

        down_payload = {
            "user_id": user_id,
            "session_id": session_id,
            "event_type": "keydown",
            "key": key,
            "ts": down_ts,
            "trusted_signal": trusted_signal,
        }
        up_payload = {
            "user_id": user_id,
            "session_id": session_id,
            "event_type": "keyup",
            "key": key,
            "ts": up_ts,
            "trusted_signal": trusted_signal,
        }

        try:
            _post_json(f"{base_url}/event", down_payload)
            res = _post_json(f"{base_url}/event", up_payload)
        except urllib.error.URLError as exc:
            print(f"[error] could not connect to server: {exc}")
            return

        if res.get("status") == "scored":
            scored_count += 1
            if res.get("updated"):
                updated_count += 1
            print(
                f"[{i + 1:03d}] risk={res.get('risk')} "
                f"updated={res.get('updated')} "
                f"samples={res.get('profile', {}).get('sample_count')}"
            )

        now_ms = next_ts

    print("\n--- simulation done ---")
    print(f"scored windows: {scored_count}")
    print(f"profile updates: {updated_count}")

    profile_res = _get_json(f"{base_url}/profile/{user_id}")
    print("\nCurrent profile:")
    print(json.dumps(profile_res, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate realtime typing events for Heimdall server.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--user-id", default="user_001")
    parser.add_argument("--session-id", default="sess_sim_001")
    parser.add_argument("--events", type=int, default=120, help="number of keydown/keyup pairs")
    parser.add_argument("--profile", choices=["normal", "anomalous"], default="normal")
    parser.add_argument("--trusted-signal", action="store_true", help="force trusted online updates")
    args = parser.parse_args()

    simulate_session(
        base_url=args.base_url.rstrip("/"),
        user_id=args.user_id,
        session_id=args.session_id,
        events=max(10, args.events),
        profile=args.profile,
        trusted_signal=args.trusted_signal,
    )


if __name__ == "__main__":
    main()

