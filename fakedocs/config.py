"""Settings shared by all modules, so there is one place to change them."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

SEED = 2026                      # same seed -> same documents
AS_OF = date(2026, 12, 28)       # "today" for overdue / balance answers
VAT_RATE = Decimal("0.10")

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PDF_DIR = DATA_DIR / "pdfs"
FONT_DIR = ROOT / "assets" / "fonts"


def money(value):
    """Round to 3 places (1 dinar = 1000 fils). Decimal, because float loses fils."""
    return Decimal(value).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
