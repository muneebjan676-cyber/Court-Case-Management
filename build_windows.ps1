$ErrorActionPreference = "Stop"

python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt

python -m PyInstaller --noconfirm --clean --windowed --name CourtCaseManagement --collect-all PySide6 --hidden-import shiboken6 --add-data "database/schema.sql;database" --add-data "database/seed.sql;database" app/main.py

if (-not (Test-Path "dist/CourtCaseManagement/CourtCaseManagement.exe")) {
    throw "Windows executable was not created."
}

Write-Host "Build completed: dist/CourtCaseManagement/CourtCaseManagement.exe"
