import json
import os
import pygame

pygame.mixer.pre_init(44100, -16, 2, 2048)
pygame.init()
pygame.mixer.init()

# Player settings (volumes, fullscreen, key bindings), saved in settings.json
settings = Settings()
bindings = settings.bindings   # action -> key. Edited in place by the key bindings menu

# ==================================================
# BACKGROUND MUSIC MANAGER
# ==================================================

MUSIC_VOLUME = 0.5
music_muted = False
current_music_track = None

WELCOME_TRACK = "only-you-danijel-zambo-main-version-39729-01-59"
GAME_TRACK = "way-out-distrxct-main-version-35753-01-51"
SAVE_FILE = "savegame.json"


def play_music(track_prefix):
    global current_music_track

    if current_music_track == track_prefix and pygame.mixer.music.get_busy():
        return

    audio_folder = os.path.join("assets", "audio")
    supported_formats = (".mp3", ".ogg", ".wav")
    target_prefix = track_prefix.lower()

    if not os.path.isdir(audio_folder):
        print("Folder 'assets/audio' not found.")
        return

    candidates = []
    for ext in supported_formats:
        for file in os.listdir(audio_folder):
            lower = file.lower()
            if lower.startswith(target_prefix) and lower.endswith(ext):
                candidates.append(os.path.join(audio_folder, file))

    if not candidates:
        print(
            f"Audio file not found in assets/audio/. "
            f"Place {track_prefix}.mp3 inside assets/audio/."
        )
        return

    for music_path in candidates:
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(0.0 if music_muted else MUSIC_VOLUME)
            pygame.mixer.music.play(-1)
            current_music_track = track_prefix
            print("Now playing:", music_path)
            return
        except pygame.error as e:
            print(f"Could not decode '{music_path}': {e}")


# Start with the welcome screen track
play_music(WELCOME_TRACK)

WIDTH = 800
HEIGHT = 600

screen = pygame.display.set_mode(
    (WIDTH, HEIGHT),
    pygame.RESIZABLE
)

pygame.display.set_caption("Spirit Hunter")


# ==================================================
# ASSET FINDER & WELCOME SCREEN IMAGE
# ==================================================

def find_asset_file(filename):
    target = filename.lower()
    direct_path = os.path.join("assets", filename)
    if os.path.isfile(direct_path):
        return direct_path

    if os.path.isdir("assets"):
        for root, _, files in os.walk("assets"):
            for f in files:
                if f.lower() == target:
                    return os.path.join(root, f)
    return None


welcome_path = find_asset_file("welcome.png")
if welcome_path:
    original_welcome = pygame.image.load(welcome_path).convert_alpha()
else:
    print("Warning: 'welcome.png' not found in assets/. Using fallback backdrop.")
    original_welcome = pygame.Surface((WIDTH, HEIGHT))
    original_welcome.fill((20, 24, 34))


def scale_welcome_image(win_width, win_height):
    w = max(1, win_width)
    h = max(1, win_height)
    try:
        return pygame.transform.smoothscale(original_welcome, (w, h))
    except ValueError:
        return pygame.transform.scale(original_welcome, (w, h))


welcome_surface = scale_welcome_image(WIDTH, HEIGHT)


# ==================================================
# WELCOME MENU UI & STATE
# ==================================================

# Game states: "welcome", "playing"
game_state = "welcome"
show_options = False
status_banner_text = ""
status_banner_until = 0

menu_font = pygame.font.SysFont("arial", 26, bold=True)
title_font = pygame.font.SysFont("arial", 32, bold=True)
info_font = pygame.font.SysFont("arial", 20)
small_font = pygame.font.SysFont("arial", 18, bold=True)


def set_status_banner(text, duration_ms=2600):
    global status_banner_text, status_banner_until
    status_banner_text = text
    status_banner_until = pygame.time.get_ticks() + duration_ms


