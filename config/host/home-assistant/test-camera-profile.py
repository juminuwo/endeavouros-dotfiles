"""Run with the rendered YAML files staged under the working directory."""
from itertools import product
from pathlib import Path
from types import SimpleNamespace

import jinja2
import yaml

from custom_components.indoor_video.recorder import ROOT, detection_label, mark_motion
from tempfile import NamedTemporaryFile

cfg = yaml.safe_load(Path("camera-profile.yaml").read_text())
automation = yaml.safe_load(Path("video-automation.yaml").read_text())[0]
effective = jinja2.Template(cfg["template"][0]["sensor"][0]["state"])
activities = cfg["template"][1]["binary_sensor"]
alert = jinja2.Template(next(step["variables"]["alert_type"] for step in automation["actions"]
                             if "alert_type" in step.get("variables", {})))
for mode, wifi in product(["Home", "Away", "Auto", "unavailable"], ["home", "not_home", "unknown"]):
    values = {"input_select.camera_profile":mode, "sensor.household_wifi_presence":wifi}
    state = effective.render(states=values.get).strip()
    assert state == {"Home":"home", "Away":"not_home", "Auto":wifi}.get(mode,"unknown")
    for sensor in activities:
        trigger = next(t for t in automation["triggers"] if t.get("entity_id")==sensor["default_entity_id"])
        person = trigger["variables"]["person_sensor"]
        template = jinja2.Template(sensor["state"])
        for p, m in product(["off","on"], repeat=2):
            values.update({"sensor.camera_profile_state":state, person:p, ("binary_sensor.living_room_zone_motion" if trigger["id"]=="Living room" else person[:-6]+"motion"):m})
            result = template.render(is_state=lambda k,v:values[k]==v).strip()
            assert result == str(state=="not_home" and "on" in (p,m))
for p, changed, expected in [("on",1,"Person"),("off",4,"Person"),("off",1,"Motion")]:
    result = alert.render(person_sensor="test",states={"test":SimpleNamespace(state=p,last_changed=changed)},
                          trigger=SimpleNamespace(to_state=SimpleNamespace(last_changed=2)))
    assert result.strip()==expected
assert alert.render(detection_type="Motion").strip()=="Motion"
with NamedTemporaryFile(dir=ROOT) as file:
    assert detection_label("Kitchen",file.name)=="Person"
    mark_motion(file.name)
    assert detection_label("Kitchen",file.name)=="Motion"
print("Mode, tracker, both activity sensors, notification and archive label checks passed")
