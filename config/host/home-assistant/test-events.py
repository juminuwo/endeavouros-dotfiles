"""Exercise the installed event handler without a live event or phone push."""
import asyncio
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, Mock
from custom_components import indoor_video as video

async def main():
    hass = Mock()
    hass.async_create_background_task = lambda coro, name: asyncio.create_task(coro)
    hass.config_entries.async_entries.return_value = [Obj(title="Test Garden", entry_id="TEST")]
    hass.states.is_state.side_effect = lambda key, val: key.startswith("sensor.")
    video.async_register_panel = AsyncMock()
    video.capture = AsyncMock()
    await video.async_setup(hass, {})
    event = hass.services.async_register.call_args.args[2]
    async def send(room):
        return await event(Obj(data=dict(room=room, timestamp=1700000000, sensor="binary_sensor.test")))
    garden = await send("Garden")
    assert garden["clip"] == "/security-clip/Garden/TEST/20231114221320"
    assert garden["live"] == "/security-clip/Garden/TEST/00001114221320"
    for room, folder in (("Kitchen","Kitchen"),("Living room","Living-Room")):
        result = await send(room)
        assert result == await send(room)
        assert result["clip"].startswith("/security-clip/"+folder+"/event-")
        assert result["live"].startswith("/security-clip/"+folder+"/event-0000")
    await asyncio.sleep(0)
    assert video.capture.await_count == 2
    hass.states.is_state.side_effect = lambda *args: False
    assert await send("Kitchen") == {}
    print("Presence, duplicate events, both rooms and Garden timestamp passed")
asyncio.run(main())
