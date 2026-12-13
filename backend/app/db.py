"""SQLite database initialization, seeding, and connection helpers."""

import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "warehouse.db"


def get_db_path() -> Path:
    """Resolve the SQLite database file path from environment or default."""
    raw = os.getenv("WAREHOUSE_DB_PATH")
    if raw:
        return Path(raw)
    return DEFAULT_DB_PATH


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys and Row factory enabled."""
    target = db_path or get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create core tables if they do not exist."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            contact_email TEXT,
            lead_time_days INTEGER NOT NULL DEFAULT 7
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            stock_qty INTEGER NOT NULL CHECK (stock_qty >= 0),
            min_threshold INTEGER NOT NULL DEFAULT 10,
            unit_price REAL NOT NULL,
            supplier_id INTEGER NOT NULL,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            qty INTEGER NOT NULL CHECK (qty > 0),
            status TEXT NOT NULL DEFAULT 'CONFIRMED',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
        """
    )
    conn.commit()


def seed_db(conn: sqlite3.Connection) -> None:
    """Populate initial mock suppliers and products if the database is empty."""
    existing = conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
    if existing > 0:
        return

    suppliers = [
        ("Apex Hardware Supply", "orders@apex-supply.example", 7),
        ("Siam Industrial Logistics", "procurement@siam-ind.example", 12),
    ]
    conn.executemany(
        "INSERT INTO suppliers (name, contact_email, lead_time_days) VALUES (?, ?, ?)",
        suppliers,
    )

    products = [
        ("SKU-001", "Wireless Barcode Scanner", 15, 10, 1250.0, 1),
        ("SKU-002", "Thermal Shipping Label Roll (500 pcs)", 8, 10, 320.0, 1),
        ("EXP-101", "Priority Carton Box Size M", 25, 15, 45.0, 2),
        ("CLR-901", "Legacy Handheld Terminal (Clearance)", 3, 5, 2900.0, 2),
        ("SKU-005", "Heavy-Duty Pallet Wrap Film", 40, 12, 490.0, 1),
    ]
    conn.executemany(
        """
        INSERT INTO products (sku, name, stock_qty, min_threshold, unit_price, supplier_id)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        products,
    )
    conn.commit()
