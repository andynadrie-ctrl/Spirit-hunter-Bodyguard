"""
menu.py - Main menu, pause menu and settings screen for Spirit Hunter.

Used by game.py like this:

    from menu import MenuManager
    menu = MenuManager(draw_background, get_audio, set_audio, on_new_game, on_back_to_main)

    # in the game loop:
    #   - ESC while playing      -> menu.pause()
    #   - menu.is_open           -> menu.handle_event(event) / menu.draw()
"""

import pygame


class MenuManager:
    MAIN_BUTTONS = ["Jouer", "Paramètres", "Quitter"]
    PAUSE_BUTTONS = ["Continuer", "Paramètres", "Menu principal"]
    SETTINGS_ROWS = ["Musique", "Effets sonores", "Son", "Retour"]

    def __init__(self, draw_background, get_audio, set_audio, on_new_game, on_back_to_main):
        """
        draw_background(surface) : draws the level background (main menu backdrop)
        get_audio()              : returns (music_volume, sfx_volume, muted)
        set_audio(music=None, sfx=None, muted=None) : applies new audio settings
        on_new_game()            : called when the player clicks "Jouer"
        on_back_to_main()        : called when the player leaves the game from the pause menu
        """
        self.draw_background = draw_background
        self.get_audio = get_audio
        self.set_audio = set_audio
        self.on_new_game = on_new_game
        self.on_back_to_main = on_back_to_main

        # "main_menu", "playing", "paused", "settings"
        self.state = "main_menu"
        self.settings_return_state = "main_menu"
        self.selected = 0
        self.dragging_slider = None
        self.frozen_frame = None  # Screenshot of the game shown behind the pause menu

        self.title_font = pygame.font.Font(None, 84)
        self.menu_font = pygame.font.Font(None, 44)
        self.row_font = pygame.font.Font(None, 36)
        self.hint_font = pygame.font.Font(None, 26)

    # ==============================================
    # PUBLIC API
    # ==============================================

    @property
    def is_open(self):
        return self.state != "playing"

    def pause(self):
        """Open the pause menu (takes a screenshot of the current frame)."""
        self.frozen_frame = pygame.display.get_surface().copy()
        self.state = "paused"
        self.selected = 0

    def handle_event(self, event):
        screen = pygame.display.get_surface()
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
        screen = pygame.display.get_surface()
        sw, sh = screen.get_size()
        music, sfx, muted = self.get_audio()

        # Background: frozen game frame (pause) or level background (main menu)
        pause_context = self.state == "paused" or (
            self.state == "settings" and self.settings_return_state == "paused"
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

        titles = {"main_menu": "Spirit Hunter", "paused": "Pause", "settings": "Paramètres"}
        title = self.title_font.render(titles[self.state], True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(sw // 2, int(sh * 0.22))))

        rows = self._get_rows()
        rects = self._get_rects(sw, sh)
        for i, (label, rect) in enumerate(zip(rows, rects)):
            selected = i == self.selected
            if self.state == "settings" and i in (0, 1):
                self._draw_slider_row(screen, rect, label, music if i == 0 else sfx, selected)
            elif self.state == "settings" and i == 2:
                self._draw_button(screen, rect, "Son : coupé" if muted else "Son : activé", selected)
            else:
                self._draw_button(screen, rect, label, selected)

        hints = {
            "main_menu": "Flèches ou souris pour naviguer - Entrée pour valider",
            "paused": "Échap pour reprendre la partie",
            "settings": "Gauche / Droite ou souris pour régler le volume - Échap pour revenir",
        }
        hint = self.hint_font.render(hints[self.state], True, (200, 200, 210))
        screen.blit(hint, hint.get_rect(center=(sw // 2, sh - 30)))

    # ==============================================
    # LOGIC
    # ==============================================

    def _get_rows(self):
        if self.state == "main_menu":
            return self.MAIN_BUTTONS
        if self.state == "paused":
            return self.PAUSE_BUTTONS
        return self.SETTINGS_ROWS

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
        elif self.state == "settings" and self.selected in (0, 1):
            if event.key in (pygame.K_LEFT, pygame.K_q):
                self._change_volume(self.selected, -0.1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._change_volume(self.selected, 0.1)

    def _open_settings(self):
        self.settings_return_state = self.state
        self.state = "settings"
        self.selected = 0

    def _close_settings(self):
        self.state = self.settings_return_state
        self.selected = 1  # Back on the "Paramètres" button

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
                _, _, muted = self.get_audio()
                self.set_audio(muted=not muted)
            elif index == 3:    # Retour
                self._close_settings()

    def _change_volume(self, index, delta):
        music, sfx, _ = self.get_audio()
        current = music if index == 0 else sfx
        self._set_volume(index, round(current + delta, 2))

    def _set_volume(self, index, value):
        value = max(0.0, min(1.0, value))
        if index == 0:
            self.set_audio(music=value)
        else:
            self.set_audio(sfx=value)

    def _set_slider_from_mouse(self, index, mouse_x, rect):
        bar = self._slider_bar(rect)
        self._set_volume(index, (mouse_x - bar.x) / bar.width)

    # ==============================================
    # LAYOUT & DRAWING
    # ==============================================

    def _get_rects(self, sw, sh):
        count = len(self._get_rows())
        width = 520 if self.state == "settings" else 320
        height, gap = 56, 18
        top = int(sh * 0.38)
        x = sw // 2 - width // 2
        return [pygame.Rect(x, top + i * (height + gap), width, height) for i in range(count)]

    @staticmethod
    def _slider_bar(rect):
        return pygame.Rect(rect.right - 215, rect.centery - 6, 190, 12)

    def _draw_button(self, surface, rect, text, selected):
        bg_color = (70, 90, 160) if selected else (35, 35, 50)
        border_color = (255, 255, 255) if selected else (120, 120, 140)
        pygame.draw.rect(surface, bg_color, rect, border_radius=10)
        pygame.draw.rect(surface, border_color, rect, width=2, border_radius=10)
        if text:
            label = self.menu_font.render(text, True, (255, 255, 255))
            surface.blit(label, label.get_rect(center=rect.center))

    def _draw_slider_row(self, surface, rect, text, value, selected):
        self._draw_button(surface, rect, "", selected)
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
