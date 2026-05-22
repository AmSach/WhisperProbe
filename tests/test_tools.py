"""Tests for WhisperProbe tools."""

import pytest
from core.tools import run_ping, run_dig, get_available_tools


def test_get_available_tools():
    tools = get_available_tools()
    assert isinstance(tools, dict)
    assert "ping" in tools
    assert "dig" in tools


def test_ping_localhost():
    result = run_ping("127.0.0.1", count=2, timeout=5)
    assert result["success"] is True
    assert result["target"] == "127.0.0.1"
    assert result["packets_sent"] == 2


def test_dig_valid_domain():
    result = run_dig("google.com", record_type="A")
    assert result["success"] is True
    assert result["target"] == "google.com"
    assert result["record_type"] == "A"
    assert isinstance(result["answers"], list)