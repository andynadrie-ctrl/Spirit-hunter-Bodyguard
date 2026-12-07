"""
menu.py - Main menu, pause menu, settings and key bindings screens for Spirit Hunter.

Used by game.py like this:

    from menu import MenuManager
    menu = MenuManager(settings, get_screen, draw_background,
                       on_new_game, on_back_to_main, on_audio_changed, on_display_changed)

    # in the game loop:
    #   - ESC while playing      -> menu.pause()
    #   - menu.is_open           -> menu.handle_event(event) / menu.draw()
"""

import pygame

# Actions that can be rebound: (name in settings.bindings, label shown in the menu)
CONTROL_ACTIONS = [
    ("left", "Aller à gauche"),
    ("right", "Aller à droite"),
    ("block", "Bloquer"),
    ("jump", "Sauter"),
    ("dodge", "Esquive"),
    ("attack", "Attaque"),
]
ACTION_LABELS = dict(CONTROL_ACTIONS)

# Keys used by the game itself (pause, mute, restart): they cannot be rebound
RESERVED_KEYS = {pygame.K_m: "M", pygame.K_r: "R"}

KEY_LABELS = {
    "space": "Espace",
    "up": "Haut",
    "down": "Bas",
    "left": "Gauche",
    "right": "Droite",
    "return": "Entrée",
    "enter": "Entrée",
    "tab": "Tab",
    "backspace": "Retour arrière",
    "left shift": "Maj gauche",
    "right shift": "Maj droite",
    "left ctrl": "Ctrl gauche",
    "right ctrl": "Ctrl droite",
    "left alt": "Alt gauche",
    "right alt": "Alt droite",
    "caps lock": "Verr. Maj",
}


def key_label(code):
    name = pygame.key.name(code)
    if not name:
        return f"Touche {code}"
    return KEY_LABELS.get(name, name.upper())


