import csv
import math
from datetime import datetime
from pathlib import Path

from bkt_model import BKTMasteryTracker, update_mastery


REPO_ROOT = Path(__file__).resolve().parents[2]


def fit_demo_model():
    path = (
        REPO_ROOT / "data" / "samples"
        / "mock_kt_interactions.csv"
    )

    with path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    users = sorted({r["user_id"] for r in rows})
    train_users = set(users[:int(len(users) * 0.8)])

    train_rows = [
        r for r in rows if r["user_id"] in train_users
    ]

    return BKTMasteryTracker().fit(train_rows)


class SessionMasteryTracker:

    def __init__(self, model):
        self.model = model
        self.sessions = {}

    def record_session(self, report, started_at_utc):
        user_id = report["user_id"]
        session_id = report["session_id"]

        if not user_id or not session_id:
            raise ValueError("Missing user or session ID")

        started = datetime.fromisoformat(
            started_at_utc.replace("Z", "+00:00")
        )

        if started.tzinfo is None:
            raise ValueError("Session timestamp requires a timezone")

        observations = {}

        for item in report["skill_observations"]:
            skill = item["skill_id"]
            correct = item["correct"]

            if (
                skill not in self.model.skill_params
                or correct not in (0, 1)
                or skill in observations
            ):
                raise ValueError("Invalid skill observation")

            observations[skill] = int(correct)

        self.sessions[(user_id, session_id)] = (
            started,
            observations
        )

        return self.get_mastery(user_id)

    def get_mastery(self, user_id, as_of_utc=None):
        mastery = {
            skill: params.p_init
            for skill, params in self.model.skill_params.items()
        }

        counts = dict.fromkeys(mastery, 0)
        last_seen = {}

        history = sorted(
            (started, sid, observations)
            for (uid, sid), (started, observations)
            in self.sessions.items()
            if uid == user_id
        )

        for started, _, observations in history:
            for skill, correct in observations.items():
                params = self.model.skill_params[skill]
                # S4 SLR: Ebbinghaus spaced-repetition forgetting decay across multi-day gaps
                if skill in last_seen:
                    gap_days = max(0.0, (started - last_seen[skill]).total_seconds() / 86400.0)
                    if gap_days > 1.0:
                        lam = 0.045 / (1.0 + 0.35 * counts[skill])
                        retention = math.exp(-lam * (gap_days - 1.0))
                        mastery[skill] = params.p_init + (mastery[skill] - params.p_init) * retention

                mastery[skill] = update_mastery(
                    mastery[skill],
                    correct,
                    params
                )
                counts[skill] += 1
                last_seen[skill] = started

        # Optional forward forgetting risk projection as of `as_of_utc`
        forgetting_risk = {}
        ref_time = None
        if as_of_utc is not None:
            ref_time = (
                datetime.fromisoformat(as_of_utc.replace("Z", "+00:00"))
                if isinstance(as_of_utc, str)
                else as_of_utc
            )
        elif history:
            ref_time = history[-1][0]

        for skill, params in self.model.skill_params.items():
            if skill in last_seen and ref_time is not None:
                gap_days = max(0.0, (ref_time - last_seen[skill]).total_seconds() / 86400.0)
                if gap_days > 1.0:
                    lam = 0.045 / (1.0 + 0.35 * counts[skill])
                    retention = math.exp(-lam * (gap_days - 1.0))
                    decayed = params.p_init + (mastery[skill] - params.p_init) * retention
                    forgetting_risk[skill] = round(max(0.0, mastery[skill] - decayed), 4)
                    if as_of_utc is not None:
                        mastery[skill] = decayed
                else:
                    forgetting_risk[skill] = 0.0
            else:
                forgetting_risk[skill] = 0.0

        return {
            "user_id": user_id,
            "session_count": len(history),
            "mastery_by_skill": {
                k: round(v, 4)
                for k, v in mastery.items()
            },
            "observations_by_skill": counts,
            "forgetting_risk_by_skill": forgetting_risk,
        }