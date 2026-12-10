"""STA2REST.convert_query reuses the conversion of a path it has seen before.

Converting a request path (OData parse, SQLAlchemy build and compile) costs
4-20 ms per GET, often more than the database work for a page. The result
depends only on the path and start-up settings, so it is cached per path.
"""

import uuid

import pytest
from app.sta2rest import sta2rest


@pytest.fixture
def lexer_calls(monkeypatch):
    calls = []
    real = sta2rest.Lexer

    def counting(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)

    monkeypatch.setattr(sta2rest, "Lexer", counting)
    return calls


def unique_path():
    # A $filter literal no other test uses, so the cache starts cold.
    return (
        "/istsos4/v1.1/Datastreams(7)/Observations"
        f"?$filter=resultQuality/flag eq '{uuid.uuid4().hex}'&$top=10"
    )


def test_second_conversion_of_a_path_is_not_parsed_again(lexer_calls):
    path = unique_path()
    first = sta2rest.STA2REST.convert_query(path)
    second = sta2rest.STA2REST.convert_query(path)
    assert len(lexer_calls) == 1
    assert first == second


def test_callers_get_independent_copies():
    path = unique_path()
    first = sta2rest.STA2REST.convert_query(path)
    first["main_query"] = "changed by a caller"
    assert sta2rest.STA2REST.convert_query(path)["main_query"] != (
        "changed by a caller"
    )


def test_errors_are_not_cached(lexer_calls):
    path = "/istsos4/v1.1/Datastreams(7)/Observations?$filter=nosuchfield eq 1"
    for _ in range(2):
        with pytest.raises(Exception):
            sta2rest.STA2REST.convert_query(path)
    assert len(lexer_calls) == 2
