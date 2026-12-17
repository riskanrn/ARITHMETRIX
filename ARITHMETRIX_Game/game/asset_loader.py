import pygame
from settings import ASSET_DIR

class AssetLoader:
    """Centralized image loader with a small cache for repeated assets."""

    _image_cache = {}

    @classmethod
    def image(cls, relative_path):
        path = ASSET_DIR / relative_path
        key = str(path)
        if key not in cls._image_cache:
            if not path.exists():
                raise FileNotFoundError(f"Asset tidak ditemukan: {path}")
            cls._image_cache[key] = pygame.image.load(key).convert_alpha()
        return cls._image_cache[key]

    @classmethod
    def strip(cls, relative_path, frame_width, frame_height):
        """Split a horizontal sprite sheet into individual frames."""
        sheet = cls.image(relative_path)
        frames = []
        for x in range(0, sheet.get_width(), frame_width):
            if x + frame_width <= sheet.get_width():
                frame = sheet.subsurface(
                    pygame.Rect(x, 0, frame_width, frame_height)
                ).copy()
                frames.append(frame)
        if not frames:
            raise ValueError(f"Sprite sheet kosong atau ukuran frame salah: {relative_path}")
        return frames
