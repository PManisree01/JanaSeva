import sqlite3
from datetime import datetime
from pathlib import Path
import uuid

DB_PATH = Path("civicai.db")

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
          id TEXT PRIMARY KEY, created_at TEXT NOT NULL, name TEXT, contact TEXT,
          language TEXT, text TEXT, normalized_text TEXT, department TEXT, subcategory TEXT,
          risk TEXT, risk_reason TEXT, key_phrases TEXT, area TEXT, lat REAL, lon REAL,
          status TEXT, sla_hours INTEGER, audio_path TEXT, evidence_path TEXT
        )
        """)
        con.commit()

def create_complaint(data):
    cid = "CIV-" + uuid.uuid4().hex[:8].upper()
    values = {
        "id": cid, "created_at": datetime.now().isoformat(timespec="seconds"),
        **data
    }
    columns = list(values.keys())
    placeholders = ",".join(["?"] * len(columns))
    with connect() as con:
        con.execute(f"INSERT INTO complaints ({','.join(columns)}) VALUES ({placeholders})",
                    [values[c] for c in columns])
        con.commit()
    return cid

def get_complaints():
    with connect() as con:
        rows = con.execute("SELECT * FROM complaints ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]

def update_status(cid, status):
    with connect() as con:
        con.execute("UPDATE complaints SET status=? WHERE id=?", (status, cid))
        con.commit()

def get_metrics():
    rows = get_complaints()
    return {"total": len(rows)}
