---
name: home-assistant
description: Read live Home Assistant entity states and operate lights or switches on MAIN using the local Home Assistant CLI.
---

# Home Assistant

Use `~/.local/bin/home-assistant` on MAIN from the local terminal. Read an entity with `home-assistant state ENTITY`. Run `home-assistant on ENTITY` or `home-assistant off ENTITY` when the user requests that change, then read its state to verify the result. `home-assistant status` checks API connectivity and authentication. `switch.garden_light` is the WiZ garden light.

The CLI uses the user's encrypted Home Assistant credential. Keep it inside the CLI. If enrollment is missing or authentication fails, report the CLI error and have the user authorize enrollment locally in their browser. Do not ask them to paste a token into chat.
