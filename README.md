# Roblox Death Alert 0.2.00

Windows desktop app that watches the visible Roblox client's hotbar using screen pixels, not game injection or Roblox APIs. No death-image calibration required.

## Setup
1. Download the EXE from GitHub Releases and run it.
2. In your Discord server, create a webhook in a channel you can access (Edit Channel → Integrations → Webhooks).
3. Enable Discord Developer Mode, right-click your Discord profile, and copy your user ID.
4. Paste the webhook URL and user ID into the app. Click Test Discord to verify your ping.
5. Click Start, focus Roblox and select any item in the bottom hotbar. Leave Roblox focused and visible.

The detector searches the bottom area of the live client for the blue square outline, without fixed slot positions or a fixed resolution. A selection must be observed twice before the system arms. It then alerts once after the configured delay (default 3 seconds) without a selection and rearms when an item is selected again. An unfocused, minimized or unavailable window pauses monitoring and resets the absence timer. Keep the Roblox window fully on screen. Settings are stored locally under AppData; keep your webhook private.

This is an absence-of-selection alert, not a direct death event: manually deselecting a tool, hiding the hotbar, game UI changes or other similarly colored square outlines can affect detection. Supported layouts are the standard blue-square hotbar shown in the example, at sizes that still render the outline clearly. Discord delivery is subject to connectivity and permissions.

## Development
Install Python 3.12 on Windows, then run `pip install pillow numpy pyinstaller`, `python -m unittest -v test_detector` and `python app.py`. GitHub Actions builds and publishes the standalone Windows EXE.
