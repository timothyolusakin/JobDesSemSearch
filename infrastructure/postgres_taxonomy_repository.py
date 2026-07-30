from __future__ import annotations
import json
import os
import threading
from domain.models import TaxonomyAggregate, TaxonomyEvent, ActionType
from domain.taxonomies import ITaxonomyRepository, DEFAULT_TAXONOMIES

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


def _extract_taxonomies(data_field: str | dict | None) -> dict:
    if not data_field:
        return {}
    if isinstance(data_field, str):
        try:
            data_dict = json.loads(data_field)
        except Exception:
            return {}
    elif isinstance(data_field, dict):
        data_dict = data_field
    else:
        return {}
    return data_dict.get("taxonomies", {})


class PostgresTaxonomyRepository(ITaxonomyRepository):
    """PostgreSQL Repository storing versioned taxonomy snapshots.
    
    Falls back gracefully to thread-safe local JSON storage if PostgreSQL connection fails
    or DATABASE_URL is not set, ensuring zero breakage during offline unit testing.
    """

    def __init__(self, db_url: str | None = None, fallback_file: str = "data/taxonomy_versions.json"):
        self.db_url = db_url or os.environ.get("DATABASE_URL")
        self.fallback_file = fallback_file
        self._lock = threading.Lock()
        self._is_postgres_active = False

        if self.db_url and HAS_PSYCOPG2:
            try:
                self._init_db()
                self._is_postgres_active = True
            except Exception as e:
                print(f"⚠️ PostgreSQL connection failed: {e}. Operating in local JSON fallback mode.")
                self._init_fallback()
        else:
            self._init_fallback()

    def _get_connection(self):
        return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)

    def _init_db(self):
        """Execute DDL and seed Version 1 if empty."""
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS taxonomy_versions (
                        id SERIAL PRIMARY KEY,
                        version INT NOT NULL UNIQUE,
                        action_type VARCHAR(50) NOT NULL,
                        target_taxonomy VARCHAR(255) NOT NULL,
                        data JSONB NOT NULL,
                        updated_by VARCHAR(255) NOT NULL DEFAULT 'system',
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                    );
                    CREATE INDEX IF NOT EXISTS idx_taxonomy_versions_version ON taxonomy_versions (version DESC);
                    """
                )
                conn.commit()

                # Check if empty, seed Version 1
                cur.execute("SELECT COUNT(*) as count FROM taxonomy_versions;")
                if cur.fetchone()["count"] == 0:
                    payload = json.dumps({"taxonomies": DEFAULT_TAXONOMIES})
                    cur.execute(
                        """
                        INSERT INTO taxonomy_versions (version, action_type, target_taxonomy, data, updated_by)
                        VALUES (%s, %s, %s, %s, %s);
                        """,
                        (1, ActionType.ADDED.value, "ALL", payload, "system")
                    )
                    conn.commit()

    def _init_fallback(self):
        """Initialize local file fallback storage."""
        os.makedirs(os.path.dirname(self.fallback_file), exist_ok=True)
        if not os.path.exists(self.fallback_file):
            initial_history = [
                {
                    "version": 1,
                    "action_type": ActionType.ADDED.value,
                    "target_taxonomy": "ALL",
                    "data": {"taxonomies": DEFAULT_TAXONOMIES},
                    "updated_by": "system"
                }
            ]
            with open(self.fallback_file, "w", encoding="utf-8") as f:
                json.dump(initial_history, f, indent=2)

    def get_latest_state(self) -> tuple[TaxonomyAggregate, int]:
        if self._is_postgres_active:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT version, data 
                        FROM taxonomy_versions 
                        ORDER BY version DESC 
                        LIMIT 1;
                        """
                    )
                    row = cur.fetchone()
                    if not row:
                        return TaxonomyAggregate(taxonomies=DEFAULT_TAXONOMIES), 1
                    raw_data = _extract_taxonomies(row["data"])
                    return TaxonomyAggregate(taxonomies=raw_data), row["version"]
        else:
            with self._lock:
                with open(self.fallback_file, "r", encoding="utf-8") as f:
                    history = json.load(f)
                latest = history[-1]
                raw_data = _extract_taxonomies(latest["data"])
                return TaxonomyAggregate(taxonomies=raw_data), latest["version"]

    def save(self, aggregate: TaxonomyAggregate, event: TaxonomyEvent) -> int:
        payload_dict = {"taxonomies": aggregate.to_dict()}
        if self._is_postgres_active:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT COALESCE(MAX(version), 0) AS max_v FROM taxonomy_versions;")
                    current_max = cur.fetchone()["max_v"]
                    next_version = current_max + 1
                    payload = json.dumps(payload_dict)

                    cur.execute(
                        """
                        INSERT INTO taxonomy_versions (version, action_type, target_taxonomy, data, updated_by)
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING version;
                        """,
                        (next_version, event.action_type.value, event.target_taxonomy, payload, event.updated_by)
                    )
                    conn.commit()
                    return next_version
        else:
            with self._lock:
                with open(self.fallback_file, "r", encoding="utf-8") as f:
                    history = json.load(f)
                next_version = history[-1]["version"] + 1
                history.append({
                    "version": next_version,
                    "action_type": event.action_type.value,
                    "target_taxonomy": event.target_taxonomy,
                    "data": payload_dict,
                    "updated_by": event.updated_by
                })
                with open(self.fallback_file, "w", encoding="utf-8") as f:
                    json.dump(history, f, indent=2)
                return next_version

    def get_version_history(self) -> list[dict]:
        if self._is_postgres_active:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT version, action_type, target_taxonomy, updated_by, created_at
                        FROM taxonomy_versions
                        ORDER BY version DESC;
                        """
                    )
                    rows = cur.fetchall()
                    return [dict(r) for r in rows]
        else:
            with self._lock:
                with open(self.fallback_file, "r", encoding="utf-8") as f:
                    history = json.load(f)
                return sorted(history, key=lambda x: x["version"], reverse=True)

    def get_state_at_version(self, version: int) -> tuple[TaxonomyAggregate, int]:
        if self._is_postgres_active:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT version, data
                        FROM taxonomy_versions
                        WHERE version = %s;
                        """,
                        (version,)
                    )
                    row = cur.fetchone()
                    if not row:
                        raise ValueError(f"Version {version} not found.")
                    raw_data = _extract_taxonomies(row["data"])
                    return TaxonomyAggregate(taxonomies=raw_data), row["version"]
        else:
            with self._lock:
                with open(self.fallback_file, "r", encoding="utf-8") as f:
                    history = json.load(f)
                for item in history:
                    if item["version"] == version:
                        raw_data = _extract_taxonomies(item["data"])
                        return TaxonomyAggregate(taxonomies=raw_data), version
                raise ValueError(f"Version {version} not found.")
