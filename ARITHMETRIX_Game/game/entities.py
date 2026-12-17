
import pygame
from settings import (
    PLAYER_GENDER,
    PLAYER_MAX_HP,
    MONSTER_MAX_HP,
    PLAYER_SCALE,
    MONSTER_SCALE,
)
from .asset_loader import AssetLoader


class Animation:
    def __init__(self, frames, frame_duration=0.12, loop=True):
        self.frames = frames
        self.frame_duration = frame_duration
        self.loop = loop
        self.frame_index = 0
        self.elapsed = 0.0
        self.finished = False

    @property
    def image(self):
        return self.frames[self.frame_index]

    def update(self, dt):
        if self.finished or len(self.frames) <= 1:
            return
        self.elapsed += dt
        while self.elapsed >= self.frame_duration:
            self.elapsed -= self.frame_duration
            if self.frame_index < len(self.frames) - 1:
                self.frame_index += 1
            elif self.loop:
                self.frame_index = 0
            else:
                self.finished = True
                break


class SpriteLibrary:
    """Loads sprite strips and knows the frame size of each supplied animation."""

    def __init__(self, gender=None):
        gender = (gender or PLAYER_GENDER).capitalize()
        if gender not in ("Male", "Female"):
            gender = "Male"

        if gender == "Female":
            self.player_animations = {
                "idle": AssetLoader.strip("sprites/player_female_idle.png", 64, 96),
                "attack": AssetLoader.strip("sprites/player_female_attack.png", 128, 96),
                "death": AssetLoader.strip("sprites/player_female_death.png", 96, 96),
            }
        else:
            self.player_animations = {
                "idle": AssetLoader.strip("sprites/player_male_idle.png", 64, 96),
                "attack": AssetLoader.strip("sprites/player_male_attack.png", 96, 96),
                "death": AssetLoader.strip("sprites/player_male_death.png", 96, 96),
            }

        self.monster_animations = {
            "idle": AssetLoader.strip("sprites/monster_idle.png", 64, 64),
            "attack": AssetLoader.strip("sprites/monster_attack.png", 96, 64),
            "hurt": AssetLoader.strip("sprites/monster_hurt.png", 96, 64),
            "death": AssetLoader.strip("sprites/monster_death.png", 96, 64),
        }


class Character:
    """Base class for every battle character. HP is encapsulated."""

    def __init__(self, name, max_hp, animations, scale, recoil_direction=0):
        self.name = name
        self._max_hp = max_hp
        self._hp = max_hp
        self._animations = animations
        self._scale = scale
        self._recoil_direction = recoil_direction
        self._recoil = 0.0
        self._flash_time = 0.0
        self._current_animation = "idle"
        self._animation = Animation(animations["idle"], 0.14, True)

    @property
    def hp(self):
        return self._hp

    @property
    def max_hp(self):
        return self._max_hp

    @property
    def alive(self):
        return self._hp > 0

    @property
    def animation_finished(self):
        return self._animation.finished

    def play_animation(self, name, loop=False, force=False):
        if name not in self._animations:
            return
        if self._current_animation == name and not force:
            return
        durations = {
            "idle": 0.14,
            "attack": 0.10,
            "hurt": 0.09,
            "death": 0.15,
        }
        self._current_animation = name
        self._animation = Animation(
            self._animations[name],
            durations.get(name, 0.12),
            loop,
        )

    def take_damage(self, amount):
        actual = min(max(0, int(amount)), self._hp)
        self._hp = max(0, self._hp - actual)
        self._flash_time = 0.24
        self._recoil = 16.0
        return actual

    def attack(self):
        raise NotImplementedError("Subclasses must implement attack().")

    def die(self):
        if "death" in self._animations:
            self.play_animation("death", loop=False, force=True)

    def update(self, dt):
        self._animation.update(dt)
        if (
            self._current_animation not in ("idle", "death")
            and self._animation.finished
        ):
            self.play_animation("idle", loop=True, force=True)

        self._flash_time = max(0.0, self._flash_time - dt)
        self._recoil = max(0.0, self._recoil - 75.0 * dt)

    def draw(self, surface, center_x, bottom_y):
        frame = self._animation.image
        width = max(1, int(frame.get_width() * self._scale))
        height = max(1, int(frame.get_height() * self._scale))
        sprite = pygame.transform.scale(frame, (width, height))

        if self._flash_time > 0:
            flash = pygame.Surface(sprite.get_size(), pygame.SRCALPHA)
            flash.fill((255, 55, 55, 90))
            sprite = sprite.copy()
            sprite.blit(flash, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        x = center_x + self._recoil_direction * self._recoil
        rect = sprite.get_rect(midbottom=(int(x), int(bottom_y)))
        pygame.draw.ellipse(
            surface,
            (15, 25, 20, 90),
            pygame.Rect(rect.centerx - width // 3, bottom_y - 8, width * 2 // 3, 14),
        )
        surface.blit(sprite, rect)
        return rect


class Player(Character):
    def __init__(self, animations):
        super().__init__(
            "Player",
            PLAYER_MAX_HP,
            animations,
            PLAYER_SCALE,
            recoil_direction=-1,
        )

    def attack(self):
        self.play_animation("attack", loop=False, force=True)

    def take_damage(self, amount):
        # No dedicated player-hurt sheet was included; use a short hit flash and recoil.
        return super().take_damage(amount)


class Monster(Character):
    def __init__(self, animations):
        super().__init__(
            "Monster",
            MONSTER_MAX_HP,
            animations,
            MONSTER_SCALE,
            recoil_direction=1,
        )

    def attack(self):
        self.play_animation("attack", loop=False, force=True)

    def take_damage(self, amount):
        actual = super().take_damage(amount)
        if self.alive:
            self.play_animation("hurt", loop=False, force=True)
        else:
            self.die()
        return actual
