# ePaper Pi for Home Assistant
A HomeAssistant-connected Raspberry Pi that renders useful information and pushes it over Bluetooth Low Energy to an [OpenDisplay](https://opendisplay.org/) e-paper tag using [py-opendisplay](https://github.com/OpenDisplay/py-opendisplay).

## Hardware Setup

Parts List:

- Raspberry Pi Zero W (sender: fetches data from Home Assistant, renders images, uploads them over BLE)
- An OpenDisplay-compatible receiver tag (e.g. a Seeed XIAO nRF52840 or ESP32-S3 board with a supported e-paper panel, or a ready-made kit from the [OpenDisplay hardware guide](https://opendisplay.org/what-hardware-to-buy.html)) flashed with the [OpenDisplay firmware](https://opendisplay.org/firmware/)
- SD card
- Power supply

The Pi's GPIO buttons are optional: `D6` cycles through components, `D5` triggers the current component's action (e.g. checking off a todo item).

## Installation

1. Prepare the Raspberry Pi Zero W:
  - Download and flash Raspberry Pi OS Lite onto your SD card
  - `sudo apt-get update && sudo apt-get -y upgrade`
  - `sudo apt-get install -y python3-pip bluez fonts-dejavu-core`
  - `pip3 install -r src/requirements.txt`
  - Clone this repo and `cd` into `src/`

## Configuration

Copy `src/config.example.toml` to `src/config.toml` and fill in the variables:

- `[home_assistant]`: websocket URL, long-lived access token, entity IDs, poll interval
- `[display]`: `mac_address` (or `device_name`) of your OpenDisplay tag — find it with `opendisplay discover` or any BLE scanner. For firmware 3.0 claimed devices, import the device key into the key store (`~/.config/opendisplay/keys.json`, or set `key_store`). `width_in_pixel`/`height_in_pixel` set the render target size; `fit` controls how the image is scaled onto the panel (`CONTAIN`, `COVER`, `STRETCH`)
- `[buttons]`: GPIO pins and their actions

Run with `python3 main.py`.

## Developing

### Building Components

#### `fetch_data` Method

#### `render` Method

To accelerate local development of views, you can simply render the component to a png and show the result using a mock, e.g. for a sensor:
```python
from unittest.mock import Mock
from components.sensor import Sensor
s = Sensor("test", (250, 122))
s._has_content = True

s.entity = Mock()
s.entity.state = 42
... # set all other required data

# call this every time you change something about the render method
img = s.render()

# this should open a window with the image rendered,
# call this again after calling s.render()
img.show() 
```