class MenuManager:
    MAIN_BUTTONS = ["Jouer", "Paramètres", "Quitter"]
    PAUSE_BUTTONS = ["Continuer", "Paramètres", "Menu principal"]
    SETTINGS_ROWS = ["Musique", "Effets sonores", "Son", "Plein écran", "Touches", "Retour"]

    # Layout of each screen, in fractions of the screen height
    LAYOUTS = {
        "main_menu": dict(width=320, height=56, gap=18, top=0.38, title_y=0.22, big_title=True),
        "paused": dict(width=320, height=56, gap=18, top=0.38, title_y=0.22, big_title=True),
        "settings": dict(width=520, height=46, gap=12, top=0.30, title_y=0.15, big_title=False),
        "controls": dict(width=520, height=42, gap=10, top=0.235, title_y=0.11, big_title=False),
    }

    TITLES = {
        "main_menu": "Spirit Hunter",
        "paused": "Pause",
        "settings": "Paramètres",
        "controls": "Touches",
    }

    def __init__(
        self,
        settings,
        get_screen,
        draw_background,
        on_new_game,
        on_back_to_main,
        on_audio_changed,
        on_display_changed,
    ):
        """
        settings           : Settings object (see settings.py)
        get_screen()       : returns the surface the game is drawn on
        draw_background(s) : draws the level background on surface s (main menu backdrop)
        on_new_game()      : called when the player clicks "Jouer"
        on_back_to_main()  : called when the player leaves the game from the pause menu
        on_audio_changed() : called after a volume / mute change
        on_display_changed(): called after the fullscreen option changed
        """
        self.settings = settings
        self.get_screen = get_screen
        self.draw_background = draw_background
        self.on_new_game = on_new_game
        self.on_back_to_main = on_back_to_main
        self.on_audio_changed = on_audio_changed
        self.on_display_changed = on_display_changed

        # "main_menu", "playing", "paused", "settings", "controls"
        self.state = "main_menu"
        self.settings_return_state = "main_menu"
        self.selected = 0
        self.dragging_slider = None
        self.capturing = None           # Index of the action waiting for a new key
        self.message = ""
        self.message_until = 0
        self.frozen_frame = None        # Screenshot of the game shown behind the pause menu

        self.title_font_big = pygame.font.Font(None, 84)
        self.title_font_small = pygame.font.Font(None, 62)
        self.menu_font = pygame.font.Font(None, 44)
        self.row_font = pygame.font.Font(None, 34)
        self.hint_font = pygame.font.Font(None, 26)

    # ==============================================
    # PUBLIC API
    # ==============================================

    @property
    def is_open(self):
        return self.state != "playing"

    def pause(self):
        """Open the pause menu (takes a screenshot of the current frame)."""
        self.frozen_frame = self.get_screen().copy()
        self.state = "paused"
        self.selected = 0

    def handle_event(self, event):
        """Event positions must already be in game-screen coordinates."""
        # Waiting for a new key: nothing else is handled
        if self.capturing is not None:
            if event.type == pygame.KEYDOWN:
                self._handle_capture_key(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.capturing = None
            return

        screen = self.get_screen()
        rects = self._get_rects(*screen.get_size())

        if event.type == pygame.KEYDOWN:
            self._handle_key(event)

        elif event.type == pygame.MOUSEMOTION:
            if self.dragging_slider is not None and self.dragging_slider < len(rects):
                self._set_slider_from_mouse(
                    self.dragging_slider, event.pos[0], rects[self.dragging_slider]
                )
            else:
                for i, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        self.selected = i

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(rects):
                if not rect.collidepoint(event.pos):
                    continue
                self.selected = i
                if self.state == "settings" and i in (0, 1):
                    if self._slider_bar(rect).inflate(20, 30).collidepoint(event.pos):
                        self.dragging_slider = i
                        self._set_slider_from_mouse(i, event.pos[0], rect)
                else:
                    self._activate(i)
                break

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging_slider = None

    def draw(self):
        screen = self.get_screen()
        sw, sh = screen.get_size()
        layout = self.LAYOUTS[self.state]

        # Background: frozen game frame (pause) or level background (main menu)
        pause_context = self.state == "paused" or (
            self.state in ("settings", "controls") and self.settings_return_state == "paused"
        )
        if pause_context and self.frozen_frame is not None:
            frame = self.frozen_frame
            if frame.get_size() != (sw, sh):
                frame = pygame.transform.scale(frame, (sw, sh))
            screen.blit(frame, (0, 0))
        else:
            screen.fill((10, 10, 15))
            self.draw_background(screen)

        overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (0, 0))

        title_font = self.title_font_big if layout["big_title"] else self.title_font_small
        title = title_font.render(self.TITLES[self.state], True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(sw // 2, int(sh * layout["title_y"]))))

        rows = self._get_rows()
        rects = self._get_rects(sw, sh)
        for i, (label, rect) in enumerate(zip(rows, rects)):
            selected = i == self.selected
            if self.state == "settings":
                self._draw_settings_row(screen, i, label, rect, selected)
            elif self.state == "controls":
                self._draw_controls_row(screen, i, label, rect, selected)
            else:
                self._draw_button(screen, rect, label, selected, self.menu_font)

        # Bottom line: temporary message, otherwise a hint
        if pygame.time.get_ticks() < self.message_until:
            text, color = self.message, (255, 220, 80)
        else:
            text, color = self._hint(), (200, 200, 210)
        hint = self.hint_font.render(text, True, color)
        screen.blit(hint, hint.get_rect(center=(sw // 2, sh - 28)))

    # ==============================================
    # LOGIC
    # ==============================================

    def _get_rows(self):
        if self.state == "main_menu":
            return self.MAIN_BUTTONS
        if self.state == "paused":
            return self.PAUSE_BUTTONS
        if self.state == "settings":
            return self.SETTINGS_ROWS
        return [label for _, label in CONTROL_ACTIONS] + ["Réinitialiser les touches", "Retour"]

    def _hint(self):
        hints = {
            "main_menu": "Flèches ou souris pour naviguer - Entrée pour valider",
            "paused": "Échap pour reprendre la partie",
            "settings": "Gauche / Droite ou souris pour régler le volume - Échap pour revenir",
            "controls": "Entrée ou clic pour changer une touche - Fixes : Échap, M, R",
        }
        return hints[self.state]

    def _show_message(self, text, duration=2500):
        self.message = text
        self.message_until = pygame.time.get_ticks() + duration

    def _handle_key(self, event):
        count = len(self._get_rows())

        if event.key in (pygame.K_UP, pygame.K_z):
            self.selected = (self.selected - 1) % count
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % count
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._activate(self.selected)
        elif event.key == pygame.K_ESCAPE:
            if self.state == "paused":
                self.state = "playing"
            elif self.state == "settings":
                self._close_settings()
            elif self.state == "controls":
                self._close_controls()
        elif self.state == "settings" and self.selected in (0, 1):
            if event.key in (pygame.K_LEFT, pygame.K_q):
                self._change_volume(self.selected, -0.1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._change_volume(self.selected, 0.1)

    def _handle_capture_key(self, event):
        action = CONTROL_ACTIONS[self.capturing][0]
        bindings = self.settings.bindings

        if event.key == pygame.K_ESCAPE:
            self.capturing = None
            return

        if event.key in RESERVED_KEYS:
            self._show_message(f"La touche {RESERVED_KEYS[event.key]} est réservée")
            return

        # If another action already uses this key, the two actions swap their keys
        old_key = bindings[action]
        for other, key in bindings.items():
            if other != action and key == event.key:
                bindings[other] = old_key
                self._show_message(f"Touches échangées avec « {ACTION_LABELS[other]} »")
        bindings[action] = event.key

        self.capturing = None
        self.settings.save()

    def _open_settings(self):
        self.settings_return_state = self.state
        self.state = "settings"
        self.selected = 0

    def _close_settings(self):
        self.settings.save()
        self.state = self.settings_return_state
        self.selected = 1  # Back on the "Paramètres" button

    def _open_controls(self):
        self.state = "controls"
        self.selected = 0

    def _close_controls(self):
        self.settings.save()
        self.state = "settings"
        self.selected = 4  # Back on the "Touches" row

    def _activate(self, index):
        if self.state == "main_menu":
            if index == 0:      # Jouer
                self.on_new_game()
                self.state = "playing"
            elif index == 1:    # Paramètres
                self._open_settings()
            else:               # Quitter
                pygame.event.post(pygame.event.Event(pygame.QUIT))

        elif self.state == "paused":
            if index == 0:      # Continuer
                self.state = "playing"
            elif index == 1:    # Paramètres
                self._open_settings()
            else:               # Menu principal
                self.on_back_to_main()
                self.state = "main_menu"
                self.selected = 0

        elif self.state == "settings":
            if index == 2:      # Son coupé / activé
                self.settings.muted = not self.settings.muted
                self.on_audio_changed()
            elif index == 3:    # Plein écran
                self.settings.fullscreen = not self.settings.fullscreen
                self.on_display_changed()
            elif index == 4:    # Touches
                self._open_controls()
            elif index == 5:    # Retour
                self._close_settings()

        elif self.state == "controls":
            if index < len(CONTROL_ACTIONS):
                self.capturing = index
            elif index == len(CONTROL_ACTIONS):     # Réinitialiser
                self.settings.reset_bindings()
                self.settings.save()
                self._show_message("Touches réinitialisées")
            else:                                   # Retour
                self._close_controls()

    def _change_volume(self, index, delta):
        current = self.settings.music_volume if index == 0 else self.settings.sfx_volume
        self._set_volume(index, round(current + delta, 2))

    def _set_volume(self, index, value):
        value = max(0.0, min(1.0, value))
        if index == 0:
            self.settings.music_volume = value
        else:
            self.settings.sfx_volume = value
        self.on_audio_changed()

    def _set_slider_from_mouse(self, index, mouse_x, rect):
        bar = self._slider_bar(rect)
        self._set_volume(index, (mouse_x - bar.x) / bar.width)

    # ==============================================
    # LAYOUT & DRAWING
    # ==============================================

    def _get_rects(self, sw, sh):
        layout = self.LAYOUTS[self.state]
        count = len(self._get_rows())
        x = sw // 2 - layout["width"] // 2
        top = int(sh * layout["top"])
        step = layout["height"] + layout["gap"]
        return [
            pygame.Rect(x, top + i * step, layout["width"], layout["height"])
            for i in range(count)
        ]

    @staticmethod
    def _slider_bar(rect):
        return pygame.Rect(rect.right - 215, rect.centery - 6, 190, 12)

    def _draw_button(self, surface, rect, text, selected, font):
        bg_color = (70, 90, 160) if selected else (35, 35, 50)
        border_color = (255, 255, 255) if selected else (120, 120, 140)
        pygame.draw.rect(surface, bg_color, rect, border_radius=10)
        pygame.draw.rect(surface, border_color, rect, width=2, border_radius=10)
        if text:
            label = font.render(text, True, (255, 255, 255))
            surface.blit(label, label.get_rect(center=rect.center))

    def _draw_settings_row(self, surface, index, label, rect, selected):
        s = self.settings
        if index in (0, 1):
            self._draw_slider_row(
                surface, rect, label, s.music_volume if index == 0 else s.sfx_volume, selected
            )
        elif index == 2:
            self._draw_button(
                surface, rect, "Son : coupé" if s.muted else "Son : activé", selected, self.row_font
            )
        elif index == 3:
            self._draw_button(
                surface,
                rect,
                "Plein écran : activé" if s.fullscreen else "Plein écran : désactivé",
                selected,
                self.row_font,
            )
        elif index == 4:
            self._draw_button(surface, rect, "Configurer les touches", selected, self.row_font)
        else:
            self._draw_button(surface, rect, label, selected, self.row_font)

    def _draw_controls_row(self, surface, index, label, rect, selected):
        if index >= len(CONTROL_ACTIONS):
            self._draw_button(surface, rect, label, selected, self.row_font)
            return

        action = CONTROL_ACTIONS[index][0]
        self._draw_button(surface, rect, "", selected, self.row_font)

        name = self.row_font.render(label, True, (255, 255, 255))
        surface.blit(name, name.get_rect(midleft=(rect.x + 18, rect.centery)))

        if self.capturing == index:
            text, color = "Appuyez sur une touche...", (255, 220, 80)
        else:
            text, color = key_label(self.settings.bindings[action]), (150, 230, 170)
        value = self.row_font.render(text, True, color)
        surface.blit(value, value.get_rect(midright=(rect.right - 18, rect.centery)))

    def _draw_slider_row(self, surface, rect, text, value, selected):
        self._draw_button(surface, rect, "", selected, self.row_font)
        label = self.row_font.render(text, True, (255, 255, 255))
        surface.blit(label, label.get_rect(midleft=(rect.x + 18, rect.centery)))

        bar = self._slider_bar(rect)
        pygame.draw.rect(surface, (60, 60, 75), bar, border_radius=6)
        fill = bar.copy()
        fill.width = int(bar.width * value)
        if fill.width > 0:
            pygame.draw.rect(surface, (46, 204, 113), fill, border_radius=6)
        pygame.draw.circle(
            surface, (240, 240, 245), (bar.x + int(bar.width * value), bar.centery), 10
        )
