"""Arcade colors and the player's saved appearance settings."""
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


@dataclass(frozen=True)
class Palette:
    background: str
    panel: str
    card: str
    border: str
    ink: str
    muted: str
    accent: str
    warm: str
    green: str
    selection: str
    selected_ink: str


DARK = Palette("#171c21", "#22282b", "#2a3235", "#52605e", "#f4eddc", "#b6c0b9",
               "#80d9c4", "#f4b670", "#c5e28f", "#85dbc5", "#15211e")
LIGHT = Palette("#f4eee0", "#ebe3d2", "#e4d9c4", "#9d917b", "#2b312b", "#54584a",
                "#216758", "#8b471f", "#456425", "#2d6c5e", "#fff8e9")
CHESS_PIECE_STYLES = ("Classic", "Modern", "Letters")


@dataclass
class Appearance:
    light: bool = False
    chess_pieces: str = "Classic"
    _path: Path | None = field(default=None, repr=False)
    sound_muted: bool = False

    @classmethod
    def load(cls):
        base = os.environ.get("XDG_CONFIG_HOME")
        path = (Path(base) if base else Path.home() / ".config") / "retro-arcade" / "appearance.json"
        settings = cls(_path=path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return settings
        if isinstance(data, dict):
            settings.light = data.get("light") is True
            settings.sound_muted = data.get("sound_muted") is True
            if data.get("chess_pieces") in CHESS_PIECE_STYLES:
                settings.chess_pieces = data["chess_pieces"]
        return settings

    @property
    def colors(self):
        return LIGHT if self.light else DARK

    def toggle(self):
        self.light = not self.light
        self.save()

    def save(self):
        if self._path is None:
            return
        temporary_path = None
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self._path.parent,
                                    delete=False) as handle:
                temporary_path = Path(handle.name)
                json.dump({"light": self.light, "chess_pieces": self.chess_pieces,
                           "sound_muted": self.sound_muted}, handle)
            temporary_path.replace(self._path)
        except OSError:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass
