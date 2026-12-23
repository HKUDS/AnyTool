# AnyTool Local Server (Desktop Version)

## 1. Introduction

The AnyTool Local Server is a **lightweight, cross-platform** Flask service that launches on the host workstation and exposes a uniform HTTP interface for controlling the native desktop environment. By translating REST calls into deterministic GUI actions—mouse and keyboard synthesis, window management, screenshot capture, file I/O—it enables higher-level AnyTool agents to interact with real software instead of simulated environments.

**Supported platforms:** Windows 10/11, macOS 11+ (Intel & Apple Silicon) and mainstream Linux distributions (X11/Wayland).

## 2. System Architecture

* **PlatformAdapter** abstracts OS-specific primitives (Windows, macOS, Linux).
* **Accessibility Helper** queries the UI accessibility tree for semantic information.
* **Screenshot Helper** captures full or partial screenshots (PNG).
* **Recorder** streams screen recordings for offline analysis.
* **Health / Feature Checker** validates runtime capabilities and permissions.

## 3. REST Endpoints

| Path | Method | Semantics |
|------|--------|-----------|
| `/` | GET | Liveness probe |
| `/platform` | GET | Return host OS metadata |
| `/execute` | POST | Run a command on the host |
| `/execute_with_verification` | POST | Run a command and check for a window or a successful verification command |
| `/run_python` | POST | Run Python on the host |
| `/run_bash_script` | POST | Run shell script (optional conda activation) |
| `/screenshot` | GET | Return PNG screenshot (full or ROI) |
| `/cursor_position` | GET | Current mouse coordinates |
| `/screen_size` | GET/POST | Query or set virtual screen resolution |
| `/list_directory` | POST | List directory contents |

*see* `main.py` *for ~20 additional endpoints.*

### Command verification

Both `/execute_with_verification` and `/setup/execute_with_verification` accept
`verification.command_success`. The server retries the check until it exits with
code zero or the wait time expires. This example creates a file on Linux or
macOS and checks that it exists.

```json
{
  "command": ["touch", "report final.pdf"],
  "verification": {"command_success": ["test", "-f", "report final.pdf"]}
}
```

Use an argument array for literal values, including paths and shell operators.
A string such as `test -f "report final.pdf"` also works. The top-level `shell`
flag only applies to the main command. The server runs the check directly with
`shell=False`. Empty checks, malformed quotes, pipelines, command chains and
redirections in command strings return HTTP 400 before the main command runs.

Only allow trusted clients to reach this server. They can choose which programs
to run with the server's permissions.

## 4. Setup & Launch

> [!NOTE]  
> python=3.12  
> Accessibility / screen-record permissions (macOS: *System Settings ▸ Privacy & Security*).

### Dependency Installation
```bash
cd anytool/local_server
pip install -r requirements.txt
```

### Launching the Server
*Python entry point*
```bash
python -m anytool.local_server.main \
       --host 127.0.0.1 --port 5000   # flags optional; defaults read from config.json
```

*Bash helper script*
```bash
./run.sh              # reads config.json then starts the service
```

Press `Ctrl+C` at any time to gracefully stop the server.

---

## 5. Configuration
Runtime options live in `config.json`:
```json
{
  "server": {
    "host": "127.0.0.1",    // listening address (0.0.0.0 for all interfaces)
    "port": 5000,           // default port
    "debug": false          // verbose Flask logs
  }
}
```