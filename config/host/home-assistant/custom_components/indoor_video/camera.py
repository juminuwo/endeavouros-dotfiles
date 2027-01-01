from homeassistant.components.camera import Camera, CameraEntityFeature, async_get_image
from .recorder import source

async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([
        Live("Kitchen", "camera.kitchen_example_house_kitchen_snapshots_fluent"),
        Live("Living room", "camera.example_house_living_room_snapshots_fluent"),
    ])

class Live(Camera):
    _attr_supported_features = CameraEntityFeature.STREAM
    _attr_should_poll = False
    def __init__(self, room, snapshot):
        super().__init__()
        self._attr_name = "Kitchen video" if room == "Kitchen" else "Living video"
        self._attr_unique_id = "indoor_" + room.lower().replace(" ", "_")
        self.url = source(room)
        self.snapshot = snapshot

    async def stream_source(self):
        return self.url

    async def async_camera_image(self, width=None, height=None):
        return (await async_get_image(self.hass, self.snapshot)).content
