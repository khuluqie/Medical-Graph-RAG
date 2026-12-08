"""Test penjaga query read-only pada skrip discovery (tidak menyentuh database)."""

from __future__ import annotations

import pytest

from scripts.db_discovery import guard_read_only


def test_allows_read_queries():
    guard_read_only("MATCH (n) RETURN n LIMIT 1")
    guard_read_only("CALL db.labels() YIELD label RETURN label")
    guard_read_only("SHOW CONSTRAINTS")
    guard_read_only("RETURN 1 AS ok")


def test_rejects_write_queries():
    with pytest.raises(ValueError):
        guard_read_only("MATCH (n) DETACH DELETE n")
    with pytest.raises(ValueError):
        guard_read_only("CREATE (n:X)")
    with pytest.raises(ValueError):
        guard_read_only("MERGE (n:X)")
    with pytest.raises(ValueError):
        guard_read_only("MATCH (n) SET n.x = 1")
    with pytest.raises(ValueError):
        guard_read_only("LOAD CSV WITH HEADERS FROM 'file:///x.csv' AS row CREATE (n)")
    with pytest.raises(ValueError):
        guard_read_only("MATCH (n) REMOVE n.x")
