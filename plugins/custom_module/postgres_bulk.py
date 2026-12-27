"""Batched PostgreSQL writes using the cursor's own parameter binding."""

from itertools import chain, islice


def execute_values(cursor, sql, rows, template=None, page_size=100):
    """Expand a single VALUES placeholder without interpolating row data into SQL."""
    if page_size < 1:
        raise ValueError("page_size must be positive")
    before, marker, after = sql.partition("%s")
    if not marker or "%s" in after:
        raise ValueError("Expected one VALUES placeholder")

    iterator = iter(rows)
    first = next(iterator, None)
    if first is None:
        return
    width = len(first)
    if not 0 < width <= 65535:
        raise ValueError("Invalid row width")
    if template is None:
        template = "(" + ", ".join(["%s"] * width) + ")"
    # PostgreSQL's bind protocol allows at most 65,535 parameters per statement.
    batch_size = min(page_size, 65535 // width)
    iterator = chain((first,), iterator)
    while batch := list(islice(iterator, batch_size)):
        if any(len(row) != width for row in batch):
            raise ValueError("Inconsistent row width")
        placeholders = ", ".join([template] * len(batch))
        cursor.execute(before + placeholders + after, tuple(chain.from_iterable(batch)))
