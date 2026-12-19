"""Tests for src/itchbook/bbo.py — Recorder (parquet output) and paths.trading_date."""
import pyarrow.parquet as pq
import pytest

from itchbook.bbo import Recorder
from itchbook.book import Order, OrderBook
from itchbook.paths import trading_date


def test_trading_date_from_file_name():
    assert trading_date("data/S120825-v50.txt") == "2025-12-08"


def test_batches_go_into_one_file_with_fixed_types(tmp_path):
    rec, book = Recorder("AAPL", "2025-12-08", tmp_path), OrderBook()
    book.add(Order(1, "B", 100, 10, 0))
    rec.on_message(book, None, 1, "AAPL")        # batch 1: state all null
    rec._write_buffer()
    book.add(Order(2, "S", 101, 5, 0))
    rec.on_message(book, "T", 2, "AAPL")         # batch 2: state 'T'
    rec.finalize()

    path = tmp_path / "stock=AAPL" / "date=2025-12-08" / "part-0.parquet"
    assert rec.path == path
    f = pq.ParquetFile(path)
    assert f.num_row_groups == 2
    assert str(f.schema_arrow.field("state").type) == "string"
    assert f.read().to_pydict()["state"] == [None, "T"]


def test_finalize_twice_keeps_the_file(tmp_path):
    rec, book = Recorder("AAPL", "2025-12-08", tmp_path), OrderBook()
    book.add(Order(1, "B", 100, 10, 0))
    rec.on_message(book, "T", 1, "AAPL")
    rec.finalize()
    rec.finalize()                                # used to reopen the writer and delete the file
    assert pq.ParquetFile(rec.path).metadata.num_rows == 1


def test_on_message_after_finalize_raises(tmp_path):
    rec = Recorder("AAPL", "2025-12-08", tmp_path)
    rec.finalize()
    with pytest.raises(RuntimeError):
        rec.on_message(OrderBook(), "T", 1, "AAPL")


def test_previous_run_output_is_replaced(tmp_path):
    folder = tmp_path / "stock=AAPL" / "date=2025-12-08"
    folder.mkdir(parents=True)
    (folder / "old-uuid-0.parquet").write_bytes(b"old")
    Recorder("AAPL", "2025-12-08", tmp_path).finalize()
    assert [p.name for p in folder.iterdir()] == ["part-0.parquet"]
