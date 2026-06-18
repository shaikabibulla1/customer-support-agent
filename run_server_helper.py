import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

port = 18080
project_root = Path.cwd()
log_path = project_root / ".google-agents-cli" / "run_server.log"
pid_path = project_root / ".google-agents-cli" / "run_server.json"

log_path.parent.mkdir(exist_ok=True)
log_file = open(log_path, "a", encoding="utf-8")
proc = subprocess.Popen(
    [
        "uv",
        "run",
        "adk",
        "api_server",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--reload_agents",
        ".",
    ],
    stdout=log_file,
    stderr=log_file,
    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
)

now = datetime.now(UTC).isoformat()
data = {
    "pid": proc.pid,
    "port": port,
    "started_at": now,
    "last_activity": now,
    "trace_to_cloud": False,
}
pid_path.write_text(json.dumps(data, indent=2) + "\n")
print(f"Started server on port {port} with PID {proc.pid}")
