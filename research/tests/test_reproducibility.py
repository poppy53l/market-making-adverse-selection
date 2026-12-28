"""Replay, named-stream isolation and common-random-number contracts."""

from dataclasses import asdict
import json

import pytest

from market_making.market_events import customer_order
from market_making.randomness import PrimitiveEvent, RandomStreams, STREAM_NAMES


def test_seed_replication_and_chunk_invariance():
    reference = RandomStreams.from_seed(20261220, 7).draw(30)
    assert reference == RandomStreams.from_seed(20261220, 7).draw(30)
    chunked = RandomStreams.from_seed(20261220, 7)
    assert reference == chunked.draw(11) + chunked.draw(19)
    assert reference[:5] == RandomStreams.from_seed(20261220, 7).draw(5)
    assert reference != RandomStreams.from_seed(20261220, 8).draw(30)
    assert reference != RandomStreams.from_seed(20261221, 7).draw(30)
    # Addressing another replication cannot change replication 7.
    RandomStreams.from_seed(20261220, 100).draw(100)
    assert reference == RandomStreams.from_seed(20261220, 7).draw(30)


@pytest.mark.parametrize("changed", STREAM_NAMES)
def test_drawing_one_stream_does_not_advance_the_others(changed):
    first = RandomStreams.from_seed(123)
    second = RandomStreams.from_seed(123)
    getattr(first, changed).random(31)
    for name in STREAM_NAMES:
        a = getattr(first, name).random(16)
        b = getattr(second, name).random(16)
        assert bool((a == b).all()) == (name != changed)


def test_common_random_numbers_and_json_replay():
    tape = RandomStreams.from_seed(123).draw(50)
    restored = tuple(PrimitiveEvent(**row) for row in json.loads(
        json.dumps([asdict(event) for event in tape])
    ))
    assert restored == tape
    low = [customer_order(e, 0).sign for e in tape]
    high = [customer_order(e, 1).sign for e in tape]
    assert low == [e.uninformed_sign for e in tape]
    assert high == [e.movement_sign for e in tape]
    assert low != high
    assert [customer_order(e, 0.3) for e in restored] == [
        customer_order(e, 0.3) for e in tape
    ]


def test_empty_draw_consumes_nothing_and_invalid_requests_fail():
    stream = RandomStreams.from_seed(123)
    assert stream.draw(0) == ()
    assert stream.draw(5) == RandomStreams.from_seed(123).draw(5)
    for bad in (-1, True, 1.2):
        with pytest.raises(ValueError):
            RandomStreams.from_seed(bad)
        with pytest.raises(ValueError):
            RandomStreams.from_seed(123, bad)
        with pytest.raises(ValueError):
            stream.draw(bad)
