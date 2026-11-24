"""Tests for all language constructions and their combinations."""

import pytest

from src.config_parser import ConfigError, parse_config


def test_scientific_integer_number():
    assert parse_config("{ value = 2e3 }") == {"value": 2000.0}


def test_scientific_decimal_number():
    assert parse_config("{ value = -1.25E+2 }") == {"value": -125.0}


def test_q_string():
    assert parse_config("{ title = q(Hello world) }") == {
        "title": "Hello world"
    }


def test_empty_dictionary():
    assert parse_config("{}") == {}


def test_dictionary_with_multiple_fields():
    assert parse_config("{ first = 1e0 second = q(two) }") == {
        "first": 1.0, "second": "two"
    }


def test_nested_dictionary():
    source = "{ server = { host = q(localhost) port = 8e1 } }"
    assert parse_config(source) == {
        "server": {"host": "localhost", "port": 80.0}
    }


def test_single_line_comment():
    assert parse_config("% comment\n{ value = 3e0 }") == {"value": 3.0}


def test_multiline_comment():
    source = "--[[ comment\nmore comment ]] { value = 3e0 }"
    assert parse_config(source) == {"value": 3.0}


def test_constant_declaration_and_reference():
    source = "def port = 8e1;\n{ service_port = |port| }"
    assert parse_config(source) == {"service_port": 80.0}


def test_constant_can_be_used_in_nested_dictionary():
    source = "def host = q(127.0.0.1); { server = { ip = |host| } }"
    assert parse_config(source) == {
        "server": {"ip": "127.0.0.1"}
    }


def test_constants_are_evaluated_in_declaration_order():
    source = "def first = 2e0; def second = |first|; { value = |second| }"
    assert parse_config(source) == {"value": 2.0}


def test_undefined_constant_fails():
    with pytest.raises(ConfigError, match="Undefined constant"):
        parse_config("{ value = |missing| }")


def test_duplicate_dictionary_key_fails():
    with pytest.raises(ConfigError, match="Duplicate dictionary key"):
        parse_config("{ value = 1e0 value = 2e0 }")


def test_duplicate_constant_fails():
    source = "def value = 1e0; def value = 2e0; { result = 1e0 }"
    with pytest.raises(ConfigError, match="already defined"):
        parse_config(source)


def test_invalid_number_fails():
    with pytest.raises(ConfigError, match="Syntax error"):
        parse_config("{ value = 123 }")


def test_missing_dictionary_value_fails():
    with pytest.raises(ConfigError, match="Syntax error"):
        parse_config("{ value = }")


def test_missing_constant_semicolon_fails():
    with pytest.raises(ConfigError, match="Syntax error"):
        parse_config("def value = 1e0 { result = |value| }")


def test_more_than_one_root_value_fails():
    with pytest.raises(ConfigError, match="exactly one root value"):
        parse_config("{} {}")


def test_no_root_value_fails():
    with pytest.raises(ConfigError, match="exactly one root value"):
        parse_config("def value = 1e0;")
