$env:MODE = "development"
$env:PROMETHEUS_URL = "http://localhost:9090"
$env:POLL_INTERVAL_SEC = "30"
$env:OUTPUT_DIR = "$PSScriptRoot\output"

& "$PSScriptRoot\venv\Scripts\python.exe" `
  "$PSScriptRoot\app.py"
