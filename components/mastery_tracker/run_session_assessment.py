import argparse
import json
import sys
from pathlib import Path

from session_tracker import (
    SessionMasteryTracker,
    fit_demo_model
)


REPO_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0, str(REPO_ROOT / "components" / "scoring_engine")
)

from dag_scorer import score_telemetry_session


DEFAULT_SAMPLES = [
    REPO_ROOT / "data/samples/earthquake_session_sample.json",
    REPO_ROOT / "data/samples/fire_session_sample.json",
]


def assess_sessions(sessions):
    tracker = SessionMasteryTracker(fit_demo_model())
    unique_sessions = {}
    reports = []
    users = set()

    for session in sessions:
        if session.get("schema_version") != "1.0.0":
            raise ValueError("Unsupported telemetry schema version")

        key = (session["user_id"], session["session_id"])
        unique_sessions[key] = session

    for session in unique_sessions.values():
        report = score_telemetry_session(session)

        tracker.record_session(
            report,
            session["started_at_utc"]
        )

        reports.append(report)
        users.add(session["user_id"])

    return {
        "model": "DAG Scoring Engine + BKT Mastery Tracker",
        "training_source": "mock_kt_interactions.csv",
        "sessions": reports,
        "personal_mastery": [
            tracker.get_mastery(user_id)
            for user_id in sorted(users)
        ]
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--output", type=Path)

    args = parser.parse_args()
    paths = args.files or DEFAULT_SAMPLES

    sessions = [
        json.loads(path.read_text(encoding="utf-8-sig"))
        for path in paths
    ]

    result = assess_sessions(sessions)

    output = json.dumps(
        result, indent=2, ensure_ascii=False
    )

    if args.output:
        args.output.write_text(output, encoding="utf-8")

    print(output)


if __name__ == "__main__":
    main()