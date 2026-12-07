
import pygame
import random
import math
import json
import os
import sys

pygame.init()

# ==============================
# GAME SETTINGS
# ==============================

WIDTH, HEIGHT = 1000, 600
FPS = 60
DEATH_SCREEN_DURATION_MS = 1000
IS_ANDROID = (
    sys.platform == "android"
    or "ANDROID_ARGUMENT" in os.environ
    or "P4A_BOOTSTRAP" in os.environ
)

display_flags = (
    pygame.FULLSCREEN | pygame.SCALED
    if IS_ANDROID
    else 0
)
screen = pygame.display.set_mode((WIDTH, HEIGHT), display_flags)
pygame.display.set_caption("Coinbound - Adventure Platformer")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("segoeui", 20, bold=True)
BIG = pygame.font.SysFont("trebuchetms", 54, bold=True)
SMALL = pygame.font.SysFont("segoeui", 15)
TINY = pygame.font.SysFont("segoeui", 12, bold=True)
LOGO_FONT = pygame.font.SysFont("trebuchetms", 58, bold=True)
ICON_FONT = pygame.font.SysFont("arial", 13, bold=True)

BLUE = (65, 160, 255)
GOLD = (255, 205, 55)
GREEN = (80, 190, 110)
RED = (230, 75, 90)
WHITE = (255, 255, 255)
DARK = (17, 28, 49)
LIGHT_BLUE = (110, 190, 255)
OUTLINE = (8, 16, 32)
PANEL = (18, 31, 52)
PANEL_RAISED = (31, 50, 75)
PANEL_HOVER = (42, 66, 94)
PANEL_EDGE = (74, 105, 139)
CYAN = (90, 211, 218)
PALE_GOLD = (255, 232, 153)

SAVE_FILE = "coinbound_save.json"
MAX_UPGRADE_LEVEL = 25
ABILITY_NERF = 0.93

CONTROL_ACTIONS = [
    ("move_left", "Move Left"),
    ("move_right", "Move Right"),
    ("jump", "Jump"),
    ("drop_through", "Drop Through"),
    ("dash", "Dash"),
    ("pause", "Pause / Resume"),
    ("main_menu", "Main Menu"),
    ("next_level", "Next Level"),
    ("retry", "Retry"),
]

GRAPHICS_LEVELS = ("Low", "Medium", "High", "Ultra", "Ultra Mega")
DIFFICULTIES = ("Easy", "Normal", "Hard")
DIFFICULTY_PROFILES = {
    "Easy": {
        "enemy_spawn_chance": 0.4,
        "extra_enemy_chance": 0,
        "enemy_score": 10,
        "lives": 5,
        "hits_per_life": 2,
    },
    "Normal": {
        "enemy_spawn_chance": 0.85,
        "extra_enemy_chance": 0,
        "enemy_score": 20,
        "lives": 3,
        "hits_per_life": 1,
    },
    "Hard": {
        "enemy_spawn_chance": 1.0,
        "extra_enemy_chance": 0.75,
        "enemy_score": 40,
        "lives": 1,
        "hits_per_life": 1,
    },
}

def lives_for_current_difficulty():
    return DIFFICULTY_PROFILES[difficulty]["lives"]
GRAPHICS_PROFILES = {
    "Low": {
        "stars": 18, "hills": 4, "glow": 0, "detail": 0,
        "star_outlines": False, "hill_outlines": False
    },
    "Medium": {
        "stars": 45, "hills": 6, "glow": 0, "detail": 0,
        "star_outlines": True, "hill_outlines": True
    },
    "High": {
        "stars": 70, "hills": 8, "glow": 2, "detail": 1,
        "star_outlines": True, "hill_outlines": True
    },
    "Ultra": {
        "stars": 105, "hills": 10, "glow": 3, "detail": 2,
        "star_outlines": True, "hill_outlines": True
    },
    "Ultra Mega": {
        "stars": 150, "hills": 12, "glow": 4, "detail": 3,
        "star_outlines": True, "hill_outlines": True
    },
}

DEFAULT_CONTROLS = {
    "move_left": [pygame.K_a, pygame.K_LEFT],
    "move_right": [pygame.K_d, pygame.K_RIGHT],
    "jump": [pygame.K_SPACE, pygame.K_w],
    "drop_through": [pygame.K_DOWN, pygame.K_s],
    "dash": [pygame.K_LSHIFT, pygame.K_RSHIFT],
    "pause": [pygame.K_ESCAPE, pygame.K_p],
    "main_menu": [pygame.K_m, pygame.K_HOME],
    "next_level": [pygame.K_n, pygame.K_RETURN],
    "retry": [pygame.K_r, pygame.K_BACKSPACE],
}

# ==============================
# SAVE SYSTEM
# ==============================

DEFAULT_DATA = {
    "coins": 0,
    "spent": 0,
    "score": 0,
    "level": 1,
    "controls": DEFAULT_CONTROLS,
    "graphics": "Medium",
    "upgrades": {
        "speed": 0,
        "jump": 0,
        "magnet": 0,
        "double": 0,
        "dash": 0
    }
}

def load_game():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                loaded = json.load(f)

            data = DEFAULT_DATA.copy()
            data.update(loaded)

            upgrades = DEFAULT_DATA["upgrades"].copy()
            saved_upgrades = data.get("upgrades", {})
            if not isinstance(saved_upgrades, dict):
                raise TypeError("Saved upgrades must be an object")
            for name in upgrades:
                if name in saved_upgrades:
                    upgrades[name] = min(
                        MAX_UPGRADE_LEVEL,
                        max(0, int(saved_upgrades[name]))
                    )
            data["upgrades"] = upgrades

            controls = {
                name: bindings.copy()
                for name, bindings in DEFAULT_CONTROLS.items()
            }
            saved_controls = data.get("controls", {})
            if isinstance(saved_controls, dict):
                for name, bindings in saved_controls.items():
                    if name not in controls or not isinstance(bindings, list):
                        continue
                    for index, key in enumerate(bindings[:2]):
                        try:
                            key = int(key)
                        except (TypeError, ValueError):
                            continue
                        key_name = pygame.key.name(key)
                        if key_name and key_name.lower() != "unknown":
                            controls[name][index] = key
            data["controls"] = controls
            graphics = data.get("graphics", "Medium")
            data["graphics"] = (
                graphics if graphics in GRAPHICS_LEVELS else "Medium"
            )

            return data

        except (ValueError, OSError, TypeError):
            pass

    return json.loads(json.dumps(DEFAULT_DATA))


data = load_game()

coins = data["coins"]
spent = data["spent"]
score = data["score"]
final_score = 0
score_time_ms = 0
level = max(1, data["level"])
upgrades = data["upgrades"]
controls = data["controls"]
graphics_setting = data["graphics"]

def ability_level(name):
    return upgrades[name] * ABILITY_NERF

def save_game():
    data = {
        "coins": coins,
        "spent": spent,
        "score": score,
        "level": level,
        "controls": controls,
        "graphics": graphics_setting,
        "upgrades": upgrades
    }

    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except OSError:
        print("Could not save game!")

UPGRADE_PRICES = {
    "speed": 20,
    "jump": 25,
    "magnet": 30,
    "double": 50,
    "dash": 35
}

UPGRADE_PRICE_GROWTH = {
    "speed": 12,
    "jump": 15,
    "magnet": 18,
    "double": 30,
    "dash": 20
}

def upgrade_price(name):
    return (
        UPGRADE_PRICES[name]
        + upgrades[name] * UPGRADE_PRICE_GROWTH[name]
    )

# ==============================
# PLAYER
# ==============================

player = pygame.Rect(60, 350, 34, 44)

velocity_x = 0
velocity_y = 0

gravity = 0.65
grounded = False
jumps_used = 0
platform_drop_timer = 0

lives = 3
hits_taken_this_life = 0
death_active = False
death_until = 0

camera = 0
checkpoint = 60
checkpoint_y = 350

invulnerable = 0

dash_timer = 0
dash_cooldown = 0

# ==============================
# WORLD
# ==============================

platforms = []
coins_list = []
enemies = []
obstacles = []
projectiles = []
boosts_list = []

coin_multiplier = 1
coin_multiplier_end = 0

world_width = 3500

paused = False
game_over = False
level_complete = False
next_chunk_x = 0
game_state = "menu"
game_mode = "adventure"
difficulty = "Normal"

shop_buttons = []
menu_buttons = []
difficulty_buttons = []
settings_buttons = []
graphics_buttons = []
waiting_for_control = None
settings_return_state = "menu"
reset_controls_button = pygame.Rect(150, 530, 230, 45)
settings_back_button = pygame.Rect(620, 530, 230, 45)
pause_settings_button = pygame.Rect(390, 405, 220, 48)
pause_resume_button = pygame.Rect(290, 320, 190, 50)
pause_menu_button = pygame.Rect(520, 320, 190, 50)
level_continue_button = pygame.Rect(390, 405, 220, 48)
game_over_retry_button = pygame.Rect(390, 390, 220, 48)
touch_button_rects = {
    "move_left": pygame.Rect(26, HEIGHT - 100, 76, 76),
    "move_right": pygame.Rect(112, HEIGHT - 100, 76, 76),
    "drop_through": pygame.Rect(WIDTH - 282, HEIGHT - 100, 76, 76),
    "dash": pygame.Rect(WIDTH - 194, HEIGHT - 100, 76, 76),
    "jump": pygame.Rect(WIDTH - 106, HEIGHT - 100, 76, 76),
    "pause": pygame.Rect(WIDTH - 76, 101, 60, 52),
}
touch_holds = {}
touch_controls_visible = IS_ANDROID
last_finger_mouse_time = -1000

