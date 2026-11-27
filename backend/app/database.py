"""SQLite storage for inspection results."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime

from .config import DATA_DIR, DATABASE_PATH

COLUMNS = [
    "id", "code", "created_at", "category", "predicted_category", "product_confidence",
    "decision", "severity", "defect_regions", "max_confidence", "affected_area",
    "defect_pixels", "inspection_pixels", "image_width", "image_height",
    "original_image", "result_image",
]


@contextmanager
def connect():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS inspections (
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                code               TEXT UNIQUE,
                created_at         TEXT NOT NULL,
                category           TEXT NOT NULL,
                predicted_category TEXT,
                product_confidence REAL,
                decision           TEXT NOT NULL,
                severity           TEXT NOT NULL,
                defect_regions     INTEGER NOT NULL,
                max_confidence     REAL,
                affected_area      REAL,
                defect_pixels      INTEGER,
                inspection_pixels  INTEGER,
                image_width        INTEGER,
                image_height       INTEGER,
                original_image     TEXT,
                result_image       TEXT
            )
        """)


def save_inspection(record: dict) -> dict:
    """Insert a record, give it a readable code (VG-000001) and return the stored row."""
    record = {**record, "created_at": datetime.now().isoformat(timespec="seconds")}
    fields = [c for c in COLUMNS if c in record and c not in ("id", "code")]
    with connect() as db:
        cursor = db.execute(
            f"INSERT INTO inspections ({', '.join(fields)}) VALUES ({', '.join('?' for _ in fields)})",
            [record[f] for f in fields],
        )
        inspection_id = cursor.lastrowid
        db.execute("UPDATE inspections SET code = ? WHERE id = ?", (f"VG-{inspection_id:06d}", inspection_id))
    return get_inspection(inspection_id)


def update_images(inspection_id: int, original_image: str, result_image: str):
    with connect() as db:
        db.execute(
            "UPDATE inspections SET original_image = ?, result_image = ? WHERE id = ?",
            (original_image, result_image, inspection_id),
        )


def get_inspection(inspection_id: int) -> dict | None:
    with connect() as db:
        row = db.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
    return dict(row) if row else None


def list_inspections(limit: int = 100, decision: str | None = None, category: str | None = None) -> list[dict]:
    query, params = "SELECT * FROM inspections WHERE 1 = 1", []
    if decision:
        query += " AND decision = ?"
        params.append(decision)
    if category:
        query += " AND category = ?"
        params.append(category)
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with connect() as db:
        return [dict(r) for r in db.execute(query, params).fetchall()]


def dashboard_stats() -> dict:
    with connect() as db:
        totals = dict(db.execute("""
            SELECT
                COUNT(*)                                        AS total,
                COALESCE(SUM(decision = 'PASS'), 0)             AS passed,
                COALESCE(SUM(decision = 'REJECT'), 0)           AS rejected,
                COALESCE(SUM(severity = 'Minor'), 0)            AS minor,
                COALESCE(SUM(severity = 'Severe'), 0)           AS severe,
                ROUND(COALESCE(AVG(CASE WHEN decision = 'REJECT' THEN affected_area END), 0), 3)
                                                                AS avg_affected_area
            FROM inspections
        """).fetchone())

        by_category = [dict(r) for r in db.execute("""
            SELECT category,
                   COUNT(*)                 AS total,
                   SUM(decision = 'PASS')   AS passed,
                   SUM(decision = 'REJECT') AS rejected
            FROM inspections GROUP BY category ORDER BY total DESC
        """).fetchall()]

        by_day = [dict(r) for r in db.execute("""
            SELECT substr(created_at, 1, 10)  AS day,
                   COUNT(*)                   AS total,
                   SUM(decision = 'REJECT')   AS rejected
            FROM inspections GROUP BY day ORDER BY day DESC LIMIT 14
        """).fetchall()][::-1]

    totals["pass_rate"] = round(totals["passed"] / totals["total"] * 100, 1) if totals["total"] else 0.0
    return {**totals, "by_category": by_category, "by_day": by_day}
