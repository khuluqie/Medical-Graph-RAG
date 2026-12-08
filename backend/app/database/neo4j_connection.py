"""Lifecycle koneksi Neo4j (driver dibuat lazy, ditutup saat shutdown).

Read-only untuk health check: hanya `verify_connectivity` / `RETURN 1`.
Tidak ada kredensial yang dicetak ke log.
"""

from __future__ import annotations

import logging
import threading
import time

from neo4j import GraphDatabase, Driver
from neo4j.exceptions import AuthError, ServiceUnavailable, SessionExpired

from ..config import Settings

logger = logging.getLogger(__name__)

HEALTH_CACHE_SECONDS = 5.0


class Neo4jConnection:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._driver: Driver | None = None
        self._lock = threading.Lock()
        self._last_health: tuple[float, str] | None = None

    # -- driver lifecycle -------------------------------------------------

    @property
    def is_configured(self) -> bool:
        return self._settings.neo4j_password_configured

    def _get_driver(self) -> Driver:
        with self._lock:
            if self._driver is None:
                if not self.is_configured:
                    raise AuthError("NEO4J_PASSWORD belum dikonfigurasi")
                self._driver = GraphDatabase.driver(
                    self._settings.neo4j_uri,
                    auth=(self._settings.neo4j_username, self._settings.neo4j_password),
                    connection_timeout=5,
                )
            return self._driver

    def close(self) -> None:
        with self._lock:
            if self._driver is not None:
                try:
                    self._driver.close()
                except Exception:  # noqa: BLE001
                    logger.warning("Gagal menutup driver Neo4j", exc_info=True)
                self._driver = None
                self._last_health = None

    # -- health -----------------------------------------------------------

    def health(self) -> str:
        """Mengembalikan: not_configured | connected | unavailable | error."""
        now = time.monotonic()
        if self._last_health and now - self._last_health[0] < HEALTH_CACHE_SECONDS:
            return self._last_health[1]

        if not self.is_configured:
            result = "not_configured"
        else:
            try:
                driver = self._get_driver()
                driver.verify_connectivity()
                with driver.session(database=self._settings.neo4j_database) as session:
                    session.run("RETURN 1 AS ok").consume()
                result = "connected"
            except AuthError:
                logger.error("Autentikasi Neo4j ditolak (periksa .env, jangan bagikan password)")
                result = "error"
            except (ServiceUnavailable, SessionExpired, OSError):
                result = "unavailable"
            except Exception:  # noqa: BLE001
                logger.exception("Kesalahan tak terduga saat health check Neo4j")
                result = "error"

        self._last_health = (now, result)
        return result

    # -- operasi baca umum untuk modul retrieval --------------------------

    def run_read(self, cypher: str, params: dict | None = None) -> list[dict]:
        """Jalankan Cypher baca terparameterisasi dengan timeout server-side.

        Hanya untuk query yang ditulis oleh developer — user input TIDAK PERNAH
        diinterpolasi ke Cypher (selalu lewat parameter).
        """
        from neo4j import Query

        driver = self._get_driver()
        query = Query(cypher, timeout=float(self._settings.graph_query_timeout_seconds))
        with driver.session(database=self._settings.neo4j_database) as session:
            result = session.run(query, params or {})
            return [dict(r) for r in result]

    # -- operasi tulis terbatas (hanya skrip ingestion yang disetujui) ------

    _DESTRUCTIVE = ("DELETE", "DETACH", "REMOVE", "DROP", "CREATE (",
                    "MERGE", "LOAD CSV", "SET n.", "SET r.")

    def run_write(self, cypher: str, params: dict | None = None) -> list[dict]:
        """Tulis ADDITIVE terbatas (saat ini: SET p.embedding + pembuatan index).

        Menolak Cypher yang mengandung operasi destruktif — perlindungan
        database pengguna tetap berlaku bahkan bila dipanggil dari skrip lain.
        """
        upper = " ".join((cypher or "").upper().split())
        for bad in self._DESTRUCTIVE:
            if bad in upper and "SET P.EMBEDDING" not in upper:
                raise ValueError(
                    f"Operasi destruktif ditolak dalam run_write: {bad!r}")
        from neo4j import Query

        driver = self._get_driver()
        query = Query(cypher, timeout=float(self._settings.graph_query_timeout_seconds))
        with driver.session(database=self._settings.neo4j_database) as session:
            result = session.run(query, params or {})
            return [dict(r) for r in result]
