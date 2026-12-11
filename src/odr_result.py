"""Writes the final WhatsApp chase-up outcome back to the ODR sheet's
'Active' tab, column D ("Customer Chase up (FAO of Nishani Only)").

That column has strict dropdown validation, so only existing options are used:
  Customer replied            -> "check"        (a human needs to read the reply)
  4 attempts, no reply        -> "No response"

Never clobbers a value someone set by hand: the cell is only written when it
is empty, a WhatsApp progress value ("1st WA"/"2nd WA"), or an outcome we
wrote ourselves ("No response" is replaced if the customer replies later).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_sheet_client as dc
import google_sheets_client as gs
from googleapiclient.discovery import build

TAB = "Active"
RESULT_REPLIED = "check"
RESULT_NO_RESPONSE = "No response"
_OVERWRITABLE = {"", "1st wa", "2nd wa", "no response"}


def write_result(order_id: str, result: str) -> str:
    """Returns 'written', 'unchanged', 'skipped (<current value>)' or 'not found'."""
    service = build("sheets", "v4", credentials=gs._credentials())
    rows = service.spreadsheets().values().get(
        spreadsheetId=dc.SPREADSHEET_ID, range=f"'{TAB}'!C2:D"
    ).execute().get("values", [])
    for i, row in enumerate(rows):
        if row and row[0].strip() == order_id.strip():
            current = row[1] if len(row) > 1 else ""
            if current.strip() == result:
                return "unchanged"
            if current.strip().lower() not in _OVERWRITABLE:
                return f"skipped (already '{current.strip()}')"
            service.spreadsheets().values().update(
                spreadsheetId=dc.SPREADSHEET_ID, range=f"'{TAB}'!D{i + 2}",
                valueInputOption="RAW", body={"values": [[result]]},
            ).execute()
            return "written"
    return "not found"


def safe_write(order_id: str, result: str) -> str:
    """Never lets a sheet-write problem break the chase-up run."""
    try:
        return write_result(order_id, result)
    except Exception as exc:
        return f"failed ({exc})"
