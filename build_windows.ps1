$ErrorActionPreference = "Stop"

python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
python tools/create_windows_icon.py

python -m PyInstaller --noconfirm --clean --windowed --name CourtCaseManagement --icon assets/court_case_management.ico --add-data "assets/court_scale.svg;assets" --collect-all PySide6 --hidden-import shiboken6 --add-data "database/schema.sql;database" --add-data "database/seed.sql;database" app/main.py

if (-not (Test-Path "dist/CourtCaseManagement/CourtCaseManagement.exe")) {
    throw "Windows executable was not created."
}

Write-Host "Build completed: dist/CourtCaseManagement/CourtCaseManagement.exe"
