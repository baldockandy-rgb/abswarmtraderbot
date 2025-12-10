# tests/conftest.py
from unittest.mock import patch
import pytest

# Mock Redis client
class MockRedis:
    def __init__(self, host=None, port=None, decode_responses=False, socket_connect_timeout=None):
        self.store = {}
        self.host = host
        self.port = port
        self.decode_responses = decode_responses
        self.socket_connect_timeout = socket_connect_timeout

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value):
        self.store[key] = value

    def ping(self):
        return True

    def publish(self, channel, message):
        pass # Mock publish

    def pubsub(self):
        return MockPubSub()

class MockPubSub:
    def subscribe(self, channel):
        pass

    def listen(self):
        yield {"type": "message", "data": "mock_message"}

@pytest.fixture(autouse=True)
def mock_redis_clients():
    with patch('redis.Redis', new=MockRedis):
        with patch('redis.asyncio.Redis', new=MockRedis):
            yield

