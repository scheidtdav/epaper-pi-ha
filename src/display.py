import asyncio
from typing import Any, Dict, List
from PIL import Image, ImageDraw, ImageFont
from opendisplay import OpenDisplayDevice, FitMode

from components.base_component import BaseComponent


class Display:
    DISPLAY_UPDATE_TIMEOUT: int = 300  # you should not update more often than every 5 mins
    _entities: List[BaseComponent]
    _current_entity_index: int = 0

    def __init__(self, display_config: dict, entities: List[BaseComponent]) -> None:
        self._entities: List[BaseComponent] = entities
        self._initialized: bool = False
        self._dimensions: tuple[int, int] = (
            display_config["height_in_pixel"],
            display_config["width_in_pixel"],
        )

        self._device_kwargs: Dict[str, Any] = {}
        if display_config.get("mac_address"):
            self._device_kwargs["mac_address"] = display_config["mac_address"]
        if display_config.get("device_name"):
            self._device_kwargs["device_name"] = display_config["device_name"]
        if not self._device_kwargs:
            raise ValueError(
                "config [display] needs 'mac_address' or 'device_name' of the OpenDisplay tag"
            )
        if display_config.get("key_store"):
            self._device_kwargs["key_store"] = display_config["key_store"]

        self._fit: FitMode = getattr(FitMode, str(display_config.get("fit", "CONTAIN")).upper())
        self._push_lock: asyncio.Lock = asyncio.Lock()
        self._init_screen_shown: bool = False

    def mark_initialized(self) -> None:
        """Mark that initial data has been fetched."""
        self._initialized = True

    async def _push(self, image: Image.Image) -> None:
        """Upload an image to the OpenDisplay tag over BLE, serialized against concurrent pushes."""
        async with self._push_lock:
            async with OpenDisplayDevice(**self._device_kwargs) as device:
                await device.upload_image(image, fit=self._fit)

    async def _show_init_screen(self) -> None:
        """Show initialization screen."""
        img: Image.Image = Image.new("RGB", self._dimensions, color=(255, 255, 255))
        draw: ImageDraw.ImageDraw = ImageDraw.Draw(img)

        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
        except Exception:
            font = ImageFont.load_default()

        text: str = "Initializing..."
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width: int = bbox[2] - bbox[0]
        text_height: int = bbox[3] - bbox[1]

        x: int = (self._dimensions[0] - text_width) // 2
        y: int = (self._dimensions[1] - text_height) // 2

        draw.text((x, y), text, font=font, fill=(0, 0, 0))

        await self._push(img)
        self._init_screen_shown = True

    def cycle(self) -> None:
        asyncio.get_running_loop().create_task(self._cycle_async())

    async def _cycle_async(self) -> None:
        print("called cycle")
        if not self._initialized:
            return

        for i in range(len(self._entities)):
            next_index: int = (self._current_entity_index + 1 + i) % len(self._entities)
            if self._entities[next_index].has_content():
                self._current_entity_index = next_index
                await self._push(self.get_current_entity().render())
                return

    def get_current_entity(self) -> BaseComponent:
        return self._entities[self._current_entity_index]

    async def _update_once(self) -> None:
        if not self._initialized:
            for i, entity in enumerate(self._entities):
                if entity.has_content():
                    print(f"Initial data fetched for {entity._entity_id}, switching to normal display")
                    self._initialized = True
                    self._current_entity_index = i
                    await self._push(entity.render())
                    return
            if not self._init_screen_shown:
                print("Still waiting for initial data...")
                await self._show_init_screen()
            return

        for i in range(self._current_entity_index + 1):
            entity: BaseComponent = self._entities[i]
            if not entity.has_content():
                print(f"no content for {entity._entity_id}")
                continue

            print(f"render component {entity._entity_id}")
            self._current_entity_index = i
            await self._push(entity.render())
            return

    async def update(self) -> None:
        while True:
            try:
                await self._update_once()
            except Exception as e:
                print(f"Display update failed: {e}")
            # Use a shorter timeout while waiting for initial data
            timeout = 5 if not self._initialized else self.DISPLAY_UPDATE_TIMEOUT
            await asyncio.sleep(timeout)

    def trigger_update(self) -> None:
        asyncio.get_running_loop().create_task(self._update_once())
