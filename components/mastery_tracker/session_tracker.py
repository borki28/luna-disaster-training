import csv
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

    def get_mastery(self, user_id):
        mastery = {
            skill: params.p_init
            for skill, params in self.model.skill_params.items()
        }

        counts = dict.fromkeys(mastery, 0)

        history = sorted(
            (started, sid, observations)
            for (uid, sid), (started, observations)
            in self.sessions.items()
            if uid == user_id
        )

        for _, _, observations in history:
            for skill, correct in observations.items():
                mastery[skill] = update_mastery(
                    mastery[skill],
                    correct,
                    self.model.skill_params[skill]
                )

                counts[skill] += 1

        return {
            "user_id": user_id,
            "session_count": len(history),
            "mastery_by_skill": {
                k: round(v, 4)
                for k, v in mastery.items()
            },
            "observations_by_skill": counts
        }