def get_welcome_buttons(win_width, win_height):
    btn_w = max(210, min(280, int(win_width * 0.30)))
    btn_h = max(46, min(56, int(win_height * 0.085)))
    spacing = max(14, int(win_height * 0.025))

    total_h = (btn_h * 3) + (spacing * 2)
    center_x = win_width // 2
    start_y = max(int(win_height * 0.50), win_height - total_h - int(win_height * 0.08))

    buttons = [
        ("start", "Start Game", pygame.Rect(center_x - btn_w // 2, start_y, btn_w, btn_h)),
        ("load", "Load Game", pygame.Rect(center_x - btn_w // 2, start_y + btn_h + spacing, btn_w, btn_h)),
        ("options", "Options", pygame.Rect(center_x - btn_w // 2, start_y + (btn_h + spacing) * 2, btn_w, btn_h)),
    ]
    return buttons


def get_options_layout(win_width, win_height):
    panel_w = max(360, min(520, int(win_width * 0.65)))
    panel_h = max(320, min(400, int(win_height * 0.65)))
    panel_rect = pygame.Rect(
        (win_width - panel_w) // 2,
        (win_height - panel_h) // 2,
        panel_w,
        panel_h,
    )

    vol_y = panel_rect.y + 92
    vol_down_rect = pygame.Rect(panel_rect.centerx + 25, vol_y - 4, 38, 34)
    vol_up_rect = pygame.Rect(panel_rect.centerx + 135, vol_y - 4, 38, 34)

    mute_rect = pygame.Rect(panel_rect.centerx - 105, panel_rect.y + 142, 210, 40)
    back_rect = pygame.Rect(panel_rect.centerx - 95, panel_rect.bottom - 62, 190, 44)

    return panel_rect, vol_down_rect, vol_up_rect, mute_rect, back_rect


def draw_styled_button(surface, rect, label, is_hovered, font):
    btn_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    if is_hovered:
        bg_rgba = (45, 52, 72, 235)
        border_rgb = (255, 210, 90)
        text_rgb = (255, 235, 160)
    else:
        bg_rgba = (18, 22, 32, 205)
        border_rgb = (210, 180, 110)
        text_rgb = (245, 245, 250)

    pygame.draw.rect(btn_surf, bg_rgba, (0, 0, rect.width, rect.height), border_radius=10)
    pygame.draw.rect(btn_surf, border_rgb, (0, 0, rect.width, rect.height), width=2, border_radius=10)
    surface.blit(btn_surf, rect.topleft)

    text_img = font.render(label, True, text_rgb)
    text_rect = text_img.get_rect(center=rect.center)
    surface.blit(text_img, text_rect)


def update_canvas():
    """Recompute the internal surface size and its position inside the window."""
    global screen, view_rect, last_window_size, window_needs_clear

    win_w, win_h = window.get_size()
    last_window_size = (win_w, win_h)

    logical_w = int(round(LOGICAL_HEIGHT * win_w / max(1, win_h)))
    logical_w = max(MIN_LOGICAL_WIDTH, min(logical_w, background_width))
    if screen.get_size() != (logical_w, LOGICAL_HEIGHT):
        screen = pygame.Surface((logical_w, LOGICAL_HEIGHT)).convert()

    scale = min(win_w / logical_w, win_h / LOGICAL_HEIGHT)
    view_w = max(1, int(logical_w * scale))
    view_h = max(1, int(LOGICAL_HEIGHT * scale))
    view_rect = pygame.Rect((win_w - view_w) // 2, (win_h - view_h) // 2, view_w, view_h)
    window_needs_clear = True


def refresh_view():
    """Called every frame: follows the real window size (resize, maximize...)."""
    global window, windowed_size
    current = pygame.display.get_surface()
    if current is not window or current.get_size() != last_window_size:
        window = current
        if not settings.fullscreen:
            windowed_size = current.get_size()
        update_canvas()


def present_frame():
    """Scale the internal surface to the window and show it."""
    global window_needs_clear
    if window_needs_clear:
        window.fill((0, 0, 0))
        window_needs_clear = False
    if view_rect.size == screen.get_size():
        window.blit(screen, view_rect.topleft)
    else:
        window.blit(pygame.transform.smoothscale(screen, view_rect.size), view_rect.topleft)
    pygame.display.flip()


def window_to_screen_pos(pos):
    """Convert a mouse position (window pixels) to game-screen coordinates."""
    x = (pos[0] - view_rect.x) * screen.get_width() / max(1, view_rect.width)
    y = (pos[1] - view_rect.y) * screen.get_height() / max(1, view_rect.height)
    return int(x), int(y)


def to_screen_event(event):
    if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        data = dict(event.dict)
        data["pos"] = window_to_screen_pos(event.pos)
        return pygame.event.Event(event.type, data)
    return event


# ==================================================
# HELPER FOR CASE-INSENSITIVE CHARACTER SPRITES
# ==================================================

def load_character_sprite(folder_name, filename="00.png", size=(170, 170)):
    char_dir = os.path.join("assets", "Character")
    target = folder_name.lower()
    matched_folder = folder_name

    if os.path.isdir(char_dir):
        for entry in os.listdir(char_dir):
            if entry.lower() == target and os.path.isdir(os.path.join(char_dir, entry)):
                matched_folder = entry
                break

    full_path = os.path.join(char_dir, matched_folder, filename)
    image = pygame.image.load(full_path).convert_alpha()
    return pygame.transform.scale(image, size)


# ==================================================
# BACKGROUND
# ==================================================

original_background = pygame.image.load(
    "assets/backgrounds/back4 town.png"
).convert()

ZOOM = 1.5


def scale_background(screen_height):
    scale = (screen_height * ZOOM) / original_background.get_height()
    bg_width = int(original_background.get_width() * scale)
    bg_height = int(original_background.get_height() * scale)
    bg_surface = pygame.transform.scale(original_background, (bg_width, bg_height))
    return bg_surface, bg_width, bg_height


background, background_width, background_height = scale_background(HEIGHT)
update_canvas()


# ==================================================
# CHARACTER IDLE ANIMATION
# ==================================================

idle_frames = []

for i in range(10):
    image = pygame.image.load(
        f"assets/Character/idle/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    idle_frames.append(image)

current_frame = 0
animation_speed = 150
last_update = pygame.time.get_ticks()

idle_intro_start = pygame.time.get_ticks()
IDLE_INTRO_TIME = 10000

idle_intro = True
idle_later = False


# ==================================================
# CHARACTER JUMP ANIMATION
# ==================================================

jump_frames = []

for i in range(8):
    image = pygame.image.load(
        f"assets/Character/jump/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    jump_frames.append(image)

jump_frame = 0
jump_animation_speed = 80
last_jump_update = pygame.time.get_ticks()

jumping = False


# ==================================================
# RUNNING ANIMATIONS
# ==================================================

running_left_frames = []
for i in range(8):
    image = pygame.image.load(
        f"assets/Character/running_left/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    running_left_frames.append(image)

running_right_frames = []
for i in range(8):
    image = pygame.image.load(
        f"assets/Character/running_right/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    running_right_frames.append(image)

run_frame = 0
run_animation_speed = 100
last_run_update = pygame.time.get_ticks()

running_direction = None


# ==================================================
# DODGE ANIMATIONS
# ==================================================

dodge_left_frames = []
for i in range(7):
    image = pygame.image.load(
        f"assets/Character/dodge_left/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    dodge_left_frames.append(image)

dodge_right_frames = []
for i in range(7):
    image = pygame.image.load(
        f"assets/Character/dodge_right/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    dodge_right_frames.append(image)

dodge_frame = 0
dodge_animation_speed = 50
last_dodge_update = pygame.time.get_ticks()

dodging = False
dodge_direction = None
dodge_speed = 12
dodge_distance = 0
max_dodge_distance = 120

DODGE_COOLDOWN = 700
last_dodge_time = 0


# ==================================================
# BLOCK & HIT ANIMATIONS
# ==================================================

block_left = load_character_sprite("block_left", "00.png")
block_right = load_character_sprite("block_right", "00.png")

blocking = False
block_direction = None

hit_left = load_character_sprite("hit_left", "00.png")
hit_right = load_character_sprite("hit_right", "00.png")

player_hit = False
player_hit_start = 0
PLAYER_HIT_DURATION = 250


# ==================================================
# COMBO ATTACK ANIMATIONS (PUNCH 1 -> LEG 2)
# ==================================================

punch_left_frames = []
for i in range(5):
    image = pygame.image.load(
        f"assets/Character/punch_1/Punch_left/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    punch_left_frames.append(image)

punch_right_frames = []
for i in range(5):
    image = pygame.image.load(
        f"assets/Character/punch_1/punch_right/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    punch_right_frames.append(image)

leg_left_frames = []
for i in range(4):
    image = pygame.image.load(
        f"assets/Character/punch_2/leg_left/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    leg_left_frames.append(image)

leg_right_frames = []
for i in range(4):
    image = pygame.image.load(
        f"assets/Character/punch_2/leg_right/{i:02d}.png"
    ).convert_alpha()
    image = pygame.transform.scale(image, (170, 170))
    leg_right_frames.append(image)

attacking = False
attack_step = 0          # 1 = punch_1, 2 = punch_2 (leg)
combo_queued = False     # True when U is pressed again during punch_1
attack_frame = 0
attack_animation_speed = 90
last_attack_update = pygame.time.get_ticks()

COMBO_GRACE_TIME = 400
punch_end_time = 0

punch_move_speed = 2     # Forward step speed during punch
leg_move_speed = 3       # Forward step speed during leg kick
player_has_dealt_damage = False


# ==================================================
# ENEMY_1 SPRITE LOADER & SETUP
# ==================================================

def find_enemy_base_dir():
    candidates = [
        os.path.join("assets", "enemy_1"),
        os.path.join("assets", "Character", "enemy_1"),
        "enemy_1",
    ]
    for path in candidates:
        if os.path.isdir(path):
            return path
    return candidates[0]


ENEMY_BASE_DIR = find_enemy_base_dir()


def normalize_name(name):
    return name.lower().replace(" ", "").replace("_", "")


def load_enemy_sequence(folder_hint, count, size=(170, 170), allow_empty=False):
    frames = []
    target_norm = normalize_name(folder_hint)
    matched_dir = None

    if os.path.isdir(ENEMY_BASE_DIR):
        for entry in os.listdir(ENEMY_BASE_DIR):
            full_entry = os.path.join(ENEMY_BASE_DIR, entry)
            if os.path.isdir(full_entry) and normalize_name(entry) == target_norm:
                matched_dir = full_entry
                break

    if matched_dir:
        for i in range(count):
            img_path = os.path.join(matched_dir, f"{i:02d}.png")
            if os.path.isfile(img_path):
                img = pygame.image.load(img_path).convert_alpha()
                frames.append(pygame.transform.scale(img, size))

        if not frames:
            png_files = sorted(
                f for f in os.listdir(matched_dir) if f.lower().endswith(".png")
            )
            for fname in png_files[:count]:
                img = pygame.image.load(os.path.join(matched_dir, fname)).convert_alpha()
                frames.append(pygame.transform.scale(img, size))

    elif os.path.isdir(ENEMY_BASE_DIR):
        matching_files = sorted(
            f
            for f in os.listdir(ENEMY_BASE_DIR)
            if f.lower().endswith(".png")
            and normalize_name(os.path.splitext(f)[0]).startswith(target_norm)
        )
        for fname in matching_files[:count]:
            img = pygame.image.load(os.path.join(ENEMY_BASE_DIR, fname)).convert_alpha()
            frames.append(pygame.transform.scale(img, size))

    if not frames:
        if allow_empty:
            return None
        contents = os.listdir(ENEMY_BASE_DIR) if os.path.isdir(ENEMY_BASE_DIR) else "Folder missing"
        print(f"Warning: Could not find sprites for enemy_1/{folder_hint}. Found: {contents}")
        transparent = pygame.Surface(size, pygame.SRCALPHA)
        frames = [transparent]

    return frames


enemy_idle_left = load_enemy_sequence("idle_left", 6)
enemy_idle_right = load_enemy_sequence("idle_right", 6)
enemy_attack_left = load_enemy_sequence("attack_left", 5)
enemy_attack_right = load_enemy_sequence("attack_right", 5)
enemy_hit_left = load_enemy_sequence("hit_left", 2)
enemy_hit_right = load_enemy_sequence("hit_right", 2)

enemy_death_left = load_enemy_sequence("death_left", 6, allow_empty=True)
enemy_death_right = load_enemy_sequence("death_right", 6, allow_empty=True)

if enemy_death_left is None or enemy_death_right is None:
    shared_death = load_enemy_sequence("death", 6)
    enemy_death_left = enemy_death_left or shared_death
    enemy_death_right = enemy_death_right or shared_death


# ==================================================
# PLAYER
# ==================================================

player = pygame.Rect(100, 0, 170, 170)
speed = 3
facing = "right"

PLAYER_MAX_HP = 100
player_hp = PLAYER_MAX_HP


# ==================================================
# ENEMY_1 STATE & AI SETTINGS
# ==================================================

enemy = pygame.Rect(650, 0, 170, 170)
enemy_facing = "left"
enemy_speed = 2

ENEMY_MAX_HP = 100
enemy_hp = ENEMY_MAX_HP
enemy_visible = True

ENEMY_VISION_RANGE = 420      # Distance at which enemy spots and chases player
ENEMY_ATTACK_RANGE = 95       # Distance at which enemy swings
ENEMY_ATTACK_COOLDOWN = 1400  # Ms between enemy attacks
ENEMY_DAMAGE = 12

ENEMY_DEATH_ANIM_SPEED = 220  # Slow, clear death animation (ms per frame)
ENEMY_DEATH_LINGER = 350      # Brief pause on final frame before disappearing

# States: "idle", "chase", "attack", "hit", "death"
enemy_state = "idle"
enemy_frame = 0
enemy_last_anim_update = pygame.time.get_ticks()
enemy_last_attack_time = 0
enemy_has_dealt_damage = False
enemy_death_finished_time = None


# ==================================================
# GRAVITY
# ==================================================

velocity_y = 0
gravity = 1
jump_strength = -18
on_ground = False


# ==================================================
# CAMERA
# ==================================================

camera_x = 0


# ==================================================
# HELPER FUNCTIONS (SAVE/LOAD, COMBAT & HEALTH BARS)
# ==================================================

def reset_fight():
    global player_hp, player_hit, enemy_hp, enemy_visible, enemy_state, enemy_frame
    global enemy_death_finished_time, attacking, attack_step, combo_queued
    global dodging, jumping, velocity_y, facing, enemy_facing

    player.x = 100
    player.y = 0
    facing = "right"
    player_hp = PLAYER_MAX_HP
    player_hit = False
    velocity_y = 0
    jumping = False
    dodging = False
    attacking = False
    attack_step = 0
    combo_queued = False

    enemy.x = 650
    enemy.y = 0
    enemy_facing = "left"
    enemy_hp = ENEMY_MAX_HP
    enemy_visible = True
    enemy_state = "idle"
    enemy_frame = 0
    enemy_death_finished_time = None


def save_game_state():
    data = {
        "player_x": player.x,
        "player_y": player.y,
        "player_hp": player_hp,
        "facing": facing,
        "enemy_x": enemy.x,
        "enemy_y": enemy.y,
        "enemy_hp": enemy_hp,
        "enemy_visible": enemy_visible,
        "enemy_facing": enemy_facing,
    }
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        set_status_banner("Game Saved!")
    except OSError as e:
        set_status_banner(f"Save failed: {e}")


def load_game_state():
    global player_hp, player_hit, facing, enemy_hp, enemy_visible, enemy_facing
    global enemy_state, enemy_frame, enemy_death_finished_time
    global attacking, attack_step, combo_queued, dodging, jumping, velocity_y

    if not os.path.isfile(SAVE_FILE):
        return False

    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        player.x = int(data.get("player_x", 100))
        player.y = int(data.get("player_y", 0))
        player_hp = int(data.get("player_hp", PLAYER_MAX_HP))
        facing = data.get("facing", "right")

        player_hit = False
        velocity_y = 0
        jumping = False
        dodging = False
        attacking = False
        attack_step = 0
        combo_queued = False

        enemy.x = int(data.get("enemy_x", 650))
        enemy.y = int(data.get("enemy_y", 0))
        enemy_hp = int(data.get("enemy_hp", ENEMY_MAX_HP))
        enemy_visible = bool(data.get("enemy_visible", True))
        enemy_facing = data.get("enemy_facing", "left")
        enemy_state = "idle" if enemy_visible and enemy_hp > 0 else "death"
        enemy_frame = 0
        enemy_death_finished_time = None
        return True
    except (OSError, ValueError, TypeError):
        return False


def draw_health_bars(surface, p_hp, p_max_hp, e_rect, e_hp, e_max_hp, e_vis, cam_x):
    # 1. Big Player Health Bar (Top-Left HUD: Green -> Yellow -> Red)
    bar_x = 25
    bar_y = 25
    bar_width = 260
    bar_height = 24

    hp_ratio = max(0.0, min(1.0, p_hp / p_max_hp))
    fill_width = int(bar_width * hp_ratio)

    if hp_ratio > 0.5:
        bar_color = (46, 204, 113)    # Green
    elif hp_ratio > 0.25:
        bar_color = (241, 196, 15)    # Yellow
    else:
        bar_color = (231, 76, 60)     # Red

    pygame.draw.rect(surface, (25, 25, 30), (bar_x - 3, bar_y - 3, bar_width + 6, bar_height + 6), border_radius=6)
    pygame.draw.rect(surface, (60, 60, 70), (bar_x, bar_y, bar_width, bar_height), border_radius=4)
    if fill_width > 0:
        pygame.draw.rect(surface, bar_color, (bar_x, bar_y, fill_width, bar_height), border_radius=4)
    pygame.draw.rect(surface, (230, 230, 235), (bar_x - 3, bar_y - 3, bar_width + 6, bar_height + 6), width=2, border_radius=6)

    # 2. Mini Red Health Bar directly above the Enemy (follows constantly while alive)
    if e_vis and e_hp > 0:
        mini_w = 72
        mini_h = 8
        mini_x = (e_rect.x - cam_x) + (e_rect.width // 2) - (mini_w // 2)
        mini_y = e_rect.y - 12

        e_ratio = max(0.0, min(1.0, e_hp / e_max_hp))
        e_fill_w = int(mini_w * e_ratio)

        pygame.draw.rect(surface, (20, 20, 20), (mini_x - 2, mini_y - 2, mini_w + 4, mini_h + 4), border_radius=3)
        pygame.draw.rect(surface, (70, 25, 25), (mini_x, mini_y, mini_w, mini_h), border_radius=2)
        if e_fill_w > 0:
            pygame.draw.rect(surface, (225, 45, 45), (mini_x, mini_y, e_fill_w, mini_h), border_radius=2)


# ==================================================
# MENUS (see menu.py)
# ==================================================

def apply_audio_settings():
    global MUSIC_VOLUME, SFX_VOLUME, audio_muted
    MUSIC_VOLUME = settings.music_volume
    SFX_VOLUME = settings.sfx_volume
    audio_muted = settings.muted

    pygame.mixer.music.set_volume(0.0 if audio_muted else MUSIC_VOLUME)
    for sound in sfx_bank.values():
        sound.set_volume(SFX_VOLUME)


def apply_display_mode():
    global window
    window = open_window()
    update_canvas()


def draw_menu_background(surface):
    surface.blit(background, (0, surface.get_height() - background_height))


menu = MenuManager(
    settings=settings,
    get_screen=lambda: screen,
    draw_background=draw_menu_background,
    on_new_game=reset_fight,
    on_back_to_main=reset_fight,
    on_audio_changed=apply_audio_settings,
    on_display_changed=apply_display_mode,
)


# ==================================================
# GAME LOOP
# ==================================================

running = True
clock = pygame.time.Clock()

while running:

    screen_width = screen.get_width()
    screen_height = screen.get_height()
    now = pygame.time.get_ticks()
    mouse_pos = pygame.mouse.get_pos()

    # ==================================================
    # WELCOME PAGE STATE
    # ==================================================

    if game_state == "welcome":
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE:
                welcome_surface = scale_welcome_image(event.w, event.h)
                background, background_width, background_height = scale_background(event.h)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    music_muted = not music_muted
                    pygame.mixer.music.set_volume(0.0 if music_muted else MUSIC_VOLUME)
                elif event.key == pygame.K_ESCAPE and show_options:
                    show_options = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if show_options:
                    panel_rect, vol_down_rect, vol_up_rect, mute_rect, back_rect = get_options_layout(
                        screen_width, screen_height
                    )
                    if vol_down_rect.collidepoint(event.pos):
                        MUSIC_VOLUME = max(0.0, round(MUSIC_VOLUME - 0.1, 1))
                        music_muted = False
                        pygame.mixer.music.set_volume(MUSIC_VOLUME)
                    elif vol_up_rect.collidepoint(event.pos):
                        MUSIC_VOLUME = min(1.0, round(MUSIC_VOLUME + 0.1, 1))
                        music_muted = False
                        pygame.mixer.music.set_volume(MUSIC_VOLUME)
                    elif mute_rect.collidepoint(event.pos):
                        music_muted = not music_muted
                        pygame.mixer.music.set_volume(0.0 if music_muted else MUSIC_VOLUME)
                    elif back_rect.collidepoint(event.pos):
                        show_options = False
                else:
                    for btn_id, _, btn_rect in get_welcome_buttons(screen_width, screen_height):
                        if btn_rect.collidepoint(event.pos):
                            if btn_id == "start":
                                reset_fight()
                                game_state = "playing"
                                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                                play_music(GAME_TRACK)
                            elif btn_id == "load":
                                if load_game_state():
                                    game_state = "playing"
                                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                                    play_music(GAME_TRACK)
                                    set_status_banner("Saved Game Loaded!")
                                else:
                                    set_status_banner("No saved game found yet (press P in-game to save).")
                            elif btn_id == "options":
                                show_options = True
                            break

        # Keep welcome image fitted if window dimensions changed
        if welcome_surface.get_size() != (screen_width, screen_height):
            welcome_surface = scale_welcome_image(screen_width, screen_height)

        screen.blit(welcome_surface, (0, 0))

        hovering_any = False

        if show_options:
            # Darken background slightly behind options modal
            dim_overlay = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
            dim_overlay.fill((0, 0, 0, 145))
            screen.blit(dim_overlay, (0, 0))

            panel_rect, vol_down_rect, vol_up_rect, mute_rect, back_rect = get_options_layout(
                screen_width, screen_height
            )
            pygame.draw.rect(screen, (22, 26, 38), panel_rect, border_radius=14)
            pygame.draw.rect(screen, (225, 190, 110), panel_rect, width=2, border_radius=14)

            header_txt = title_font.render("OPTIONS", True, (255, 225, 140))
            screen.blit(header_txt, header_txt.get_rect(centerx=panel_rect.centerx, top=panel_rect.y + 22))

            vol_percent = 0 if music_muted else int(round(MUSIC_VOLUME * 100))
            vol_label = info_font.render(f"Music Volume:  {vol_percent}%", True, (240, 240, 245))
            screen.blit(vol_label, (panel_rect.x + 36, panel_rect.y + 96))

            hover_down = vol_down_rect.collidepoint(mouse_pos)
            hover_up = vol_up_rect.collidepoint(mouse_pos)
            hover_mute = mute_rect.collidepoint(mouse_pos)
            hover_back = back_rect.collidepoint(mouse_pos)
            hovering_any = hover_down or hover_up or hover_mute or hover_back

            draw_styled_button(screen, vol_down_rect, "-", hover_down, menu_font)
            draw_styled_button(screen, vol_up_rect, "+", hover_up, menu_font)
            draw_styled_button(
                screen,
                mute_rect,
                "Unmute Music" if music_muted else "Mute Music",
                hover_mute,
                small_font,
            )

            controls_lines = [
                "Controls: Q/D Move | SPACE Jump | S Block",
                "J + Q/D Dodge | U Punch/Kick | P Save | ESC Menu",
            ]
            for idx, line in enumerate(controls_lines):
                c_txt = small_font.render(line, True, (195, 205, 220))
                screen.blit(
                    c_txt,
                    c_txt.get_rect(centerx=panel_rect.centerx, top=panel_rect.y + 202 + idx * 26),
                )

            draw_styled_button(screen, back_rect, "Back", hover_back, menu_font)

        else:
            buttons = get_welcome_buttons(screen_width, screen_height)
            for _, label, btn_rect in buttons:
                is_hov = btn_rect.collidepoint(mouse_pos)
                if is_hov:
                    hovering_any = True
                draw_styled_button(screen, btn_rect, label, is_hov, menu_font)

            if status_banner_text and now < status_banner_until:
                msg_surf = small_font.render(status_banner_text, True, (255, 230, 140))
                msg_bg = msg_surf.get_rect(centerx=screen_width // 2, top=buttons[0][2].top - 42).inflate(24, 12)
                pygame.draw.rect(screen, (15, 18, 26), msg_bg, border_radius=8)
                pygame.draw.rect(screen, (220, 185, 105), msg_bg, width=1, border_radius=8)
                screen.blit(msg_surf, msg_surf.get_rect(center=msg_bg.center))

        pygame.mouse.set_cursor(
            pygame.SYSTEM_CURSOR_HAND if hovering_any else pygame.SYSTEM_CURSOR_ARROW
        )

        pygame.display.flip()
        clock.tick(60)
        continue

    # ==================================================
    # MAIN GAMEPLAY EVENTS
    # ==================================================

    if game_state == "welcome":
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        if event.type == pygame.VIDEORESIZE:
            welcome_surface = scale_welcome_image(event.w, event.h)
            background, background_width, background_height = scale_background(
                event.h
            )

        if event.type == pygame.KEYDOWN:

            # ESC = RETURN TO WELCOME PAGE
            if event.key == pygame.K_ESCAPE:
                game_state = "welcome"
                show_options = False
                play_music(WELCOME_TRACK)
                continue

            # M = MUTE / UNMUTE MUSIC
            if event.key == pygame.K_m:
                settings.muted = not settings.muted
                apply_audio_settings()
                settings.save()
                music_muted = not music_muted
                pygame.mixer.music.set_volume(0.0 if music_muted else MUSIC_VOLUME)

            # P = SAVE CURRENT PROGRESS
            if event.key == pygame.K_p:
                save_game_state()

            # R = RESET / RESPAWN FIGHT
            if event.key == pygame.K_r:
                reset_fight()

            # SPACE = JUMP
            if event.key == bindings["jump"] and player_hp > 0 and not player_hit:
                keys = pygame.key.get_pressed()

                if (
                    on_ground
                    and not jumping
                    and not dodging
                    and not attacking
                    and not keys[bindings["block"]]
                ):
                    velocity_y = jump_strength
                    on_ground = False
                    jumping = True
                    jump_frame = 0
                    last_jump_update = pygame.time.get_ticks()

            # J = DODGE WITH DIRECTION
            if event.key == bindings["dodge"] and player_hp > 0 and not player_hit:
                keys = pygame.key.get_pressed()
                now = pygame.time.get_ticks()

                if (
                    not dodging
                    and on_ground
                    and not jumping
                    and not keys[bindings["block"]]
                    and now - last_dodge_time >= DODGE_COOLDOWN
                ):
                    if keys[bindings["left"]]:
                        dodging = True
                        dodge_direction = "left"
                        facing = "left"
                    elif keys[bindings["right"]]:
                        dodging = True
                        dodge_direction = "right"
                        facing = "right"

                    if dodging:
                        attacking = False
                        attack_step = 0
                        combo_queued = False
                        punch_end_time = 0
                        dodge_frame = 0
                        dodge_distance = 0
                        last_dodge_update = now
                        last_dodge_time = now

            # U = COMBO ATTACK (U -> PUNCH, U+U -> LEG)
            if (event.key == bindings["attack"] or (bindings["attack"] == pygame.K_u and event.unicode.lower() == "u")) and player_hp > 0 and not player_hit:
                keys = pygame.key.get_pressed()
                now = pygame.time.get_ticks()

                if (
                    on_ground
                    and not jumping
                    and not dodging
                    and not keys[bindings["block"]]
                ):
                    if keys[bindings["left"]]:
                        facing = "left"
                    elif keys[bindings["right"]]:
                        facing = "right"

                    # Trigger leg immediately if U is pressed right after punch_1
                    if not attacking and (now - punch_end_time <= COMBO_GRACE_TIME):
                        attacking = True
                        attack_step = 2
                        combo_queued = False
                        attack_frame = 0
                        player_has_dealt_damage = False
                        last_attack_update = now
                        punch_end_time = 0

                    # First U: start punch_1
                    elif not attacking:
                        attacking = True
                        attack_step = 1
                        combo_queued = False
                        attack_frame = 0
                        player_has_dealt_damage = False
                        last_attack_update = now

                    # Second U during punch_1: queue punch_2 (leg)
                    elif attack_step == 1:
                        combo_queued = True

    if game_state != "playing":
        continue

    # ==================================================
    # GROUND LEVEL & PLAYER HIT TIMER
    # ==================================================

    GROUND_Y = int(screen_height * 0.73)
    now = pygame.time.get_ticks()

    if player_hit and (now - player_hit_start >= PLAYER_HIT_DURATION):
        player_hit = False

    # ==================================================
    # PLAYER INPUT & MOVEMENT
    # ==================================================

    keys = pygame.key.get_pressed()
    running_direction = None
    blocking = False
    block_direction = None

    if player_hp > 0 and not player_hit:
        # BLOCK INPUT
        if (
            not dodging
            and not jumping
            and not attacking
            and on_ground
            and keys[bindings["block"]]
        ):
            blocking = True
            if keys[bindings["left"]]:
                facing = "left"
            elif keys[bindings["right"]]:
                facing = "right"
            block_direction = facing

        # DODGE MOVEMENT
        if dodging:
            if dodge_direction == "left":
                player.x -= dodge_speed
            elif dodge_direction == "right":
                player.x += dodge_speed

            dodge_distance += dodge_speed

            if dodge_distance >= max_dodge_distance:
                dodging = False
                dodge_direction = None

        # ATTACK FORWARD MOVEMENT
        elif attacking:
            step_speed = punch_move_speed if attack_step == 1 else leg_move_speed
            if facing == "left":
                player.x -= step_speed
            elif facing == "right":
                player.x += step_speed

        # NORMAL MOVEMENT
        elif not blocking:
            if keys[bindings["left"]]:
                player.x -= speed
                running_direction = "left"
                facing = "left"
            elif keys[bindings["right"]]:
                player.x += speed
                running_direction = "right"
                facing = "right"

    # ==================================================
    # PLAYER LEVEL BOUNDARIES & GRAVITY
    # ==================================================

    max_player_x = max(0, background_width - player.width)
    player.x = max(0, min(player.x, max_player_x))

    velocity_y += gravity
    player.y += velocity_y

    if player.bottom >= GROUND_Y:
        player.bottom = GROUND_Y
        velocity_y = 0
        on_ground = True
        jumping = False
    else:
        on_ground = False

    # ==================================================
    # ENEMY_1 AI, COMBAT & ANIMATION
    # ==================================================

    if enemy_visible:
        enemy.bottom = GROUND_Y

        dx = player.centerx - enemy.centerx
        distance_to_player = abs(dx)

        if enemy_state == "death":
            active_death_frames = (
                enemy_death_left if enemy_facing == "left" else enemy_death_right
            )
            if enemy_frame < len(active_death_frames) - 1:
                if now - enemy_last_anim_update >= ENEMY_DEATH_ANIM_SPEED:
                    enemy_frame += 1
                    enemy_last_anim_update = now
                    if enemy_frame == len(active_death_frames) - 1:
                        enemy_death_finished_time = now
            else:
                if enemy_death_finished_time is None:
                    enemy_death_finished_time = now
                elif now - enemy_death_finished_time >= ENEMY_DEATH_LINGER:
                    enemy_visible = False

        elif enemy_state == "hit":
            if now - enemy_last_anim_update >= 120:
                enemy_frame += 1
                enemy_last_anim_update = now
                if enemy_frame >= len(enemy_hit_right):
                    enemy_state = "idle"
                    enemy_frame = 0

        elif enemy_state == "attack":
            if now - enemy_last_anim_update >= 110:
                enemy_frame += 1
                enemy_last_anim_update = now

                # Deal damage on active strike frame (frame 2)
                if enemy_frame == 2 and not enemy_has_dealt_damage and player_hp > 0:
                    enemy_has_dealt_damage = True
                    in_front = (enemy_facing == "right" and dx >= -20) or (
                        enemy_facing == "left" and dx <= 20
                    )
                    if in_front and distance_to_player <= ENEMY_ATTACK_RANGE + 20:
                        if not dodging:
                            if blocking and facing != enemy_facing:
                                player_hp = max(0, player_hp - 2)
                            else:
                                player_hp = max(0, player_hp - ENEMY_DAMAGE)
                                player_hit = True
                                player_hit_start = now
                                attacking = False
                                attack_step = 0
                                combo_queued = False

                                if enemy_facing == "right":
                                    player.x = min(max_player_x, player.x + 15)
                                else:
                                    player.x = max(0, player.x - 15)

                if enemy_frame >= len(enemy_attack_right):
                    enemy_state = "idle"
                    enemy_frame = 0
                    enemy_last_attack_time = now

        else:
            # AI Decision: See player -> Chase or Attack
            if player_hp > 0 and distance_to_player <= ENEMY_VISION_RANGE:
                enemy_facing = "right" if dx >= 0 else "left"

                if distance_to_player <= ENEMY_ATTACK_RANGE:
                    enemy_state = "idle"
                    if now - enemy_last_attack_time >= ENEMY_ATTACK_COOLDOWN:
                        enemy_state = "attack"
                        enemy_frame = 0
                        enemy_has_dealt_damage = False
                        enemy_last_anim_update = now
                else:
                    enemy_state = "chase"
                    if enemy_facing == "right":
                        enemy.x += enemy_speed
                    else:
                        enemy.x -= enemy_speed
            else:
                enemy_state = "idle"

            anim_delay = 95 if enemy_state == "chase" else 140
            if now - enemy_last_anim_update >= anim_delay:
                enemy_frame = (enemy_frame + 1) % len(enemy_idle_right)
                enemy_last_anim_update = now

        # Clamp enemy inside level boundaries
        max_enemy_x = max(0, background_width - enemy.width)
        enemy.x = max(0, min(enemy.x, max_enemy_x))

    # ==================================================
    # PLAYER ATTACK HIT DETECTION ON ENEMY_1
    # ==================================================

    if (
        enemy_visible
        and attacking
        and attack_frame == 2
        and not player_has_dealt_damage
        and enemy_hp > 0
        and enemy_state != "death"
    ):
        attack_reach = 120 if attack_step == 1 else 140
        target_in_front = (facing == "right" and enemy.centerx >= player.centerx - 20) or (
            facing == "left" and enemy.centerx <= player.centerx + 20
        )

        if target_in_front and abs(enemy.centerx - player.centerx) <= attack_reach:
            player_has_dealt_damage = True
            damage = 15 if attack_step == 1 else 25
            enemy_hp = max(0, enemy_hp - damage)

            knockback = 12 if attack_step == 1 else 24
            max_enemy_x = max(0, background_width - enemy.width)
            if facing == "right":
                enemy.x = min(max_enemy_x, enemy.x + knockback)
            else:
                enemy.x = max(0, enemy.x - knockback)

            if enemy_hp <= 0:
                enemy_state = "death"
                enemy_frame = 0
                enemy_death_finished_time = None
                enemy_last_anim_update = now
            else:
                enemy_state = "hit"
                enemy_facing = "left" if facing == "right" else "right"
                enemy_frame = 0
                enemy_last_anim_update = now

    # ==================================================
    # CAMERA
    # ==================================================

    camera_x = player.x - 250
    camera_x = max(0, min(camera_x, max(0, background_width - screen_width)))

    # ==================================================
    # PLAYER ANIMATIONS
    # ==================================================

    # ATTACK COMBO ANIMATION
    if attacking:
        if now - last_attack_update >= attack_animation_speed:
            attack_frame += 1
            last_attack_update = now

            if attack_step == 1 and attack_frame >= len(punch_right_frames):
                if combo_queued:
                    if keys[bindings["left"]]:
                        facing = "left"
                    elif keys[bindings["right"]]:
                        facing = "right"

                    attack_step = 2
                    attack_frame = 0
                    combo_queued = False
                    player_has_dealt_damage = False
                else:
                    attacking = False
                    attack_step = 0
                    attack_frame = 0
                    punch_end_time = now

            elif attack_step == 2 and attack_frame >= len(leg_right_frames):
                attacking = False
                attack_step = 0
                attack_frame = 0
                combo_queued = False
                punch_end_time = 0

    # JUMP ANIMATION
    if jumping:
        if now - last_jump_update >= jump_animation_speed:
            jump_frame += 1
            last_jump_update = now
            if jump_frame >= len(jump_frames):
                jump_frame = len(jump_frames) - 1

    # RUNNING ANIMATION
    if (
        running_direction is not None
        and not jumping
        and not dodging
        and not blocking
        and not attacking
        and not player_hit
    ):
        if now - last_run_update >= run_animation_speed:
            run_frame = (run_frame + 1) % len(running_right_frames)
            last_run_update = now

    # DODGE ANIMATION
    if dodging:
        if now - last_dodge_update >= dodge_animation_speed:
            dodge_frame += 1
            last_dodge_update = now
            if dodge_frame >= len(dodge_right_frames):
                dodge_frame = len(dodge_right_frames) - 1

    # IDLE ANIMATION
    is_idle = (
        not jumping
        and running_direction is None
        and not dodging
        and not blocking
        and not attacking
        and not player_hit
    )

    if is_idle:
        if idle_intro:
            if now - idle_intro_start >= IDLE_INTRO_TIME:
                idle_intro = False
                idle_later = True
                current_frame = 5
                last_update = now
            elif now - last_update >= animation_speed:
                current_frame += 1
                if current_frame > 4:
                    current_frame = 0
                last_update = now
        elif idle_later:
            if now - last_update >= animation_speed:
                current_frame += 1
                if current_frame >= 10:
                    current_frame = 0
                    idle_intro = True
                    idle_later = False
                    idle_intro_start = now
                last_update = now
    else:
        idle_intro = True
        idle_later = False
        idle_intro_start = now
        current_frame = 0
        last_update = now

    # ==================================================
    # DRAW BACKGROUND
    # ==================================================

    background_y = screen_height - background_height
    screen.blit(background, (-camera_x, background_y))

    # ==================================================
    # DRAW ENEMY_1 (ONLY WHILE VISIBLE)
    # ==================================================

    if enemy_visible:
        enemy_screen_x = enemy.x - camera_x

        if enemy_state == "death":
            e_frames = enemy_death_left if enemy_facing == "left" else enemy_death_right
        elif enemy_state == "hit":
            e_frames = enemy_hit_left if enemy_facing == "left" else enemy_hit_right
        elif enemy_state == "attack":
            e_frames = enemy_attack_left if enemy_facing == "left" else enemy_attack_right
        else:
            e_frames = enemy_idle_left if enemy_facing == "left" else enemy_idle_right

        safe_e_frame = min(enemy_frame, len(e_frames) - 1)
        screen.blit(e_frames[safe_e_frame], (enemy_screen_x, enemy.y))

    # ==================================================
    # DRAW PLAYER
    # ==================================================

    player_screen_x = player.x - camera_x

    if player_hit:
        hit_sprite = hit_left if facing == "left" else hit_right
        screen.blit(hit_sprite, (player_screen_x, player.y))

    elif dodging:
        if dodge_direction == "left":
            screen.blit(dodge_left_frames[dodge_frame], (player_screen_x, player.y))
        elif dodge_direction == "right":
            screen.blit(dodge_right_frames[dodge_frame], (player_screen_x, player.y))

    elif attacking:
        if attack_step == 1:
            frames = punch_left_frames if facing == "left" else punch_right_frames
            screen.blit(frames[attack_frame], (player_screen_x, player.y))
        elif attack_step == 2:
            frames = leg_left_frames if facing == "left" else leg_right_frames
            screen.blit(frames[attack_frame], (player_screen_x, player.y))

    elif blocking:
        if block_direction == "left":
            screen.blit(block_left, (player_screen_x, player.y))
        elif block_direction == "right":
            screen.blit(block_right, (player_screen_x, player.y))

    elif jumping:
        screen.blit(jump_frames[jump_frame], (player_screen_x, player.y))

    elif running_direction == "left":
        screen.blit(running_left_frames[run_frame], (player_screen_x, player.y))

    elif running_direction == "right":
        screen.blit(running_right_frames[run_frame], (player_screen_x, player.y))

    else:
        screen.blit(idle_frames[current_frame], (player_screen_x, player.y))

    # ==================================================
    # DRAW HEALTH BARS & SAVE STATUS BANNER
    # ==================================================

    draw_health_bars(
        screen,
        player_hp,
        PLAYER_MAX_HP,
        enemy,
        enemy_hp,
        ENEMY_MAX_HP,
        enemy_visible,
        camera_x,
    )

    if status_banner_text and now < status_banner_until:
        banner_surf = small_font.render(status_banner_text, True, (255, 235, 150))
        banner_rect = banner_surf.get_rect(right=screen_width - 25, top=25).inflate(20, 10)
        pygame.draw.rect(screen, (20, 24, 34), banner_rect, border_radius=6)
        pygame.draw.rect(screen, (220, 185, 105), banner_rect, width=1, border_radius=6)
        screen.blit(banner_surf, banner_surf.get_rect(center=banner_rect.center))

    # ==================================================
    # UPDATE SCREEN
    # ==================================================

    present_frame()
    clock.tick(60)

settings.save()
pygame.mixer.music.stop()
pygame.quit()