def add_platform_obstacle(x, y, width):
    if width > 100 and random.random() < 0.35:
        obstacle_width = random.randint(40, 68)
        obstacle_x = x + random.randint(20, width - obstacle_width - 20)
        obstacles.append({
            "rect": pygame.Rect(obstacle_x, y - 22, obstacle_width, 22)
        })

def add_enemy(x, y, width, spawn_x=None):
    enemy_type = random.choice(("walker", "archer", "laser"))
    if difficulty == "Easy":
        shoot_cooldown = random.randint(60, 140)
    else:
        shoot_cooldown = random.randint(30, 85)
    enemies.append({
        "rect": pygame.Rect(
            x + 90 if spawn_x is None else spawn_x,
            y - 30,
            30,
            30
        ),
        "left": x + 20,
        "right": x + width - 10,
        "speed": random.choice([-3, -2, 2, 3]),
        "type": enemy_type,
        "shoot_cooldown": shoot_cooldown,
        "alive": True
    })

def create_platform_boost(x, y):
    roll = random.random()
    multiplier = None

    if roll < 0.0001:
        multiplier = 10
    elif roll < 0.0101:
        multiplier = 3
    elif roll < 0.0601:
        multiplier = 2

    if multiplier is not None:
        boosts_list.append({
            "x": x + random.randint(35, 145),
            "y": y - 55,
            "multiplier": multiplier,
            "taken": False
        })

def generate_chunk(target_x):
    global platforms, coins_list, enemies, obstacles, projectiles, boosts_list
    global world_width, next_chunk_x

    x = next_chunk_x

    if x == 0:
        platforms.append(pygame.Rect(0, 410, 260, 100))
        create_platform_boost(0, 410)
        x = 260

    while x < target_x:

        y = random.randint(380, 455)
        width = random.randint(150, 230)

        platform = pygame.Rect(x, y, width, 100)
        platforms.append(platform)
        if x > 0:
            add_platform_obstacle(x, y, width)
        create_platform_boost(x, y)

        # Coins
        for i in range(random.randint(1, 4)):
            coins_list.append({
                "x": random.randint(x + 20, x + width - 20),
                "y": y - 35,
                "taken": False
            })

        # Floating platforms
        if random.random() < 0.7:
            floating_y = y - random.randint(75, 165)
            floating_width = random.randint(80, 130)
            floating_x = x + random.randint(10, max(10, width - floating_width))

            platforms.append(
                pygame.Rect(
                    floating_x,
                    floating_y,
                    floating_width,
                    16
                )
            )

        # Enemies
        profile = DIFFICULTY_PROFILES[difficulty]
        if x > 200 and random.random() < profile["enemy_spawn_chance"]:
            add_enemy(x, y, width)
            if (
                profile["extra_enemy_chance"]
                and random.random() < profile["extra_enemy_chance"]
            ):
                add_enemy(x, y, width, spawn_x=x + 30)

        x += width + random.randint(60, 110)

    next_chunk_x = x
    world_width = x

def ensure_world_ahead():
    target_x = player.x + 3000
    if next_chunk_x < target_x:
        generate_chunk(target_x)

def remove_old_world():
    cutoff = camera - 1500
    platforms[:] = [
        platform for platform in platforms
        if platform.right >= cutoff
    ]
    coins_list[:] = [
        coin for coin in coins_list
        if coin["x"] >= cutoff
    ]
    enemies[:] = [
        enemy for enemy in enemies
        if enemy["rect"].right >= cutoff
    ]
    obstacles[:] = [
        obstacle for obstacle in obstacles
        if obstacle["rect"].right >= cutoff
    ]
    projectiles[:] = [
        projectile for projectile in projectiles
        if projectile["x"] >= cutoff
    ]
    boosts_list[:] = [
        boost for boost in boosts_list
        if boost["x"] >= cutoff
    ]

def create_level():
    global platforms, coins_list, enemies, obstacles, projectiles, boosts_list
    global world_width, next_chunk_x

    platforms = []
    coins_list = []
    enemies = []
    obstacles = []
    projectiles = []
    boosts_list = []
    next_chunk_x = 0
    world_width = 3500
    generate_chunk(world_width)

def create_adventure_level():
    global platforms, coins_list, enemies, obstacles, projectiles, boosts_list
    global world_width, next_chunk_x

    platforms = []
    coins_list = []
    enemies = []
    obstacles = []
    projectiles = []
    boosts_list = []
    next_chunk_x = 0

    world_width = 3500 + level * 400
    x = 0

    while x < world_width:
        y = random.randint(380, 455)
        width = random.randint(150, 230)

        platform = pygame.Rect(x, y, width, 100)
        platforms.append(platform)
        if x > 0:
            add_platform_obstacle(x, y, width)
        create_platform_boost(x, y)

        for i in range(random.randint(1, 4)):
            coins_list.append({
                "x": random.randint(x + 20, x + width - 20),
                "y": y - 35,
                "taken": False
            })

        if random.random() < 0.7:
            floating_y = y - random.randint(75, 165)
            floating_width = random.randint(80, 130)
            floating_x = x + random.randint(10, max(10, width - floating_width))
            platforms.append(
                pygame.Rect(floating_x, floating_y, floating_width, 16)
            )

        profile = DIFFICULTY_PROFILES[difficulty]
        if x > 200 and random.random() < profile["enemy_spawn_chance"]:
            add_enemy(x, y, width)
            if (
                profile["extra_enemy_chance"]
                and random.random() < profile["extra_enemy_chance"]
            ):
                add_enemy(x, y, width, spawn_x=x + 30)

        x += width + random.randint(60, 110)

    platforms.append(pygame.Rect(world_width, 410, 400, 100))
    add_platform_obstacle(world_width, 410, 400)
    create_platform_boost(world_width, 410)

    for i in range(4):
        coins_list.append({
            "x": world_width + 50 + i * 45,
            "y": 370,
            "taken": False
        })

def create_infinite_level():
    global platforms, coins_list, enemies, obstacles, projectiles, boosts_list
    global world_width, next_chunk_x

    platforms = []
    coins_list = []
    enemies = []
    obstacles = []
    projectiles = []
    boosts_list = []
    next_chunk_x = 0
    world_width = 3500
    generate_chunk(world_width)

# ==============================
# DRAWING
# ==============================

def draw_text(text, x, y, color=WHITE, font=FONT):
    value = str(text)
    outline = font.render(value, True, OUTLINE)
    surface = font.render(value, True, color)
    for offset_x, offset_y in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        screen.blit(outline, (x + offset_x, y + offset_y))
    screen.blit(surface, (x, y))

def draw_text_centered(text, center_x, y, color=WHITE, font=FONT):
    surface = font.render(str(text), True, color)
    draw_text(
        text,
        center_x - surface.get_width() // 2,
        y,
        color,
        font
    )

def draw_panel(rect, fill=PANEL, accent=None, radius=12):
    bounds = pygame.Rect(rect)
    shadow = bounds.move(0, 5)
    pygame.draw.rect(
        screen,
        (5, 10, 21),
        shadow,
        border_radius=radius
    )
    pygame.draw.rect(
        screen,
        fill,
        bounds,
        border_radius=radius
    )
    pygame.draw.rect(
        screen,
        OUTLINE,
        bounds,
        3,
        border_radius=radius
    )
    pygame.draw.rect(
        screen,
        PANEL_EDGE,
        bounds,
        1,
        border_radius=radius
    )
    pygame.draw.line(
        screen,
        (91, 119, 151),
        (bounds.x + radius, bounds.y + 2),
        (bounds.right - radius, bounds.y + 2),
        1
    )
    if accent is not None and bounds.height > 24:
        pygame.draw.rect(
            screen,
            accent,
            (bounds.x + 2, bounds.y + 12, 4, bounds.height - 24),
            border_radius=2
        )

def draw_coin_icon(center, radius=12):
    pygame.draw.circle(screen, (111, 69, 18), center, radius + 2)
    pygame.draw.circle(screen, GOLD, center, radius)
    pygame.draw.circle(screen, PALE_GOLD, center, radius - 3, 2)
    pygame.draw.line(
        screen,
        (177, 115, 24),
        (center[0], center[1] - radius + 4),
        (center[0], center[1] + radius - 4),
        2
    )
    pygame.draw.circle(
        screen,
        OUTLINE,
        center,
        radius + 1,
        1
    )

