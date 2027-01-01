"""Create a multi-resolution Windows ICO using the application's vector mark."""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PIL import Image

from app.branding import make_logo_pixmap

root = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(root))
app = QGuiApplication([])
png_path = root / "assets" / "court_case_management.png"
ico_path = root / "assets" / "court_case_management.ico"
pixmap = make_logo_pixmap(256, 256, include_name=False)
if not pixmap.save(str(png_path), "PNG"):
    raise RuntimeError("Could not create application icon PNG.")
with Image.open(png_path) as image:
    image.save(ico_path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"Created {ico_path}")
