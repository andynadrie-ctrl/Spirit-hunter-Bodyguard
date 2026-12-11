"""
settings.py - Player settings for Spirit Hunter (volumes, fullscreen, key bindings).

The settings are saved in "settings.json" next to this file, so they are
kept between two launches of the game.
"""

import json
import os

import pygame

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

# action name -> default key
DEFAULT_BINDINGS = {
    "left": pygame.K_q,
    "right": pygame.K_d,
    "block": pygame.K_s,
    "jump": pygame.K_SPACE,
    "dodge": pygame.K_j,
    "attack": pygame.K_u,
}


class Settings:
    def __init__(self):
        self.music_volume = 0.5
        self.sfx_volume = 0.6
        self.muted = False
        self.fullscreen = True          # The game starts in fullscreen by default
        self.bindings = dict(DEFAULT_BINDINGS)
        self.load()

    def reset_bindings(self):
        # Update in place: game.py keeps a reference to this same dict
        self.bindings.update(DEFAULT_BINDINGS)

    def load(self):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return

        for attr in ("music_volume", "sfx_volume"):
            value = data.get(attr)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                setattr(self, attr, max(0.0, min(1.0, float(value))))

        for attr in ("muted", "fullscreen"):
            value = data.get(attr)
            if isinstance(value, bool):
                setattr(self, attr, value)

        saved = data.get("bindings")
        if isinstance(saved, dict):
            loaded = dict(DEFAULT_BINDINGS)
            for action in loaded:
                key = saved.get(action)
                if isinstance(key, int) and not isinstance(key, bool):
                    loaded[action] = key
            # Ignore the file if two actions share the same key
            if len(set(loaded.values())) == len(loaded):
                self.bindings.update(loaded)

    def save(self):
        data = {
            "music_volume": self.music_volume,
            "sfx_volume": self.sfx_volume,
            "muted": self.muted,
            "fullscreen": self.fullscreen,
            "bindings": self.bindings,
        }
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError as e:
            print(f"Could not save settings: {e}")
