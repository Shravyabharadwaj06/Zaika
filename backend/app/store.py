"""SQLite persistence for orders.

The rest of the app treats the food provider as the source of truth for orders;
the mock provider uses this store, the Swiggy MCP provider would use Swiggy.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import get_settings
from .schemas import Address, Bill, CartLine, Order, OrderStatus, User

STAGES: tuple[tuple[str, str], ...] = (
    ("confirmed", "Order confirmed"),
    ("preparing", "Restaurant is preparing your food"),
    ("out_for_delivery", "Rider picked up your order"),
    ("delivered", "Order delivered"),
)


class OrderStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self._lock = threading.Lock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    restaurant_id TEXT NOT NULL,
                    restaurant_name TEXT NOT NULL,
                    items_json TEXT NOT NULL,
                    bill_json TEXT NOT NULL,
                    payment_mode TEXT NOT NULL,
                    address_json TEXT NOT NULL,
                    placed_at TEXT NOT NULL,
                    eta_minutes INTEGER NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_session ON orders(session_id)")

    # ------------------------------------------------------------------- helpers
    @staticmethod
    def _aware(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    def _to_order(self, row: sqlite3.Row) -> Order:
        placed_at = self._aware(datetime.fromisoformat(row["placed_at"]))
        settings = get_settings()
        stage_seconds = max(1, settings.tracking_stage_seconds)
        elapsed = (datetime.now(timezone.utc) - placed_at).total_seconds()

        tracking: list[OrderStatus] = []
        current_index = 0
        for index, (code, label) in enumerate(STAGES):
            at = placed_at + timedelta(seconds=stage_seconds * index)
            reached = elapsed >= stage_seconds * index
            tracking.append(
                OrderStatus(
                    code=code,  # type: ignore[arg-type]
                    label=label,
                    at=at.isoformat() if reached else None,
                )
            )
            if reached:
                current_index = index

        eta_minutes = int(row["eta_minutes"])
        current_code, _ = STAGES[current_index]
        remaining = 0 if current_code == "delivered" else max(1, round(eta_minutes - elapsed / 60))

        return Order(
            id=row["id"],
            session_id=row["session_id"],
            user_id=row["user_id"],
            restaurant_id=row["restaurant_id"],
            restaurant_name=row["restaurant_name"],
            items=[CartLine.model_validate(item) for item in json.loads(row["items_json"])],
            bill=Bill.model_validate(json.loads(row["bill_json"])),
            payment_mode=row["payment_mode"],
            address=Address.model_validate(json.loads(row["address_json"])),
            status=current_code,
            placed_at=row["placed_at"],
            eta_minutes=remaining if current_code != "delivered" else 0,
            tracking=tracking,
        )

    # --------------------------------------------------------------------- writes
    def create_order(
        self,
        *,
        session_id: str,
        user_id: str,
        restaurant_id: str,
        restaurant_name: str,
        lines: list[CartLine],
        bill: Bill,
        address: Address,
        payment_mode: str,
        eta_minutes: int,
    ) -> Order:
        order_id = "ZK-" + uuid.uuid4().hex[:6].upper()
        placed_at = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    id, session_id, user_id, restaurant_id, restaurant_name,
                    items_json, bill_json, payment_mode, address_json, placed_at, eta_minutes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    session_id,
                    user_id,
                    restaurant_id,
                    restaurant_name,
                    json.dumps([line.model_dump() for line in lines]),
                    bill.model_dump_json(),
                    payment_mode,
                    address.model_dump_json(),
                    placed_at,
                    eta_minutes,
                ),
            )
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        return self._to_order(row)

    # ---------------------------------------------------------------------- reads
    def get_order(self, order_id: str) -> Order | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        return self._to_order(row) if row else None

    def latest_order(self, session_id: str) -> Order | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM orders WHERE session_id = ? ORDER BY placed_at DESC, rowid DESC LIMIT 1",
                (session_id,),
            ).fetchone()
        return self._to_order(row) if row else None

    def latest_order_for_user(self, user_id: str) -> Order | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM orders WHERE user_id = ? ORDER BY placed_at DESC, rowid DESC LIMIT 1",
                (user_id,),
            ).fetchone()
        return self._to_order(row) if row else None

    def list_orders(self, session_id: str, limit: int = 10) -> list[Order]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM orders WHERE session_id = ? ORDER BY placed_at DESC, rowid DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
        return [self._to_order(row) for row in rows]


class ProfileStore:
    """SQLite-backed profile/address overrides layered over the seed users file."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self._lock = threading.Lock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS profiles (
                    user_id TEXT PRIMARY KEY,
                    data_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def get(self, user_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT data_json FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return None
        try:
            return json.loads(row["data_json"])
        except json.JSONDecodeError:
            return None

    def save(self, user: User) -> None:
        updated_at = datetime.now(timezone.utc).isoformat()
        payload = user.model_dump(mode="json")
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO profiles (user_id, data_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET data_json = excluded.data_json, updated_at = excluded.updated_at
                """,
                (user.id, json.dumps(payload), updated_at),
            )

    def reset(self, user_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM profiles WHERE user_id = ?", (user_id,))


def _resolve_db_path() -> Path:
    url = os.getenv("DATABASE_URL", get_settings().database_url or "sqlite:///./zaika.db")
    if url.startswith("sqlite:///"):
        raw = url[len("sqlite:///") :]
    elif url.startswith("sqlite://"):
        raw = url[len("sqlite://") :]
    else:
        raw = url
    return Path(raw)


order_store = OrderStore(_resolve_db_path())
profile_store = ProfileStore(_resolve_db_path())
