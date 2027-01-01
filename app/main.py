"""
د محکمې د دوسیو مدیریت
Main Application Entry Point
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main():
    print("د محکمې د دوسیو مدیریت سیستم")
    print("سیستم په بریالیتوب پیل شو.")


if __name__ == "__main__":
    main()