def draw_heart_icon(center, size=10, color=RED):
    x, y = center
    heart = [
        (x, y + size),
        (x - size, y),
        (x - size, y - size // 2),
        (x - size // 2, y - size),
        (x, y - size // 3),
        (x + size // 2, y - size),
        (x + size, y - size // 2),
        (x + size, y),
    ]
    pygame.draw.polygon(screen, color, heart)
    pygame.draw.polygon(screen, OUTLINE, heart, 2)
    pygame.draw.line(
        screen,
        (255, 169, 169),
        (x - size // 2, y - size // 2),
        (x - 2, y - size // 3),
        2
    )

def draw_upgrade_icon(name, center):
    x, y = center
    icon_colors = {
        "speed": CYAN,
        "jump": (115, 205, 255),
        "magnet": (255, 132, 112),
        "double": PALE_GOLD,
        "dash": (208, 142, 255),
    }
    color = icon_colors[name]
    pygame.draw.circle(screen, (13, 23, 40), center, 15)
    pygame.draw.circle(screen, PANEL_EDGE, center, 15, 1)

    if name == "speed":
        for offset in (-4, 2, 8):
            pygame.draw.line(
                screen,
                color,
                (x - 9 + offset, y - 5),
                (x - 3 + offset, y),
                2
            )
            pygame.draw.line(
                screen,
                color,
                (x - 3 + offset, y),
                (x - 9 + offset, y + 5),
                2
            )
    elif name in ("jump", "double"):
        for offset in ((0,) if name == "jump" else (-4, 4)):
            pygame.draw.line(screen, color, (x + offset, y + 8), (x + offset, y - 7), 3)
            pygame.draw.line(screen, color, (x + offset, y - 7), (x + offset - 5, y - 2), 3)
            pygame.draw.line(screen, color, (x + offset, y - 7), (x + offset + 5, y - 2), 3)
    elif name == "magnet":
        pygame.draw.arc(
            screen,
            color,
            (x - 9, y - 10, 18, 20),
            math.pi,
            2 * math.pi,
            3
        )
        pygame.draw.line(screen, color, (x - 9, y), (x - 9, y + 7), 3)
        pygame.draw.line(screen, color, (x + 9, y), (x + 9, y + 7), 3)
    else:
        bolt = [(x + 2, y - 11), (x - 7, y + 1), (x - 1, y + 1), (x - 3, y + 10), (x + 8, y - 3), (x + 2, y - 3)]
        pygame.draw.polygon(screen, color, bolt)

def draw_menu_icon(kind, center):
    x, y = center
    if kind == "adventure":
        pygame.draw.line(screen, PALE_GOLD, (x - 7, y - 13), (x - 7, y + 13), 3)
        pygame.draw.polygon(
            screen,
            GOLD,
            [(x - 5, y - 12), (x + 12, y - 7), (x - 5, y - 1)]
        )
        pygame.draw.polygon(
            screen,
            OUTLINE,
            [(x - 5, y - 12), (x + 12, y - 7), (x - 5, y - 1)],
            1
        )
    elif kind == "infinite":
        pygame.draw.ellipse(screen, CYAN, (x - 14, y - 8, 17, 16), 3)
        pygame.draw.ellipse(screen, CYAN, (x - 3, y - 8, 17, 16), 3)
        pygame.draw.circle(screen, PALE_GOLD, (x, y), 2)
    else:
        for angle in range(0, 360, 45):
            radians = math.radians(angle)
            start = (x + int(math.cos(radians) * 7), y + int(math.sin(radians) * 7))
            end = (x + int(math.cos(radians) * 13), y + int(math.sin(radians) * 13))
            pygame.draw.line(screen, CYAN, start, end, 3)
        pygame.draw.circle(screen, CYAN, center, 8, 3)
        pygame.draw.circle(screen, OUTLINE, center, 3)

def draw_icon_button(rect, label, icon_kind, hover=False, selected=False):
    fill = PANEL_HOVER if hover else PANEL_RAISED
    draw_panel(
        rect,
        fill=fill,
        accent=GOLD if hover or selected else CYAN,
        radius=13
    )
    bounds = pygame.Rect(rect)
    draw_menu_icon(icon_kind, (bounds.x + 37, bounds.centery))
    draw_text_centered(
        label,
        bounds.centerx + 18,
        bounds.y + 12,
        GOLD if selected else WHITE,
        FONT
    )

def control_display(action):
    return " / ".join(
        pygame.key.name(key).upper()
        for key in controls[action]
    )

def draw_player():
    detail = GRAPHICS_PROFILES[graphics_setting]["detail"]
    hero = pygame.Rect(
        player.x - camera,
        player.y,
        player.width,
        player.height
    )

    if invulnerable > 0 and invulnerable % 8 >= 4:
        return

    pygame.draw.ellipse(
        screen,
        (5, 10, 20),
        (hero.x - 4, hero.bottom - 3, hero.width + 8, 9)
    )
    pygame.draw.ellipse(
        screen,
        (31, 47, 68),
        (hero.x - 2, hero.bottom - 2, hero.width + 4, 5)
    )
    pygame.draw.rect(
        screen,
        (28, 91, 157),
        (hero.x + 2, hero.y + 13, hero.width - 4, hero.height - 14),
        border_radius=8
    )
    pygame.draw.rect(
        screen,
        BLUE,
        (hero.x + 3, hero.y + 11, hero.width - 6, hero.height - 15),
        border_radius=8
    )
    pygame.draw.rect(
        screen,
        OUTLINE,
        (hero.x + 2, hero.y + 10, hero.width - 4, hero.height - 13),
        2,
        border_radius=8
    )
    pygame.draw.line(
        screen,
        (137, 213, 255),
        (hero.x + 7, hero.y + 17),
        (hero.x + 7, hero.bottom - 10),
        2
    )
    if detail >= 1:
        pygame.draw.rect(
            screen,
            (18, 54, 91),
            (hero.x + 11, hero.y + 27, hero.width - 22, 5),
            border_radius=2
        )

    pygame.draw.circle(
        screen,
        (255, 211, 171),
        (hero.centerx, hero.top + 10),
        10
    )
    pygame.draw.circle(
        screen,
        OUTLINE,
        (hero.centerx, hero.top + 10),
        10,
        1
    )
    pygame.draw.arc(
        screen,
        (89, 49, 37),
        (hero.centerx - 10, hero.top + 1, 20, 17),
        math.pi,
        2 * math.pi,
        4
    )
    for eye_x in (hero.centerx - 4, hero.centerx + 4):
        pygame.draw.circle(screen, DARK, (eye_x, hero.top + 10), 2)
    pygame.draw.circle(
        screen,
        (190, 86, 88),
        (hero.centerx, hero.top + 16),
        2
    )
    pygame.draw.line(
        screen,
        RED,
        (hero.x + 5, hero.y + 22),
        (hero.right - 5, hero.y + 22),
        4
    )
    pygame.draw.polygon(
        screen,
        (255, 139, 125),
        [
            (hero.x + 5, hero.y + 21),
            (hero.x + 17, hero.y + 22),
            (hero.x + 10, hero.y + 29),
        ]
    )
    for foot_x in (hero.x + 4, hero.right - 15):
        pygame.draw.rect(
            screen,
            (19, 34, 57),
            (foot_x, hero.bottom - 6, 12, 6),
            border_radius=3
        )
        pygame.draw.line(
            screen,
            (115, 145, 177),
            (foot_x + 2, hero.bottom - 3),
            (foot_x + 8, hero.bottom - 3),
            1
        )

    if detail >= 2:
        pygame.draw.circle(screen, PALE_GOLD, (hero.centerx, hero.y + 31), 2)

def draw_background():
    top_color = (10, 18, 36)
    bottom_color = (24, 43, 66)
    profile = GRAPHICS_PROFILES[graphics_setting]
    if graphics_setting == "Low":
        screen.fill(top_color)
    else:
        bands = 24
        band_height = HEIGHT // bands + 1
        for band in range(bands):
            blend = band / max(1, bands - 1)
            color = tuple(
                int(top * (1 - blend) + bottom * blend)
                for top, bottom in zip(top_color, bottom_color)
            )
            pygame.draw.rect(
                screen,
                color,
                (0, band * band_height, WIDTH, band_height + 1)
            )

    for i in range(profile["stars"]):
        sx = (i * 137 - camera // 3) % WIDTH
        sy = (i * 71) % 280
        radius = 1 + (i % 4 == 0)

        if profile["glow"] and i % 3 == 0:
            pygame.draw.circle(
                screen,
                (39, 68, 96),
                (sx, sy),
                profile["glow"]
            )
        pygame.draw.circle(
            screen,
            (116, 153, 191),
            (sx, sy),
            radius
        )
        if i % 7 == 0 and profile["detail"] >= 1:
            pygame.draw.circle(screen, PALE_GOLD, (sx, sy), 1)

    hill_count = profile["hills"]
    hill_spacing = (WIDTH + 250) // hill_count
    for i in range(hill_count):
        x = (i * hill_spacing - camera // 5) % (WIDTH + 250)
        pygame.draw.circle(
            screen,
            (23, 42, 66),
            (x, 560),
            150
        )
        pygame.draw.arc(
            screen,
            (36, 61, 88),
            (x - 146, 414, 292, 292),
            math.pi,
            2 * math.pi,
            2
        )

    pygame.draw.line(
        screen,
        (52, 83, 109),
        (0, 558),
        (WIDTH, 558),
        1
    )

def draw_world():
    profile = GRAPHICS_PROFILES[graphics_setting]
    detail = profile["detail"]

    # Platforms
    for platform in platforms:

        rect = pygame.Rect(
            platform.x - camera,
            platform.y,
            platform.width,
            platform.height
        )

        if rect.right < 0 or rect.left > WIDTH:
            continue

        pygame.draw.rect(
            screen,
            (7, 13, 23),
            rect.move(0, 6),
            border_radius=6
        )
        pygame.draw.rect(
            screen,
            (42, 63, 88),
            rect,
            border_radius=6
        )
        pygame.draw.rect(
            screen,
            (82, 111, 140),
            (rect.x + 2, rect.y + 9, rect.width - 4, max(1, rect.height - 11)),
            border_radius=4
        )
        pygame.draw.rect(
            screen,
            OUTLINE,
            rect,
            2,
            border_radius=6
        )

        pygame.draw.rect(
            screen,
            (43, 149, 123),
            (rect.x + 1, rect.y + 1, rect.width - 2, 9),
            border_radius=4
        )
        pygame.draw.line(
            screen,
            (128, 233, 178),
            (rect.x + 9, rect.y + 3),
            (rect.right - 10, rect.y + 3),
            2
        )
        if detail >= 1:
            for seam_x in range(rect.x + 35, rect.right - 12, 56):
                pygame.draw.line(
                    screen,
                    (53, 78, 105),
                    (seam_x, rect.y + 17),
                    (seam_x, rect.bottom - 8),
                    1
                )
        if detail >= 2:
            pygame.draw.line(
                screen,
                (157, 199, 224),
                (rect.x + 12, rect.y + 12),
                (rect.right - 12, rect.y + 12),
                1
            )
        if detail >= 3:
            for bolt_x in (rect.x + 12, rect.right - 12):
                pygame.draw.circle(
                    screen,
                    GOLD,
                    (bolt_x, rect.y + 23),
                    2
                )
        pygame.draw.rect(
            screen,
            OUTLINE,
            (rect.x + 1, rect.y + 1, rect.width - 2, 9),
            1,
            border_radius=4
        )

    for obstacle in obstacles:
        rect = obstacle["rect"].copy()
        rect.x -= camera
        if rect.right < 0 or rect.left > WIDTH:
            continue

        pygame.draw.rect(
            screen,
            (65, 27, 38),
            (rect.x, rect.bottom - 5, rect.width, 6),
            border_radius=3
        )
        spike_width = max(1, rect.width // 3)
        for spike_x in range(rect.left, rect.right, spike_width):
            points = [
                (spike_x, rect.bottom),
                (min(spike_x + spike_width, rect.right), rect.bottom),
                (spike_x + spike_width // 2, rect.top)
            ]
            pygame.draw.polygon(
                screen,
                (117, 41, 58),
                points
            )
            pygame.draw.polygon(
                screen,
                RED,
                [
                    (spike_x + 2, rect.bottom - 3),
                    (min(spike_x + spike_width - 2, rect.right), rect.bottom - 3),
                    (spike_x + spike_width // 2, rect.top + 5)
                ]
            )
            pygame.draw.line(
                screen,
                (255, 164, 157),
                (spike_x + spike_width // 2, rect.top + 5),
                (spike_x + spike_width // 2 - 3, rect.top + 13),
                2
            )

    # Coins
    for coin in coins_list:

        if coin["taken"]:
            continue

        cx = int(coin["x"] - camera)
        bob = int(math.sin(pygame.time.get_ticks() / 190 + coin["x"]) * 2)
        cy = int(coin["y"]) + bob

        if -20 < cx < WIDTH + 20:

            if detail >= 3:
                pygame.draw.circle(
                    screen,
                    (91, 61, 20),
                    (cx, cy + 2),
                    14
                )
            pygame.draw.ellipse(
                screen,
                (128, 79, 16),
                (cx - 9, cy - 12, 18, 24)
            )
            pygame.draw.ellipse(
                screen,
                GOLD,
                (cx - 8, cy - 11, 16, 22)
            )
            pygame.draw.ellipse(
                screen,
                (255, 229, 131),
                (cx - 5, cy - 8, 10, 16),
                1
            )
            pygame.draw.line(
                screen,
                (188, 126, 28),
                (cx, cy - 6),
                (cx, cy + 6),
                2
            )
            pygame.draw.circle(screen, WHITE, (cx - 3, cy - 6), 2)
            pygame.draw.ellipse(
                screen,
                OUTLINE,
                (cx - 9, cy - 12, 18, 24),
                2
            )

    # Coin multipliers
    boost_colors = {
        2: (255, 205, 55),
        3: (110, 190, 255),
        10: (230, 75, 220)
    }

    for boost in boosts_list:
        if boost["taken"]:
            continue

        bx = int(boost["x"] - camera)
        by = int(boost["y"])
        multiplier = boost["multiplier"]

        if -30 < bx < WIDTH + 30:
            pulse = int((pygame.time.get_ticks() // 120) % 3)
            pygame.draw.circle(screen, (9, 15, 30), (bx, by + 3), 21 + pulse)
            gem = [
                (bx, by - 19),
                (bx + 16, by - 9),
                (bx + 16, by + 9),
                (bx, by + 19),
                (bx - 16, by + 9),
                (bx - 16, by - 9),
            ]
            pygame.draw.polygon(screen, boost_colors[multiplier], gem)
            pygame.draw.polygon(screen, OUTLINE, gem, 2)
            pygame.draw.line(
                screen,
                PALE_GOLD if multiplier == 2 else WHITE,
                (bx - 7, by - 9),
                (bx + 1, by - 14),
                2
            )
            label = ICON_FONT.render(f"{multiplier}x", True, OUTLINE)
            screen.blit(
                label,
                (bx - label.get_width() // 2, by - label.get_height() // 2)
            )

    enemy_colors = {
        "walker": RED,
        "archer": (230, 145, 65),
        "laser": (190, 75, 220)
    }

    for enemy in enemies:

        if not enemy["alive"]:
            continue

        rect = enemy["rect"].copy()
        rect.x -= camera
        if rect.right < 0 or rect.left > WIDTH:
            continue

        enemy_type = enemy["type"]
        pygame.draw.rect(
            screen,
            enemy_colors[enemy_type],
            rect,
            border_radius=9
        )
        pygame.draw.rect(
            screen,
            OUTLINE,
            rect,
            2,
            border_radius=9
        )
        if enemy_type == "walker":
            pygame.draw.polygon(
                screen,
                (255, 160, 126),
                [(rect.x + 4, rect.y + 5), (rect.x + 8, rect.y - 2), (rect.x + 12, rect.y + 6)]
            )
            pygame.draw.polygon(
                screen,
                (255, 160, 126),
                [(rect.right - 12, rect.y + 6), (rect.right - 8, rect.y - 2), (rect.right - 4, rect.y + 5)]
            )
            for eye_x in (rect.x + 8, rect.right - 8):
                pygame.draw.circle(screen, WHITE, (eye_x, rect.y + 11), 4)
                pygame.draw.circle(screen, OUTLINE, (eye_x + 1, rect.y + 11), 2)
            pygame.draw.line(
                screen,
                (93, 25, 42),
                (rect.x + 9, rect.y + 21),
                (rect.right - 9, rect.y + 21),
                3
            )
            for tooth_x in (rect.centerx - 3, rect.centerx + 3):
                pygame.draw.line(
                    screen,
                    (255, 223, 215),
                    (tooth_x, rect.y + 21),
                    (tooth_x, rect.y + 24),
                    2
                )
        elif enemy_type == "archer":
            pygame.draw.polygon(
                screen,
                (138, 72, 39),
                [
                    (rect.x + 2, rect.y + 11),
                    (rect.centerx, rect.y - 5),
                    (rect.right - 2, rect.y + 11),
                    (rect.right - 6, rect.y + 20),
                    (rect.x + 6, rect.y + 20),
                ]
            )
            pygame.draw.circle(screen, WHITE, (rect.centerx - 4, rect.y + 13), 2)
            pygame.draw.circle(screen, WHITE, (rect.centerx + 4, rect.y + 13), 2)
            pygame.draw.arc(
                screen,
                PALE_GOLD,
                (rect.right - 5, rect.y + 8, 11, 19),
                -math.pi / 2,
                math.pi / 2,
                2
            )
            pygame.draw.line(
                screen,
                PALE_GOLD,
                (rect.right + 1, rect.y + 9),
                (rect.right + 1, rect.y + 27),
                1
            )
        else:
            pygame.draw.polygon(
                screen,
                (98, 47, 150),
                [
                    (rect.x + 4, rect.y + 7),
                    (rect.centerx, rect.y - 4),
                    (rect.right - 4, rect.y + 7),
                    (rect.right - 5, rect.y + 13),
                    (rect.x + 5, rect.y + 13),
                ]
            )
            pygame.draw.rect(
                screen,
                (255, 94, 171),
                (rect.x + 5, rect.y + 12, rect.width - 10, 5),
                border_radius=2
            )
            pygame.draw.line(
                screen,
                (255, 198, 236),
                (rect.x + 8, rect.y + 13),
                (rect.right - 8, rect.y + 13),
                1
            )
            pygame.draw.circle(screen, PALE_GOLD, (rect.centerx, rect.bottom - 6), 2)
        if detail >= 2:
            pygame.draw.line(
                screen,
                (255, 222, 129),
                (rect.x + 7, rect.bottom - 3),
                (rect.right - 7, rect.bottom - 3),
                1
            )

    for projectile in projectiles:
        px = int(projectile["x"] - camera)
        py = int(projectile["y"])
        if px < -40 or px > WIDTH + 40:
            continue
        if detail == 0:
            projectile_color = (
                (255, 80, 110)
                if projectile["type"] == "laser"
                else (190, 145, 90)
            )
            pygame.draw.circle(screen, OUTLINE, (px, py), 6)
            pygame.draw.circle(screen, projectile_color, (px, py), 4)
            continue

        if projectile["type"] == "laser":
            pygame.draw.line(
                screen,
                (113, 32, 91),
                (px - int(projectile["vx"] * 2), py - int(projectile["vy"] * 2)),
                (px + int(projectile["vx"] * 2), py + int(projectile["vy"] * 2)),
                7
            )
            pygame.draw.line(
                screen,
                (255, 80, 150),
                (px - int(projectile["vx"] * 2), py - int(projectile["vy"] * 2)),
                (px + int(projectile["vx"] * 2), py + int(projectile["vy"] * 2)),
                3
            )
            pygame.draw.circle(screen, WHITE, (px, py), 4)
        else:
            pygame.draw.line(
                screen,
                (87, 56, 35),
                (px - int(projectile["vx"] * 2), py - int(projectile["vy"] * 2)),
                (px + int(projectile["vx"] * 2), py + int(projectile["vy"] * 2)),
                5
            )
            pygame.draw.line(
                screen,
                (224, 172, 111),
                (px - int(projectile["vx"] * 2), py - int(projectile["vy"] * 2)),
                (px + int(projectile["vx"] * 2), py + int(projectile["vy"] * 2)),
                2
            )
            pygame.draw.polygon(
                screen,
                PALE_GOLD,
                [
                    (px + int(projectile["vx"] * 2), py + int(projectile["vy"] * 2)),
                    (px + int(projectile["vx"]), py + int(projectile["vy"]) - 3),
                    (px + int(projectile["vx"]), py + int(projectile["vy"]) + 3),
                ]
            )

    if game_mode == "adventure":
        flag_x = world_width - camera
        pygame.draw.line(
            screen,
            OUTLINE,
            (flag_x, 300),
            (flag_x, 410),
            9
        )
        pygame.draw.line(
            screen,
            (180, 203, 218),
            (flag_x, 300),
            (flag_x, 410),
            5
        )
        pygame.draw.polygon(
            screen,
            OUTLINE,
            [
                (flag_x, 300),
                (flag_x + 57, 315),
                (flag_x, 330),
            ]
        )
        pygame.draw.polygon(
            screen,
            GOLD,
            [
                (flag_x + 3, 303),
                (flag_x + 54, 315),
                (flag_x + 3, 327),
            ]
        )
        pygame.draw.line(
            screen,
            PALE_GOLD,
            (flag_x + 7, 306),
            (flag_x + 30, 312),
            2
        )

    draw_player()

# ==============================
# SHOP
# ==============================

UPGRADE_NAMES = [
    ("speed", "Speed"),
    ("jump", "Jump Power"),
    ("magnet", "Coin Magnet"),
    ("double", "Double Jump"),
    ("dash", "Dash Power")
]

def buy_upgrade(name):
    global coins, spent

    if upgrades[name] >= MAX_UPGRADE_LEVEL:
        return

    cost = upgrade_price(name)

    if coins < cost:
        return

    coins -= cost
    upgrades[name] += 1

    save_game()

def draw_shop():
    draw_panel((12, 148, 276, 380), accent=GOLD)
    draw_text("UPGRADE SHOP", 30, 161, GOLD, FONT)
    draw_text("PERMANENT UPGRADES", 31, 184, (159, 180, 203), TINY)

    shop_buttons.clear()
    mouse = pygame.mouse.get_pos()
    for index, (key, name) in enumerate(UPGRADE_NAMES):
        y = 204 + index * 53
        rect = pygame.Rect(22, y, 256, 46)
        shop_buttons.append((rect, key))
        hovered = rect.collidepoint(mouse)
        fill = PANEL_HOVER if hovered else (24, 40, 62)
        pygame.draw.rect(screen, fill, rect, border_radius=8)
        pygame.draw.rect(
            screen,
            GOLD if hovered else (54, 75, 99),
            rect,
            1,
            border_radius=8
        )
        draw_upgrade_icon(key, (43, y + 23))
        draw_text(name, 63, y + 4, WHITE, SMALL)
        draw_text(
            f"LEVEL {upgrades[key]}/{MAX_UPGRADE_LEVEL}",
            63,
            y + 25,
            (164, 184, 204),
            TINY
        )
        pygame.draw.rect(
            screen,
            (10, 18, 30),
            (137, y + 31, 59, 5),
            border_radius=2
        )
        progress = int(59 * upgrades[key] / MAX_UPGRADE_LEVEL)
        if progress:
            pygame.draw.rect(
                screen,
                CYAN if key != "double" else GOLD,
                (137, y + 31, progress, 5),
                border_radius=2
            )

        price = (
            "MAX"
            if upgrades[key] >= MAX_UPGRADE_LEVEL
            else str(upgrade_price(key))
        )
        price_color = (
            PALE_GOLD
            if upgrades[key] >= MAX_UPGRADE_LEVEL or coins >= upgrade_price(key)
            else (164, 174, 190)
        )
        price_surface = TINY.render(price, True, price_color)
        screen.blit(
            price_surface,
            (232 - price_surface.get_width(), y + 16)
        )
        if upgrades[key] < MAX_UPGRADE_LEVEL:
            draw_coin_icon((255, y + 23), 8)

    pygame.draw.line(screen, (57, 78, 101), (30, 473), (270, 473), 1)
    draw_coin_icon((42, 499), 10)
    draw_text("YOUR COINS", 60, 481, (164, 184, 204), TINY)
    draw_text(f"{coins:,}", 60, 497, PALE_GOLD, FONT)

def draw_menu():
    global menu_buttons, difficulty_buttons

    draw_background()
    draw_text_centered("COINBOUND", WIDTH // 2, 35, GOLD, LOGO_FONT)
    draw_text_centered(
        "RUN  /  COLLECT  /  EVOLVE",
        WIDTH // 2,
        105,
        (169, 197, 217),
        SMALL
    )
    draw_panel((804, 58, 174, 54), accent=GOLD, radius=14)
    draw_coin_icon((832, 85), 12)
    draw_text(f"{coins:,}", 854, 73, WHITE, FONT)
    draw_shop()
    menu_buttons = []
    menu_items = (
        (pygame.Rect(350, 178, 315, 84), "adventure", "ADVENTURE", "Complete levels and collect rewards"),
        (pygame.Rect(350, 282, 315, 84), "infinite", "INFINITE RUN", "See how long you can survive"),
        (pygame.Rect(350, 386, 315, 84), "settings", "SETTINGS", "Controls and visual quality"),
    )
    for rect, action, title, subtitle in menu_items:
        menu_buttons.append((rect, action))
        draw_icon_button(
            rect,
            title,
            action,
            hover=rect.collidepoint(pygame.mouse.get_pos())
        )
        draw_text(subtitle, rect.x + 68, rect.y + 53, (177, 197, 216), TINY)

    draw_text("DIFFICULTY", 350, 501, (177, 197, 216), TINY)
    difficulty_buttons = []
    difficulty_colors = {
        "Easy": GREEN,
        "Normal": CYAN,
        "Hard": RED,
    }
    for index, option in enumerate(DIFFICULTIES):
        rect = pygame.Rect(444 + index * 82, 480, 76, 60)
        difficulty_buttons.append((rect, option))
        selected = option == difficulty
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(
            screen,
            PANEL_HOVER if selected or hovered else PANEL,
            rect,
            border_radius=8
        )
        pygame.draw.rect(
            screen,
            difficulty_colors[option] if selected or hovered else PANEL_EDGE,
            rect,
            2 if selected else 1,
            border_radius=8
        )
        draw_text_centered(
            option.upper(),
            rect.centerx,
            rect.y + 5,
            difficulty_colors[option] if selected else WHITE,
            TINY
        )
        draw_text_centered(
            f"{DIFFICULTY_PROFILES[option]['lives']} LIVES",
            rect.centerx,
            rect.y + 22,
            (177, 197, 216),
            TINY
        )
        draw_text_centered(
            f"{DIFFICULTY_PROFILES[option]['enemy_score']} PTS/KILL",
            rect.centerx,
            rect.y + 40,
            (177, 197, 216),
            TINY
        )

def draw_settings():
    draw_background()
    draw_text_centered("SETTINGS", WIDTH // 2, 20, GOLD, BIG)
    draw_text_centered(
        "Choose a control slot, then press the key you want to use.",
        WIDTH // 2,
        80,
        (177, 197, 216),
        SMALL
    )
    draw_panel((122, 112, 756, 305), accent=CYAN)
    draw_text("ACTION", 157, 125, (154, 179, 203), TINY)
    draw_text_centered("PRIMARY", 510, 125, (154, 179, 203), TINY)
    draw_text_centered("ALTERNATE", 706, 125, (154, 179, 203), TINY)

    settings_buttons.clear()
    graphics_buttons.clear()
    mouse = pygame.mouse.get_pos()

    for row, (action, label) in enumerate(CONTROL_ACTIONS):
        y = 146 + row * 28
        if row % 2 == 0:
            pygame.draw.rect(
                screen,
                (23, 39, 61),
                (144, y - 1, 712, 26),
                border_radius=6
            )
        draw_text(label, 158, y + 4, WHITE, SMALL)

        for index in range(2):
            rect = pygame.Rect(430 + index * 196, y, 160, 25)
            settings_buttons.append((rect, action, index))
            selected = waiting_for_control == (action, index)
            hovered = rect.collidepoint(mouse)
            pygame.draw.rect(
                screen,
                PANEL_HOVER if selected or hovered else (31, 51, 76),
                rect,
                border_radius=6
            )
            pygame.draw.rect(
                screen,
                GOLD if selected or hovered else (69, 93, 120),
                rect,
                1,
                border_radius=6
            )
            key_label = (
                "PRESS A KEY..."
                if selected
                else pygame.key.name(controls[action][index]).upper()
            )
            draw_text_centered(
                key_label,
                rect.centerx,
                rect.y + 5,
                GOLD if selected else WHITE,
                TINY
            )

    draw_panel((122, 429, 756, 83), accent=GOLD)
    draw_text("GRAPHICS", 151, 444, WHITE, SMALL)
    draw_text("DETAIL", 151, 463, (154, 179, 203), TINY)
    for index, quality in enumerate(GRAPHICS_LEVELS):
        rect = pygame.Rect(305 + index * 110, 447, 104, 42)
        graphics_buttons.append((rect, quality))
        selected = quality == graphics_setting
        hovered = rect.collidepoint(mouse)
        pygame.draw.rect(
            screen,
            PANEL_HOVER if selected or hovered else (31, 51, 76),
            rect,
            border_radius=7
        )
        pygame.draw.rect(
            screen,
            GOLD if selected or hovered else (69, 93, 120),
            rect,
            1,
            border_radius=7
        )
        draw_text_centered(
            quality.upper(),
            rect.centerx,
            rect.y + 13,
            GOLD if selected else WHITE,
            TINY
        )

    for rect, label, active in (
        (reset_controls_button, "RESET CONTROLS", reset_controls_button.collidepoint(mouse)),
        (
            settings_back_button,
            "BACK TO PAUSE" if settings_return_state == "paused" else "BACK TO MENU",
            settings_back_button.collidepoint(mouse)
        ),
    ):
        draw_panel(
            rect,
            fill=PANEL_HOVER if active else PANEL_RAISED,
            accent=GOLD if active else CYAN,
            radius=9
        )
        draw_text_centered(label, rect.centerx, rect.y + 12, WHITE, SMALL)

def draw_hud():
    max_lives = lives_for_current_difficulty()

    draw_panel((12, 12, 274, 72), fill=(14, 24, 41), accent=GOLD, radius=12)
    draw_coin_icon((39, 45), 11)
    draw_text("COINS", 58, 20, (173, 195, 216), TINY)
    draw_text(f"{coins:,}", 58, 40, PALE_GOLD, FONT)
    draw_text("LIVES", 190, 20, (173, 195, 216), TINY)
    if lives > 0:
        for index in range(min(lives, max_lives)):
            draw_heart_icon((199 + index * 18, 54), 7)
    else:
        draw_text(f"0 / {max_lives}", 195, 44, RED, SMALL)

    draw_panel((295, 12, 312, 72), fill=(14, 24, 41), accent=CYAN, radius=12)
    star_center = (320, 46)
    star_points = [
        (star_center[0], star_center[1] - 13),
        (star_center[0] + 4, star_center[1] - 4),
        (star_center[0] + 13, star_center[1]),
        (star_center[0] + 4, star_center[1] + 4),
        (star_center[0], star_center[1] + 13),
        (star_center[0] - 4, star_center[1] + 4),
        (star_center[0] - 13, star_center[1]),
        (star_center[0] - 4, star_center[1] - 4),
    ]
    pygame.draw.polygon(screen, GOLD, star_points)
    pygame.draw.polygon(screen, OUTLINE, star_points, 1)
    draw_text("SCORE", 343, 20, (173, 195, 216), TINY)
    draw_text(f"{score:,}", 343, 40, WHITE, FONT)
    draw_text(
        "INFINITE" if game_mode == "infinite" else f"LEVEL {level}",
        496,
        21,
        CYAN,
        TINY
    )
    draw_text(
        f"{difficulty.upper()}  /  {score_time_ms // 1000}s",
        496,
        46,
        WHITE,
        TINY
    )

    draw_panel((622, 12, 366, 72), fill=(14, 24, 41), accent=GREEN, radius=12)
    if coin_multiplier > 1:
        remaining = max(
            0,
            (coin_multiplier_end - pygame.time.get_ticks()) // 1000
        )
        boost_label = f"{coin_multiplier}x  /  {remaining}s"
        boost_color = PALE_GOLD
    else:
        boost_label = "NO ACTIVE BOOST"
        boost_color = (151, 171, 192)
    pygame.draw.circle(screen, (93, 66, 31), (650, 46), 16)
    pygame.draw.circle(screen, GOLD if coin_multiplier > 1 else (101, 116, 133), (650, 46), 12)
    draw_text_centered("x", 650, 38, OUTLINE, TINY)
    draw_text("COIN BOOST", 675, 20, (173, 195, 216), TINY)
    draw_text(boost_label, 675, 43, boost_color, SMALL)

    bolt_center = (847, 47)
    bolt = [
        (bolt_center[0] + 2, bolt_center[1] - 14),
        (bolt_center[0] - 8, bolt_center[1] + 1),
        (bolt_center[0] - 1, bolt_center[1] + 1),
        (bolt_center[0] - 4, bolt_center[1] + 14),
        (bolt_center[0] + 9, bolt_center[1] - 3),
        (bolt_center[0] + 2, bolt_center[1] - 3),
    ]
    pygame.draw.polygon(screen, GOLD if dash_cooldown <= 0 else (119, 131, 146), bolt)
    pygame.draw.polygon(screen, OUTLINE, bolt, 1)
    dash_color = GREEN if dash_cooldown <= 0 else (166, 177, 192)
    draw_text("DASH", 866, 20, (173, 195, 216), TINY)
    draw_text(
        "READY" if dash_cooldown <= 0 else "RECHARGING",
        866,
        43,
        dash_color,
        TINY
    )

def touch_action_held(action):
    return action in touch_holds.values()

def touch_button_at(position):
    for action, rect in touch_button_rects.items():
        if rect.collidepoint(position):
            return action
    return None

def draw_touch_controls():
    labels = {
        "move_left": "<",
        "move_right": ">",
        "drop_through": "DROP",
        "dash": "DASH",
        "jump": "JUMP",
        "pause": "II",
    }
    for action, rect in touch_button_rects.items():
        button_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
        pressed = touch_action_held(action)
        fill = (73, 132, 169, 190) if pressed else (10, 20, 36, 145)
        border = (182, 232, 247, 225) if pressed else (155, 190, 218, 180)
        pygame.draw.rect(
            button_surface,
            fill,
            button_surface.get_rect(),
            border_radius=18
        )
        pygame.draw.rect(
            button_surface,
            border,
            button_surface.get_rect(),
            2,
            border_radius=18
        )
        screen.blit(button_surface, rect.topleft)
        font = FONT if action in ("move_left", "move_right") else TINY
        draw_text_centered(
            labels[action],
            rect.centerx,
            rect.centery - font.get_height() // 2,
            WHITE,
            font
        )

# ==============================
# RESET
# ==============================

def reset_level():
    global velocity_x, velocity_y
    global game_over, level_complete, death_active
    global coin_multiplier, coin_multiplier_end
    global camera, checkpoint, checkpoint_y
    global jumps_used, dash_timer, dash_cooldown
    global invulnerable
    global platform_drop_timer

    player.x = 60
    player.y = 350

    velocity_x = 0
    velocity_y = 0

    camera = 0
    checkpoint = 60
    checkpoint_y = 350

    jumps_used = 0
    platform_drop_timer = 0
    dash_timer = 0
    dash_cooldown = 0

    invulnerable = 90

    game_over = False
    level_complete = False
    death_active = False
    coin_multiplier = 1
    coin_multiplier_end = 0

    if game_mode == "infinite":
        create_infinite_level()
    else:
        create_adventure_level()

def respawn():
    global velocity_y, velocity_x
    global jumps_used, game_over, death_active, death_until, lives
    global hits_taken_this_life
    global coins

    if death_active or game_over:
        return

    hits_taken_this_life += 1
    hits_per_life = DIFFICULTY_PROFILES[difficulty]["hits_per_life"]
    if hits_taken_this_life >= hits_per_life:
        lives -= 1
        hits_taken_this_life = 0

    velocity_x = 0
    velocity_y = 0

    jumps_used = 0
    coins = max(0, coins - 100)
    death_active = True
    death_until = pygame.time.get_ticks() + DEATH_SCREEN_DURATION_MS
    save_game()

# ==============================
# COLLISION
# ==============================

def handle_platforms():

    global velocity_y, grounded, jumps_used, platform_drop_timer

    old_bottom = player.bottom

    player.y += int(velocity_y)
    velocity_y += gravity

    grounded = False

    if platform_drop_timer > 0:
        platform_drop_timer -= 1
    else:
        for platform in platforms:

            if (
                player.colliderect(platform)
                and old_bottom <= platform.top + 5
                and velocity_y >= 0
            ):

                player.bottom = platform.top
                velocity_y = 0
                grounded = True
                jumps_used = 0

    if velocity_y > 15:
        velocity_y = 15

# ==============================
# COINS
# ==============================

def collect_coins():
    global coins, score, coin_multiplier, coin_multiplier_end

    if coin_multiplier > 1 and pygame.time.get_ticks() >= coin_multiplier_end:
        coin_multiplier = 1
        coin_multiplier_end = 0

    for boost in boosts_list:
        if boost["taken"]:
            continue

        dx = boost["x"] - player.centerx
        dy = boost["y"] - player.centery

        if math.hypot(dx, dy) < 32:
            boost["taken"] = True
            coin_multiplier = boost["multiplier"]
            coin_multiplier_end = pygame.time.get_ticks() + 30000
            break

    for coin in coins_list:

        if coin["taken"]:
            continue

        dx = coin["x"] - player.centerx
        dy = coin["y"] - player.centery

        distance = math.hypot(dx, dy)

        magnet_range = 25 + ability_level("magnet") * 30

        # Pull coins toward the player
        if 25 < distance < magnet_range:

            pull = min(5, ability_level("magnet") * 1.5)

            coin["x"] -= dx / distance * pull
            coin["y"] -= dy / distance * pull

        # Normal collection also works without upgrades
        if distance < 30:

            coin["taken"] = True
            coins += coin_multiplier

# ==============================
# ENEMIES
# ==============================

def update_enemies():
    global velocity_y, score
    global invulnerable

    for enemy in enemies:

        if not enemy["alive"]:
            continue

        rect = enemy["rect"]

        rect.x += enemy["speed"]

        if rect.left < enemy["left"]:
            rect.left = enemy["left"]
            enemy["speed"] = abs(enemy["speed"])

        if rect.right > enemy["right"]:
            rect.right = enemy["right"]
            enemy["speed"] = -abs(enemy["speed"])

        if enemy["type"] != "walker":
            enemy["shoot_cooldown"] -= 1
            dx = player.centerx - rect.centerx
            dy = player.centery - rect.centery
            distance = math.hypot(dx, dy)

            if enemy["shoot_cooldown"] <= 0 and 0 < distance < 850:
                aim_x = dx + random.uniform(-45, 45)
                aim_y = dy + random.uniform(-45, 45)
                aim_distance = max(1, math.hypot(aim_x, aim_y))
                projectile_speed = 6 if enemy["type"] == "archer" else 8
                projectiles.append({
                    "x": rect.centerx,
                    "y": rect.centery,
                    "vx": aim_x / aim_distance * projectile_speed,
                    "vy": aim_y / aim_distance * projectile_speed,
                    "type": enemy["type"],
                    "owner": enemy
                })
                if difficulty == "Easy":
                    enemy["shoot_cooldown"] = (
                        random.randint(140, 180)
                        if enemy["type"] == "archer"
                        else random.randint(95, 130)
                    )
                else:
                    enemy["shoot_cooldown"] = (
                        random.randint(80, 105)
                        if enemy["type"] == "archer"
                        else random.randint(55, 75)
                    )

        if player.colliderect(rect) and invulnerable <= 0:

            # Jump on enemy
            if velocity_y > 0 and player.bottom < rect.centery + 15:

                enemy["alive"] = False
                velocity_y = -10
                score += DIFFICULTY_PROFILES[difficulty]["enemy_score"]

            else:
                respawn()
                return

def update_hazards():
    if death_active:
        return

    if invulnerable <= 0:
        for obstacle in obstacles:
            if player.colliderect(obstacle["rect"]):
                respawn()
                return

    active_projectiles = []

    for projectile in projectiles:
        previous_x = projectile["x"]
        previous_y = projectile["y"]
        projectile["x"] += projectile["vx"]
        projectile["y"] += projectile["vy"]

        projectile_width = 34 if projectile["type"] == "laser" else 18
        projectile_height = 12 if projectile["type"] == "laser" else 8
        projectile_rect = pygame.Rect(
            int(min(previous_x, projectile["x"]) - projectile_width // 2),
            int(min(previous_y, projectile["y"]) - projectile_height // 2),
            projectile_width + abs(int(projectile["x"] - previous_x)),
            projectile_height + abs(int(projectile["y"] - previous_y))
        )

        if (
            projectile["x"] < 0
            or projectile["x"] > world_width + WIDTH
            or projectile["y"] < -30
            or projectile["y"] > HEIGHT + 30
        ):
            continue

        hit_player = projectile_rect.colliderect(player)
        hit_platform = any(
            projectile_rect.colliderect(platform)
            for platform in platforms
        )
        hit_obstacle = any(
            projectile_rect.colliderect(obstacle["rect"])
            for obstacle in obstacles
        )
        hit_enemy = any(
            enemy is not projectile["owner"]
            and enemy["alive"]
            and projectile_rect.colliderect(enemy["rect"])
            for enemy in enemies
        )
        hit_coin = any(
            not coin["taken"]
            and projectile_rect.colliderect(
                pygame.Rect(int(coin["x"]) - 11, int(coin["y"]) - 11, 22, 22)
            )
            for coin in coins_list
        )
        hit_boost = any(
            not boost["taken"]
            and projectile_rect.colliderect(
                pygame.Rect(int(boost["x"]) - 16, int(boost["y"]) - 16, 32, 32)
            )
            for boost in boosts_list
        )

        if hit_player and invulnerable <= 0:
            respawn()
            return

        if (
            hit_player
            or hit_platform
            or hit_obstacle
            or hit_enemy
            or hit_coin
            or hit_boost
        ):
            continue

        active_projectiles.append(projectile)

    projectiles[:] = active_projectiles

# ==============================
# MOVEMENT
# ==============================

def update_player(keys):

    global velocity_x, velocity_y
    global dash_timer, dash_cooldown
    global camera, checkpoint, checkpoint_y
    global invulnerable

    speed = 4 + ability_level("speed") * 0.7

    velocity_x = 0

    if (
        any(keys[key] for key in controls["move_left"])
        or touch_action_held("move_left")
    ):
        velocity_x = -speed

    if (
        any(keys[key] for key in controls["move_right"])
        or touch_action_held("move_right")
    ):
        velocity_x = speed

    # Dash
    if dash_timer > 0:

        velocity_x *= 2.3 * ABILITY_NERF
        dash_timer -= 1

    if dash_cooldown > 0:
        dash_cooldown -= 1

    # Horizontal movement
    player.x += int(velocity_x)
    player.x = max(0, player.x)

    # Vertical movement
    handle_platforms()

    # Fall
    if player.top > HEIGHT + 100:
        respawn()
        if death_active:
            return

    # Checkpoint
    if player.x > checkpoint + 300 and grounded:

        checkpoint = player.x
        checkpoint_y = player.y

    # Camera
    camera = max(
        0,
        player.centerx - WIDTH // 2
    )

    if invulnerable > 0:
        invulnerable -= 1

# ==============================
# MAIN LOOP
# ==============================

running = True

while running:

    frame_time_ms = clock.tick(FPS)

    if death_active and pygame.time.get_ticks() >= death_until:
        death_active = False
        if lives > 0:
            reset_level()
        else:
            game_over = True
            final_score = score
            save_game()

    keys = pygame.key.get_pressed()

    for event in pygame.event.get():

        if event.type == pygame.FINGERUP:
            touch_holds.pop(event.finger_id, None)
            continue

        if event.type == pygame.FINGERDOWN:
            touch_controls_visible = True
            pointer_pos = (
                max(0, min(WIDTH - 1, int(event.x * WIDTH))),
                max(0, min(HEIGHT - 1, int(event.y * HEIGHT)))
            )
            last_finger_mouse_time = pygame.time.get_ticks()

            if (
                game_state == "playing"
                and not paused
                and not game_over
                and not level_complete
                and not death_active
            ):
                action = touch_button_at(pointer_pos)
                if action in ("move_left", "move_right"):
                    touch_holds[event.finger_id] = action
                    continue
                if action is None:
                    continue
                event = pygame.event.Event(
                    pygame.KEYDOWN,
                    key=controls[action][0]
                )
            else:
                event = pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=pointer_pos
                )

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and getattr(event, "touch", False)
            and pygame.time.get_ticks() - last_finger_mouse_time < 250
        ):
            continue

        if event.type == pygame.MOUSEBUTTONUP:
            touch_holds.pop("mouse", None)

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if (
                touch_controls_visible
                and game_state == "playing"
                and not paused
                and not game_over
                and not level_complete
                and not death_active
            ):
                action = touch_button_at(event.pos)
                if action in ("move_left", "move_right"):
                    touch_holds["mouse"] = action
                    continue
                if action is None:
                    continue
                event = pygame.event.Event(
                    pygame.KEYDOWN,
                    key=controls[action][0]
                )
            elif game_state == "playing" and paused:
                if pause_resume_button.collidepoint(event.pos):
                    event = pygame.event.Event(
                        pygame.KEYDOWN,
                        key=controls["pause"][0]
                    )
                elif pause_menu_button.collidepoint(event.pos):
                    event = pygame.event.Event(
                        pygame.KEYDOWN,
                        key=controls["main_menu"][0]
                    )
            elif level_complete and game_mode == "adventure":
                if level_continue_button.collidepoint(event.pos):
                    event = pygame.event.Event(
                        pygame.KEYDOWN,
                        key=controls["next_level"][0]
                    )
            elif game_over:
                if game_over_retry_button.collidepoint(event.pos):
                    event = pygame.event.Event(
                        pygame.KEYDOWN,
                        key=controls["retry"][0]
                    )

        if event.type == pygame.QUIT:

            save_game()
            running = False

        if event.type == pygame.KEYDOWN:

            if game_state == "settings":
                if waiting_for_control is not None:
                    action, index = waiting_for_control
                    controls[action][index] = event.key
                    waiting_for_control = None
                    save_game()
                elif event.key == pygame.K_ESCAPE:
                    if settings_return_state == "paused":
                        game_state = "playing"
                        paused = True
                    else:
                        game_state = "menu"
                        paused = False
                continue

            if event.key in controls["pause"]:
                if game_state == "playing" and not death_active:
                    paused = not paused

            if event.key in controls["main_menu"] and game_state == "playing":
                game_state = "menu"
                paused = False
                game_over = False
                level_complete = False
                death_active = False
                lives = lives_for_current_difficulty()
                hits_taken_this_life = 0
                score = 0
                final_score = 0
                score_time_ms = 0
                save_game()

            if event.key in controls["jump"]:

                if game_state == "playing" and not paused and not game_over and not level_complete and not death_active:

                    if jumps_used < 1 + int(ability_level("double")):

                        velocity_y = -(
                            13 + ability_level("jump") * 1.5
                        )

                        jumps_used += 1

            if (
                event.key in controls["drop_through"]
                and game_state == "playing"
                and not paused
                and not game_over
                and not level_complete
                and not death_active
                and grounded
            ):
                platform_drop_timer = 12
                velocity_y = max(velocity_y, 2)
                grounded = False

            if event.key in controls["dash"]:

                if (
                    game_state == "playing"
                    and not paused
                    and not game_over
                    and not level_complete
                    and not death_active
                    and dash_cooldown <= 0
                ):

                    dash_timer = int(
                        (12 + ability_level("dash") * 3) * ABILITY_NERF
                    )
                    dash_cooldown = int(70 / ABILITY_NERF)

            if event.key in controls["retry"] and game_over:
                lives = lives_for_current_difficulty()
                hits_taken_this_life = 0
                score = 0
                final_score = 0
                score_time_ms = 0
                reset_level()
                save_game()

            if (
                event.key in controls["next_level"]
                and level_complete
                and game_mode == "adventure"
            ):
                level += 1
                coins += 25
                save_game()
                reset_level()

        if event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1:
                if game_state == "settings":
                    if settings_back_button.collidepoint(event.pos):
                        if settings_return_state == "paused":
                            game_state = "playing"
                            paused = True
                        else:
                            game_state = "menu"
                            paused = False
                        waiting_for_control = None
                    elif reset_controls_button.collidepoint(event.pos):
                        controls = {
                            name: bindings.copy()
                            for name, bindings in DEFAULT_CONTROLS.items()
                        }
                        waiting_for_control = None
                        save_game()
                    else:
                        clicked_binding = False
                        for rect, action, index in settings_buttons:
                            if rect.collidepoint(event.pos):
                                waiting_for_control = (action, index)
                                clicked_binding = True
                                break
                        if not clicked_binding:
                            for rect, quality in graphics_buttons:
                                if rect.collidepoint(event.pos):
                                    graphics_setting = quality
                                    waiting_for_control = None
                                    save_game()
                                    break

                elif game_state == "menu":
                    for rect, name in shop_buttons:
                        if rect.collidepoint(event.pos):
                            buy_upgrade(name)
                            break

                    difficulty_selected = False
                    for rect, selected_difficulty in difficulty_buttons:
                        if rect.collidepoint(event.pos):
                            difficulty = selected_difficulty
                            difficulty_selected = True
                            break

                    if not difficulty_selected:
                        for rect, mode_name in menu_buttons:
                            if rect.collidepoint(event.pos):
                                if mode_name == "settings":
                                    game_state = "settings"
                                    settings_return_state = "menu"
                                    waiting_for_control = None
                                else:
                                    game_mode = mode_name
                                    game_state = "playing"
                                    paused = False
                                    lives = lives_for_current_difficulty()
                                    hits_taken_this_life = 0
                                    score = 0
                                    final_score = 0
                                    score_time_ms = 0
                                    reset_level()
                                break

                elif game_state == "playing" and paused:
                    if pause_settings_button.collidepoint(event.pos):
                        game_state = "settings"
                        settings_return_state = "paused"
                        waiting_for_control = None

                elif not paused and not game_over:
                    pass

    # ==========================
    # UPDATE GAME
    # ==========================

    if (
        game_state == "playing"
        and not paused
        and not game_over
        and not level_complete
        and not death_active
    ):

        score_time_ms += frame_time_ms
        time_points, score_time_ms = divmod(score_time_ms, 1000)
        score += time_points

        update_player(keys)
        if not death_active:
            if game_mode == "infinite":
                ensure_world_ahead()
                remove_old_world()

            collect_coins()
            update_enemies()

            if not death_active:
                update_hazards()

            if (
                not death_active
                and game_mode == "adventure"
                and player.x >= world_width
            ):
                level_complete = True
                coins += 25
                save_game()

    # ==========================
    # DRAW GAME
    # ==========================

    if game_state == "menu":
        draw_menu()
    elif game_state == "settings":
        draw_settings()
    else:
        draw_background()
        draw_world()
        draw_hud()
        if (
            touch_controls_visible
            and not paused
            and not game_over
            and not level_complete
            and not death_active
        ):
            draw_touch_controls()

    if paused and game_state == "playing":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 8, 17, 190))
        screen.blit(overlay, (0, 0))
        draw_panel((250, 180, 500, 320), accent=CYAN, radius=18)
        draw_text_centered("PAUSED", WIDTH // 2, 211, GOLD, BIG)
        for rect, label in (
            (pause_resume_button, "RESUME"),
            (pause_menu_button, "MAIN MENU")
        ):
            hovered = rect.collidepoint(pygame.mouse.get_pos())
            draw_panel(
                rect,
                fill=PANEL_HOVER if hovered else PANEL_RAISED,
                accent=GOLD if hovered else CYAN,
                radius=9
            )
            draw_text_centered(
                label,
                rect.centerx,
                rect.y + 13,
                WHITE,
                SMALL
            )
        hovered = pause_settings_button.collidepoint(pygame.mouse.get_pos())
        draw_panel(
            pause_settings_button,
            fill=PANEL_HOVER if hovered else PANEL_RAISED,
            accent=GOLD if hovered else CYAN,
            radius=9
        )
        draw_text_centered(
            "SETTINGS",
            pause_settings_button.centerx,
            pause_settings_button.y + 13,
            WHITE,
            SMALL
        )

    if level_complete:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 8, 17, 190))
        screen.blit(overlay, (0, 0))
        draw_panel((240, 178, 520, 300), accent=GOLD, radius=18)
        draw_menu_icon("adventure", (500, 230))
        draw_text_centered("LEVEL COMPLETE!", WIDTH // 2, 265, GOLD, BIG)
        draw_coin_icon((405, 347), 12)
        draw_text("25 BONUS COINS", 430, 333, PALE_GOLD, FONT)
        draw_panel(
            level_continue_button,
            fill=PANEL_RAISED,
            accent=GOLD,
            radius=9
        )
        draw_text_centered(
            "NEXT LEVEL",
            level_continue_button.centerx,
            level_continue_button.y + 13,
            WHITE,
            SMALL
        )

    if death_active:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 3, 12, 195))
        screen.blit(overlay, (0, 0))
        draw_panel((270, 183, 460, 230), fill=(37, 24, 37), accent=RED, radius=18)
        draw_text_centered("YOU DIED", WIDTH // 2, 220, RED, BIG)
        pygame.draw.line(screen, (105, 55, 66), (350, 290), (650, 290), 1)
        death_message = (
            f"HIT {hits_taken_this_life} / "
            f"{DIFFICULTY_PROFILES[difficulty]['hits_per_life']} - LIFE SAFE"
            if difficulty == "Easy" and hits_taken_this_life
            else f"LIVES REMAINING  {lives} / {lives_for_current_difficulty()}"
        )
        draw_text_centered(
            death_message,
            WIDTH // 2,
            317,
            WHITE,
            FONT
        )

    if game_over:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((5, 5, 14, 205))
        screen.blit(overlay, (0, 0))
        draw_panel((260, 168, 480, 300), fill=(30, 25, 39), accent=RED, radius=18)
        draw_text_centered("GAME OVER", WIDTH // 2, 205, RED, BIG)
        pygame.draw.line(screen, (90, 62, 77), (350, 276), (650, 276), 1)
        draw_text_centered("FINAL SCORE", WIDTH // 2, 296, (177, 197, 216), TINY)
        draw_text_centered(
            f"{final_score:,}",
            WIDTH // 2,
            318,
            GOLD,
            BIG
        )
        draw_panel(
            game_over_retry_button,
            fill=PANEL_RAISED,
            accent=RED,
            radius=9
        )
        draw_text_centered(
            "RETRY",
            game_over_retry_button.centerx,
            game_over_retry_button.y + 13,
            WHITE,
            SMALL
        )

    pygame.display.flip()

# ==============================
# EXIT
# ==============================

save_game()
pygame.quit()
