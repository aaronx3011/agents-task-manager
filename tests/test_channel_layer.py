"""The Redis channel layer must outlive its own blocking reads on idle sockets."""

import asyncio
import os

import anyio
import pytest
from channels.layers import get_channel_layer
from channels_redis.core import RedisChannelLayer
from django.test import Client

from config.settings import channel_layers
from coordinator.realtime import GROUP

from .test_dashboard import connection

REDIS_URL = os.environ.get("TEST_REDIS_URL", "")
# Longer than two blocking reads (5 s each) of channels-redis.
IDLE_SECONDS = 12


def test_socket_timeout_is_longer_than_the_blocking_read():
    layer = RedisChannelLayer(**channel_layers("redis://redis:6379/0")["default"]["CONFIG"])
    pool = layer.create_pool(0)
    connection = pool.connection_class(**pool.connection_kwargs)
    assert connection.socket_timeout is None or connection.socket_timeout > layer.brpop_timeout


@pytest.mark.skipif(not REDIS_URL, reason="TEST_REDIS_URL names no disposable Redis")
@pytest.mark.django_db(transaction=True)
def test_idle_websockets_stay_connected_on_redis(settings, django_user_model):
    settings.CHANNEL_LAYERS = channel_layers(REDIS_URL)
    staff = Client()
    staff.force_login(django_user_model.objects.create_user("idle-human", is_staff=True))

    async def verify():
        # The two timers race, so several sockets make a collision certain.
        sockets = [connection(staff) for _ in range(5)]
        for socket in sockets:
            await socket.send_input({"type": "websocket.connect"})
            assert (await socket.receive_output(5))["type"] == "websocket.accept"
            assert "connected" in (await socket.receive_output(5))["text"]
        await asyncio.sleep(IDLE_SECONDS)
        await get_channel_layer().group_send(
            GROUP, {"type": "dashboard.changed", "event_type": "after.idle"}
        )
        for socket in sockets:
            assert "after.idle" in (await socket.receive_output(5))["text"]
            await socket.send_input({"type": "websocket.disconnect", "code": 1000})
            await socket.wait(5)

    anyio.run(verify)
