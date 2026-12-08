"""Unit test pemilihan subset evaluasi (PRD 15.2 — subset/resume jujur).

Tidak menyentuh Neo4j/LLM: murni logika `select_rows`.
"""

from __future__ import annotations

from app.evaluation.run import ANSWERABLE, NOT_ANSWERABLE, select_rows


def _rows(*statuses: str) -> list[dict]:
    return [{"id_pertanyaan": f"P{i}", "status_dapat_dijawab": s}
            for i, s in enumerate(statuses)]


def test_status_filter_then_limit():
    """`--status` diterapkan SEBELUM `--limit` (regresi bug 0 baris)."""
    rows = _rows(*([ANSWERABLE] * 10 + [NOT_ANSWERABLE] * 6))
    out = select_rows(rows, limit=4, status=NOT_ANSWERABLE)
    assert len(out) == 4
    assert all(r["status_dapat_dijawab"] == NOT_ANSWERABLE for r in out)


def test_status_filter_without_limit():
    rows = _rows(ANSWERABLE, NOT_ANSWERABLE, NOT_ANSWERABLE)
    out = select_rows(rows, status=NOT_ANSWERABLE)
    assert len(out) == 2


def test_start_applies_after_status_filter():
    rows = _rows(*([NOT_ANSWERABLE] * 5))
    out = select_rows(rows, start=2, limit=2, status=NOT_ANSWERABLE)
    assert [r["id_pertanyaan"] for r in out] == ["P2", "P3"]


def test_no_status_keeps_order_and_count():
    rows = _rows(ANSWERABLE, NOT_ANSWERABLE, ANSWERABLE)
    assert len(select_rows(rows, limit=2)) == 2
    assert select_rows(rows)[0]["id_pertanyaan"] == "P0"


def test_limit_zero_means_all():
    rows = _rows(*([ANSWERABLE] * 3))
    assert len(select_rows(rows, limit=0)) == 3


def test_empty_result_when_filter_matches_nothing():
    rows = _rows(ANSWERABLE, ANSWERABLE)
    assert select_rows(rows, status=NOT_ANSWERABLE) == []
