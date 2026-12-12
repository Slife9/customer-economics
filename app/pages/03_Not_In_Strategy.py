"""Customers not in any strategy: every customer the Executive summary's
"Customers not in any strategy" table counts, in the customer economics
table's layout with the reason in place of the routed strategy. Opened by
clicking a group there (?group=<key>, app/lib/exclusions.py GROUPS); a
customer ID opens the customer's full picture."""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.lib import excluded_table as ET, theme as T  # noqa: E402

VISIBLE_ROWS = 20
T.heading("Customers not in any strategy",
          "Who is set aside from every strategy, and why. Each customer is counted once, in the first group that "
          "applies.")
result = T.require_result()
shown = ET.filters(result, ET.PAGE_KEY)
ET.table(shown, result, ET.PAGE_KEY, VISIBLE_ROWS)
T.footer()
