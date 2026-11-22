# SPDX-License-Identifier: MIT

"""The throwaway Redis the harness starts for a service that reads REDIS_URI
(gluon all-Rust Stage A, cart): a real redis-server on a free loopback port."""

import socket

import pytest

from gluon_contract.redis_server import ThrowawayRedis


def ping(port: int) -> bytes:
    """One inline PING, its raw reply ('' when nothing listens)."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2) as connection:
            connection.sendall(b"PING\r\n")
            return connection.recv(64)
    except OSError:
        return b""


def test_it_answers_on_its_url_and_is_gone_after() -> None:
    with ThrowawayRedis() as redis:
        assert redis.url == f"redis://127.0.0.1:{redis.port}"
        assert ping(redis.port) == b"+PONG\r\n"
        port = redis.port
    assert ping(port) == b""


def test_it_can_be_stopped_and_started_again_on_the_same_port() -> None:
    with ThrowawayRedis() as redis:
        redis.command("SET", "k", "v")
        redis.stop()
        assert ping(redis.port) == b""
        redis.start_again()
        assert ping(redis.port) == b"+PONG\r\n"
        assert redis.command("GET", "k") == "", "nothing persists: a fresh server"


def test_commands_read_and_write_its_keys() -> None:
    with ThrowawayRedis() as redis:
        redis.command("HSET", "cart:1", "a", "2")
        assert redis.command("HGET", "cart:1", "a") == "2"
        assert redis.command("TTL", "cart:1") == "-1"


def test_a_missing_binary_says_how_to_get_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_SERVER", "/nonexistent/redis-server")
    with pytest.raises(FileNotFoundError, match="REDIS_SERVER"), ThrowawayRedis():
        pass
