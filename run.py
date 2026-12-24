"""KEERAWI BINGO – entry (Pydroid or Railway)"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.chdir(ROOT)

# Cloud-friendly logging
os.environ.setdefault("PYTHONUNBUFFERED", "1")

from app import main

if __name__ == "__main__":
    main()
