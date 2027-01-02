"""Exercise the installed event handler without a live event or phone push."""
import asyncio
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, Mock
from custom_components import indoor_video as video

async def main():
    hass = Mock()
    hass.async_create_background_task = lambda coro, name: asyncio.create_task(coro)
    hass.config_entries.async_entries.return_value = [Obj(title="Test Garden", entry_id="TEST")]
    hass.states.is_state.side_effect = lambda key, val: key == "sensor.camera_profile_state" and val == "not_home"
    video.async_register_panel = AsyncMock()
    video.capture = AsyncMock(return_value=None)
    video.setup_garage = Mock()
    video.setup_arrivals = Mock()
    video.setup_transitions = Mock()
    await video.async_setup(hass, {})
    video.async_register_panel.assert_any_await(
        hass, "camera", "house-camera-index", sidebar_title="Camera", sidebar_icon="mdi:cctv",
        module_url="/local/camera-index.js?v=5", embed_iframe=False)
    video.async_register_panel.assert_any_await(
        hass, "overview", "house-overview", sidebar_title="Overview", sidebar_icon="mdi:home-outline",
        module_url="/local/home-overview.js?v=3", embed_iframe=False)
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
