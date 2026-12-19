"""LUNA Local Demo Server (VS Code / Browser).

Serves the interactive 3D WASD 5m2 Earthquake & Fire room (demo/index.html)
and connects it directly to the real Python components:
  - POST /api/score     -> components/scoring_engine/dag_scorer.py
  - GET  /api/mastery   -> components/mastery_tracker/baseline_metrics.json
  - GET  /api/rag       -> data/processed/afad_rag_chunks.jsonl
  - POST /api/export    -> saves telemetry JSON to demo/exports/
"""

from __future__ import annotations
from functools import lru_cache
from urllib.parse import urlparse, parse_qs
import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = Path(__file__).resolve().parent
EXPORTS_DIR = DEMO_DIR / "exports"
RAG_CHUNKS = REPO_ROOT / "data" / "processed" / "afad_rag_chunks.jsonl"
METRICS_JSON = REPO_ROOT / "components" / "mastery_tracker" / "baseline_metrics.json"

sys.path.insert(0, str(REPO_ROOT / "components" / "scoring_engine"))
from dag_scorer import score_telemetry_session  # noqa: E402
sys.path.insert(
    0, str(REPO_ROOT / "components" / "mastery_tracker")
)

from session_tracker import (
    SessionMasteryTracker,
    fit_demo_model
)
@lru_cache(maxsize=1)
def get_demo_model():
    return fit_demo_model()


def get_saved_mastery(user_id):
    tracker = SessionMasteryTracker(get_demo_model())
    skipped_files = []

    for path in sorted(EXPORTS_DIR.glob("*.json")):
        try:
            session = json.loads(
                path.read_text(encoding="utf-8")
            )

            if session.get("user_id") != user_id:
                continue

            report = score_telemetry_session(session)

            tracker.record_session(
                report,
                session["started_at_utc"]
            )

        except (ValueError, KeyError, TypeError, OSError):
            skipped_files.append(path.name)

    result = tracker.get_mastery(user_id)
    result["skipped_files"] = skipped_files

    return result
class LunaDemoHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DEMO_DIR), **kwargs)

    def _send_json(self, payload: object, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/api/mastery":
            user_id = parse_qs(parsed.query).get(
                "user_id", ["vscode_demo_user"]
            )[0]

            payload = (
                json.loads(
                    METRICS_JSON.read_text(encoding="utf-8")
                )
                if METRICS_JSON.exists()
                else {}
            )

            payload["personal_mastery"] = get_saved_mastery(
                user_id
            )

            self._send_json(payload)
            return

        if self.path == "/api/rag":
            chunks = []
            if RAG_CHUNKS.exists():
                for line in RAG_CHUNKS.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        chunks.append(json.loads(line))
            self._send_json({"chunks": chunks})
            return

        if self.path == "/api/health":
            self._send_json({"status": "ok", "service": "luna-demo-server"})
            return

        super().do_GET()

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            self._send_json({"error": f"Invalid JSON: {exc}"}, status=400)
            return

        if self.path == "/api/score":
            try:
                report = score_telemetry_session(data, rag_chunks_path=RAG_CHUNKS)
                self._send_json(report)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if self.path == "/api/export":
            EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
            sid = str(data.get("session_id", "session")).replace("/", "_").replace("\\", "_")
            out_path = EXPORTS_DIR / f"{sid}.json"
            out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            report = score_telemetry_session(data, rag_chunks_path=RAG_CHUNKS)
            self._send_json({"saved_to": str(out_path.relative_to(REPO_ROOT)), "score_report": report})
            return

        self._send_json({"error": "Not found"}, status=404)


def run(port: int = 8787) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), LunaDemoHandler)
    print(f"[LUNA Demo] Running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[LUNA Demo] Stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    run(p)
