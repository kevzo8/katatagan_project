$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

# Prefer the project venv (FastAPI). First run: python -m venv .venv; .venv\Scripts\pip install -r requirements.txt
$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$python = if (Test-Path -LiteralPath $venvPython) { $venvPython } else { "python" }

if (-not (Test-Path -LiteralPath "data\katatagan_demo.db")) {
    Write-Host "Building the index first..."
    & $python build_index.py
}

& $python -c "import fastapi, uvicorn" 2>$null
$hasFastApi = ($LASTEXITCODE -eq 0)

Start-Process "http://127.0.0.1:8790"
if ($hasFastApi) {
    & $python app.py        # FastAPI (preferred): adds /api/v1/docs
} else {
    Write-Host "FastAPI not installed; using the standard-library server (same UI and API)."
    & $python server.py
}
