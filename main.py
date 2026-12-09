import os
import random
import pygame
import math

pygame.init()
try:
    pygame.mixer.init()
    audio_ok = True
except pygame.error:
    audio_ok = False

VIRTUAL_W, VIRTUAL_H = 1920, 1080
canvas = pygame.Surface((VIRTUAL_W, VIRTUAL_H))


def get_windowed_init_size():
    try:
        sizes = pygame.display.get_desktop_sizes()
        if sizes:
            dw, dh = sizes[0]
            return max(960, int(dw * 0.92)), max(540, int(dh * 0.88))
    except Exception:
        pass
    return 1600, 900


win_w, win_h = get_windowed_init_size()
screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
pygame.display.set_caption("NTG")

icon = pygame.image.load('assets/icon.png')
pygame.display.set_icon(icon)

clock = pygame.time.Clock()
player = pygame.image.load('assets/sprite_list.png').convert_alpha()
frame_size = 32

scale_factor = 4

# блок 16x16, дверь 16x14, персонаж 5x11 это без масштабирования
base_block_w, base_block_h = 16, 16
base_door_w, base_door_h = 16, 14
base_char_w, base_char_h = 5, 11

tile_w = base_block_w * scale_factor
tile_h = base_block_h * scale_factor
door_w = base_door_w * scale_factor
door_h = base_door_h * scale_factor
hitbox_w = base_char_w * scale_factor
hitbox_h = base_char_h * scale_factor


def load_sound(filename, volume=0.6):
    if not audio_ok:
        return None
    path = os.path.join("sounds", filename)
    if not os.path.exists(path):
        return None
    snd = pygame.mixer.Sound(path)
    snd.set_volume(volume)
    return snd


def load_first_sound(filenames, volume=0.7):
    for name in filenames:
        snd = load_sound(name, volume)
        if snd is not None:
            return snd
    return None


def play_snd(snd):
    if audio_ok and snd is not None:
        snd.play()


snd_start = load_sound("start.wav", 0.6)
snd_step = load_sound("step.wav", 0.35)
snd_jump = load_sound("jump.wav", 0.6)
snd_trap = load_sound("trap.wav", 0.7)
snd_death = load_sound("death.wav", 0.7)
snd_end = load_sound("end.wav", 0.7)
snd_close = load_first_sound(["door_close.wav", "close.wav"], 0.7)

step_timer = 0.0
step_delay = 0.20

particle_color = (15, 15, 18)
death_particles = []
spawn_particles = []

spawn_anim = False
spawn_timer = 0.0
spawn_duration = 0.32

death_anim = False
death_timer = 0.0
death_duration = 0.42

paused = False
menu_open = False

# Анимация выхода и закрывания двери
exit_anim_active = False
exit_phase = "none"  # "shake" -> "closing" -> "done"
exit_phase_timer = 0.0
exit_phase_duration = 0.0
shake_offset_x = 0
shake_offset_y = 0
shake_magnitude = 6.0

# Цвета UI
COLOR_YELLOW = (252, 249, 101)  # #fcf965
COLOR_MAROON = (109, 17, 2)     # #6d1102
COLOR_SHADOW = (44, 7, 1)       # #2c0701
COLOR_PANEL_BG = (247, 178, 56)
COLOR_PANEL_BORDER = (168, 112, 22)

# Кастомный курсор: задаём желаемую высоту на холсте 1920x1080 (подкручивай cursor_target_h)
cursor_target_h = 28
cursor_img = None
cursor_hotspot = (0, 0)
cursor_path = os.path.join("assets", "cursor.png")
if os.path.exists(cursor_path):
    raw_cursor = pygame.image.load(cursor_path).convert_alpha()
    src_w, src_h = raw_cursor.get_size()
    if src_w > 0 and src_h > 0:
        ch = max(8, cursor_target_h)
        cw = max(8, int(round(src_w * (ch / src_h))))
        cursor_img = pygame.transform.scale(raw_cursor, (cw, ch))

pygame.mouse.set_visible(False)

cursor_idle_delay = 0.5
cursor_idle_timer = 0.0
last_raw_mouse_pos = pygame.mouse.get_pos()
cursor_visible = True


def load_button_sprite(filename, target_size):
    path = os.path.join("assets", filename)
    if not os.path.exists(path):
        return None
    raw = pygame.image.load(path).convert_alpha()
    if raw.get_width() <= 0 or raw.get_height() <= 0:
        return None
    return pygame.transform.scale(raw, (target_size, target_size))


def load_door_stage_sprite(filename):
    path = os.path.join("assets", filename)
    if not os.path.exists(path):
        return None
    raw = pygame.image.load(path).convert_alpha()
    if raw.get_width() <= 0 or raw.get_height() <= 0:
        return None
    return pygame.transform.scale(raw, (door_w, door_h))


top_bar_h = 120
top_btn_size = 84
btn_menu_img = load_button_sprite("menu.png", top_btn_size)
btn_restart_small_img = load_button_sprite("restart_small.png", top_btn_size)

menu_btn_size = 76
btn_exit_menu_img = load_button_sprite("exit.png", menu_btn_size)
btn_restart_menu_img = load_button_sprite("restart.png", menu_btn_size)
btn_resume_menu_img = load_button_sprite("resume.png", menu_btn_size)

top_menu_btn_rect = pygame.Rect(0, 0, top_btn_size, top_btn_size)
top_restart_btn_rect = pygame.Rect(0, 0, top_btn_size, top_btn_size)

menu_panel_rect = pygame.Rect(0, 0, 0, 0)
menu_exit_btn_rect = pygame.Rect(0, 0, menu_btn_size, menu_btn_size)
menu_restart_btn_rect = pygame.Rect(0, 0, menu_btn_size, menu_btn_size)
menu_resume_btn_rect = pygame.Rect(0, 0, menu_btn_size, menu_btn_size)

max_cols = player.get_width() // frame_size
max_rows = player.get_height() // frame_size
frame_count = min(9, max_cols * max_rows)

raw_frames = []
for idx in range(frame_count):
    if idx == 2:
        continue
    col = idx % max_cols
    row = idx // max_cols
    rect = pygame.Rect(col * frame_size, row * frame_size, frame_size, frame_size)
    raw_frames.append(player.subsurface(rect).copy())

sprite_w = frame_size * scale_factor
sprite_h = frame_size * scale_factor

frames = [pygame.transform.scale(f, (sprite_w, sprite_h)) for f in raw_frames]

jump_idx = 2
jump_frame = None
if jump_idx < max_cols * max_rows:
    col = jump_idx % max_cols
    row = jump_idx // max_cols
    rect = pygame.Rect(col * frame_size, row * frame_size, frame_size, frame_size)
    raw_jump = player.subsurface(rect).copy()
    jump_frame = pygame.transform.scale(raw_jump, (sprite_w, sprite_h))

raw_block = pygame.image.load("assets/block.png").convert_alpha()
block_img = pygame.transform.scale(raw_block, (tile_w, tile_h))

vy = 0.0
gravity = 3000.0
jump_speed = -700.0
on_ground = True

raw_door = pygame.image.load("assets/door.png").convert_alpha()
door_img = pygame.transform.scale(raw_door, (door_w, door_h))

raw_exit_door = pygame.image.load("assets/exit_door.png").convert_alpha()
exit_door_img = pygame.transform.scale(raw_exit_door, (door_w, door_h))

door_close_frames = [
    img for img in (
        load_door_stage_sprite("door1.png"),
        load_door_stage_sprite("door2.png"),
        load_door_stage_sprite("door3.png"),
        load_door_stage_sprite("door4.png"),
    ) if img is not None
]

door_rect = pygame.Rect(0, 0, door_w, door_h)
exit_door_rect = pygame.Rect(0, 0, door_w, door_h)

door_active = True
exit_door_active = False
current_exit_sprite = None
player_hidden = False

speed = 320.0
facing_left = False
anim_index = 0
anim_timer = 0.0
anim_delay = 0.04

# Карты уровней: '#' — блок, '.' — пустота, 'P' — старт, 'D' — дверь, 15x30 (ВxШ)
# 'T' — невидимый триггер, 'F' — блоки ловушки
levels = [
    [
        "##############################",
        "##############################",
        "##############################",
        "##############################",
        "##############################",
        "##...........T..............##",
        "##...........T..............##",
        "##...........T..............##",
        "##...........T..............##",
        "##.P.........T............D.##",
        "###############F##############",
        "###############F##############",
        "###############F##############",
        "###############F##############",
        "###############F##############",
    ],
]

current_level_idx = 0
level_block_rects = []
solid_rects = []
trigger_zones = []
trap_blocks = []
hitbox = pygame.Rect(0, 0, hitbox_w, hitbox_h)
hx = 0.0
hy = 0.0
map_bottom_y = 0
top_bar_rect = pygame.Rect(0, 0, 0, 0)
top_bar_color = (196, 142, 46)


def start_exit_sequence():
    global door_active, player_hidden, exit_door_active, current_exit_sprite
    global exit_anim_active, exit_phase, exit_phase_timer, exit_phase_duration

    if exit_anim_active:
        return

    door_active = False
    player_hidden = True
    exit_door_active = True
    current_exit_sprite = exit_door_img
    exit_anim_active = True
    exit_phase = "shake"
    exit_phase_timer = 0.0

    if snd_end is not None and snd_end.get_length() > 0:
        exit_phase_duration = min(snd_end.get_length(), 0.16)
    else:
        exit_phase_duration = 0.16

    play_snd(snd_end)


def update_exit_sequence(dt):
    global exit_anim_active, exit_phase, exit_phase_timer, exit_phase_duration
    global exit_door_active, current_exit_sprite, shake_offset_x, shake_offset_y

    if not exit_anim_active:
        shake_offset_x = 0
        shake_offset_y = 0
        return

    exit_phase_timer += dt

    if exit_phase == "shake":
        decay = max(0.0, 1.0 - exit_phase_timer / max(0.01, exit_phase_duration))
        amp = shake_magnitude * decay
        shake_offset_x = int(round(random.uniform(-amp, amp)))
        shake_offset_y = int(round(random.uniform(-amp, amp)))

        if exit_phase_timer >= exit_phase_duration:
            shake_offset_x = 0
            shake_offset_y = 0
            exit_phase_timer = 0.0

            if door_close_frames:
                exit_phase = "closing"
                if snd_close is not None and snd_close.get_length() > 0:
                    exit_phase_duration = min(snd_close.get_length(), 0.18)
                else:
                    exit_phase_duration = 0.18
                play_snd(snd_close)
            else:
                exit_phase = "done"
                exit_door_active = False
                current_exit_sprite = None
                exit_anim_active = False

    elif exit_phase == "closing":
        shake_offset_x = 0
        shake_offset_y = 0
        progress = min(0.9999, exit_phase_timer / max(0.01, exit_phase_duration))
        idx = int(progress * len(door_close_frames))
        current_exit_sprite = door_close_frames[idx]

        if exit_phase_timer >= exit_phase_duration:
            exit_phase = "done"
            exit_door_active = False
            current_exit_sprite = None
            exit_anim_active = False


def create_death_particles(x0, y0, count=12):
    particles = []
    for _ in range(count):
        size = random.choice([1, 2]) * scale_factor
        px = x0 + random.uniform(0, max(0, hitbox_w - size))
        py = y0 + random.uniform(0, max(0, hitbox_h - size))
        particles.append({
            "x": px,
            "y": py,
            "vx": random.uniform(-440.0, 440.0),
            "vy": random.uniform(-760.0, -220.0),
            "size": size,
            "landed": False,
        })
    return particles


def create_spawn_particles(target_x, target_y, count=11):
    particles = []
    for _ in range(count):
        size = random.choice([1, 2]) * scale_factor
        tx = target_x + random.uniform(0, max(0, hitbox_w - size))
        ty = target_y + random.uniform(0, max(0, hitbox_h - size))
        angle = random.uniform(0.0, math.tau)
        dist = random.uniform(35.0, 105.0)
        particles.append({
            "sx": tx + math.cos(angle) * dist,
            "sy": ty + math.sin(angle) * dist,
            "tx": tx,
            "ty": ty,
            "size": size,
        })
    return particles


def update_death_particles(dt):
    for p in death_particles:
        if p["landed"]:
            p["vx"] *= max(0.0, 1.0 - 10.0 * dt)
            p["x"] += p["vx"] * dt
            continue

        p["vy"] += gravity * 0.85 * dt
        p["x"] += p["vx"] * dt
        rect_x = pygame.Rect(int(round(p["x"])), int(round(p["y"])), p["size"], p["size"])
        for s_rect in solid_rects:
            if rect_x.colliderect(s_rect):
                if p["vx"] > 0:
                    rect_x.right = s_rect.left
                elif p["vx"] < 0:
                    rect_x.left = s_rect.right
                p["x"] = float(rect_x.x)
                p["vx"] *= -0.45

        p["y"] += p["vy"] * dt
        rect_y = pygame.Rect(int(round(p["x"])), int(round(p["y"])), p["size"], p["size"])
        for s_rect in solid_rects:
            if rect_y.colliderect(s_rect):
                if p["vy"] > 0:
                    rect_y.bottom = s_rect.top
                    p["y"] = float(rect_y.y)
                    if abs(p["vy"]) > 160.0:
                        p["vy"] = -p["vy"] * 0.35
                        p["vx"] *= 0.7
                    else:
                        p["vy"] = 0.0
                        p["landed"] = True
                elif p["vy"] < 0:
                    rect_y.top = s_rect.bottom
                    p["y"] = float(rect_y.y)
                    p["vy"] = 0.0


def draw_death_particles():
    for p in death_particles:
        pygame.draw.rect(
            canvas,
            particle_color,
            pygame.Rect(int(round(p["x"])), int(round(p["y"])), p["size"], p["size"]),
        )


def draw_spawn_particles(progress):
    eased = 1.0 - (1.0 - progress) ** 2
    for p in spawn_particles:
        cx = p["sx"] + (p["tx"] - p["sx"]) * eased
        cy = p["sy"] + (p["ty"] - p["sy"]) * eased
        pygame.draw.rect(
            canvas,
            particle_color,
            pygame.Rect(int(round(cx)), int(round(cy)), p["size"], p["size"]),
        )


def get_virtual_mouse_pos():
    mx, my = pygame.mouse.get_pos()
    sw, sh = screen.get_size()
    if sw <= 0 or sh <= 0:
        return 0, 0
    vx = mx * VIRTUAL_W / sw
    vy_pos = my * VIRTUAL_H / sh
    return int(round(vx)), int(round(vy_pos))


def draw_cursor():
    if not cursor_visible:
        return
    vx, vy_pos = get_virtual_mouse_pos()
    if cursor_img is not None:
        canvas.blit(cursor_img, (vx - cursor_hotspot[0], vy_pos - cursor_hotspot[1]))
    else:
        pygame.draw.polygon(
            canvas,
            COLOR_YELLOW,
            [(vx, vy_pos), (vx, vy_pos + 24), (vx + 17, vy_pos + 17)],
        )


def update_ui_rects():
    global top_menu_btn_rect, top_restart_btn_rect
    global menu_panel_rect, menu_exit_btn_rect, menu_restart_btn_rect, menu_resume_btn_rect

    # Одинаковый зазор сверху и снизу внутри верхней полосы
    v_pad = (top_bar_h - top_btn_size) // 2
    gap = 20

    top_menu_btn_rect = pygame.Rect(v_pad, v_pad, top_btn_size, top_btn_size)
    top_restart_btn_rect = pygame.Rect(v_pad + top_btn_size + gap, v_pad, top_btn_size, top_btn_size)

    # Уменьшенные кнопки меню по центру экрана: Выход -> Рестарт -> Продолжить
    panel_pad_x = 18
    panel_pad_y = 16
    panel_gap = 16
    panel_w = panel_pad_x * 2 + menu_btn_size * 3 + panel_gap * 2
    panel_h = panel_pad_y * 2 + menu_btn_size

    panel_x = (VIRTUAL_W - panel_w) // 2
    panel_y = (VIRTUAL_H - panel_h) // 2
    menu_panel_rect = pygame.Rect(panel_x, panel_y, panel_w, panel_h)

    btns_y = panel_y + panel_pad_y
    first_x = panel_x + panel_pad_x
    menu_exit_btn_rect = pygame.Rect(first_x, btns_y, menu_btn_size, menu_btn_size)
    menu_restart_btn_rect = pygame.Rect(first_x + menu_btn_size + panel_gap, btns_y, menu_btn_size, menu_btn_size)
    menu_resume_btn_rect = pygame.Rect(first_x + (menu_btn_size + panel_gap) * 2, btns_y, menu_btn_size, menu_btn_size)


def draw_button(rect, sprite, kind):
    if sprite is not None:
        canvas.blit(sprite, rect.topleft)
        return

    shadow_h = max(6, rect.height // 8)
    body_rect = pygame.Rect(rect.x, rect.y, rect.width, rect.height - shadow_h)
    shadow_rect = pygame.Rect(rect.x, rect.y + rect.height - shadow_h, rect.width, shadow_h)

    pygame.draw.rect(canvas, COLOR_MAROON, body_rect)
    pygame.draw.rect(canvas, COLOR_SHADOW, shadow_rect)

    cx, cy = body_rect.centerx, body_rect.centery
    s = rect.width

    if kind == "menu":
        bar_w = max(8, s // 2)
        bar_h = max(4, s // 10)
        step = max(8, s // 5)
        for offset in (-step, 0, step):
            pygame.draw.rect(canvas, COLOR_YELLOW, (cx - bar_w // 2, cy + offset - bar_h // 2, bar_w, bar_h))
    elif kind == "restart":
        r = max(12, s // 4)
        pygame.draw.arc(canvas, COLOR_YELLOW, (cx - r, cy - r, r * 2, r * 2), 0.3, math.tau - 0.3, max(4, s // 12))
    elif kind == "exit":
        box_w = max(14, s // 3)
        box_h = max(20, s // 2)
        pygame.draw.rect(canvas, COLOR_YELLOW, (cx - box_w // 4, cy - box_h // 2, box_w, box_h), max(3, s // 16))
        pygame.draw.line(canvas, COLOR_YELLOW, (cx - box_w // 2, cy), (cx + box_w // 3, cy), max(4, s // 14))
    elif kind == "resume":
        tri_w = max(14, s // 3)
        tri_h = max(18, s // 2)
        pts = [(cx - tri_w // 2, cy - tri_h // 2), (cx - tri_w // 2, cy + tri_h // 2), (cx + tri_w // 2, cy)]
        pygame.draw.polygon(canvas, COLOR_YELLOW, pts)


def draw_top_ui():
    draw_button(top_menu_btn_rect, btn_menu_img, "menu")
    draw_button(top_restart_btn_rect, btn_restart_small_img, "restart")


def draw_pause_menu():
    if not menu_open:
        return

    pygame.draw.rect(canvas, COLOR_PANEL_BG, menu_panel_rect)
    pygame.draw.rect(canvas, COLOR_PANEL_BORDER, menu_panel_rect, 4)

    draw_button(menu_exit_btn_rect, btn_exit_menu_img, "exit")
    draw_button(menu_restart_btn_rect, btn_restart_menu_img, "restart")
    draw_button(menu_resume_btn_rect, btn_resume_menu_img, "resume")


def start_death():
    global death_anim, death_timer, death_duration, death_particles, player_hidden
    if death_anim:
        return
    death_anim = True
    death_timer = 0.0
    death_duration = 0.42
    death_particles = create_death_particles(float(hitbox.x), float(hitbox.y), count=12)
    player_hidden = True
    play_snd(snd_death)


def load_level(level_idx):
    global level_block_rects, solid_rects, trigger_zones, trap_blocks
    global hx, hy, vy, on_ground, map_bottom_y
    global door_active, exit_door_active, current_exit_sprite, player_hidden
    global facing_left, anim_index, anim_timer, step_timer
    global spawn_anim, spawn_timer, spawn_duration, death_anim, death_timer, death_particles, spawn_particles
    global exit_anim_active, exit_phase, exit_phase_timer, exit_phase_duration, shake_offset_x, shake_offset_y
    global top_bar_rect, top_bar_color, top_bar_h, paused, menu_open

    paused = False
    menu_open = False
    exit_anim_active = False
    exit_phase = "none"
    exit_phase_timer = 0.0
    exit_phase_duration = 0.0
    shake_offset_x = 0
    shake_offset_y = 0
    current_exit_sprite = None

    grid = levels[level_idx % len(levels)]
    map_rows = len(grid)
    map_cols = max(len(row) for row in grid)

    top_bar_h = 120
    top_bar_rect = pygame.Rect(0, 0, VIRTUAL_W, top_bar_h)
    top_bar_color = (196, 142, 46)
    update_ui_rects()

    start_x = (VIRTUAL_W - map_cols * tile_w) // 2
    start_y = VIRTUAL_H - map_rows * tile_h
    map_bottom_y = start_y + map_rows * tile_h

    level_block_rects = []
    trigger_zones = []
    raw_triggers = []
    raw_traps = []
    spawn_pos = None
    door_pos = None

    for r_idx, row_str in enumerate(grid):
        for c_idx, ch in enumerate(row_str):
            x = start_x + c_idx * tile_w
            y = start_y + r_idx * tile_h
            if ch == "#":
                level_block_rects.append(pygame.Rect(x, y, tile_w, tile_h))
            elif ch == "P":
                spawn_pos = (x + tile_w // 2, y + tile_h)
            elif ch == "D":
                door_pos = (x + tile_w // 2, y + tile_h)
            elif ch == "T":
                t_rect = pygame.Rect(x, y, tile_w, tile_h)
                raw_triggers.append((r_idx, c_idx, t_rect))
            elif ch == "F":
                f_rect = pygame.Rect(x, y, tile_w, tile_h)
                raw_traps.append((r_idx, c_idx, f_rect))

    trap_blocks = []
    for fr, fc, f_rect in raw_traps:
        trap_blocks.append({
            "rect": f_rect,
            "fy": float(f_rect.y),
            "vy": 1000.0,
            "col": fc,
            "row": fr,
            "falling": False,
            "gone": False,
        })

    trigger_zones = []
    for tr, tc, trect in raw_triggers:
        target_traps = []
        if trap_blocks:
            best_col = min(tb["col"] for tb in trap_blocks)
            best_score = 999999
            for tb in trap_blocks:
                col_diff = tb["col"] - tc
                dir_penalty = 0 if col_diff >= 0 else 50
                score = abs(col_diff) + abs(tb["row"] - tr) + dir_penalty
                if score < best_score:
                    best_score = score
                    best_col = tb["col"]
            target_traps = [tb for tb in trap_blocks if tb["col"] == best_col]

        trigger_zones.append({
            "rect": trect,
            "triggered": False,
            "traps": target_traps,
        })

    solid_rects = (
        list(level_block_rects)
        + [tb["rect"] for tb in trap_blocks if not tb["falling"] and not tb["gone"]]
    )

    if spawn_pos is not None:
        hitbox.centerx = spawn_pos[0]
        hitbox.bottom = spawn_pos[1]
    else:
        hitbox.x = start_x + tile_w * 3
        hitbox.bottom = map_bottom_y

    hx = float(hitbox.x)
    hy = float(hitbox.y)
    vy = 0.0
    on_ground = True

    if door_pos is not None:
        door_rect.centerx = door_pos[0]
        door_rect.bottom = door_pos[1]
    else:
        door_rect.x = start_x + tile_w * 24
        door_rect.bottom = map_bottom_y

    exit_door_rect.topleft = door_rect.topleft
    exit_door_rect.size = door_rect.size

    door_active = True
    exit_door_active = False
    facing_left = False
    anim_index = 0
    anim_timer = 0.0
    step_timer = 0.0

    death_anim = False
    death_timer = 0.0
    death_particles = []

    spawn_anim = True
    spawn_timer = 0.0
    if snd_start is not None and snd_start.get_length() > 0:
        spawn_duration = max(0.18, snd_start.get_length() * 0.75)
    else:
        spawn_duration = 0.32
    spawn_particles = create_spawn_particles(float(hitbox.x), float(hitbox.y), count=11)
    player_hidden = True
    play_snd(snd_start)


def present_canvas():
    sw, sh = screen.get_size()
    screen.fill((247, 198, 79))
    ox = int(round(shake_offset_x * sw / VIRTUAL_W))
    oy = int(round(shake_offset_y * sh / VIRTUAL_H))
    if (sw, sh) == (VIRTUAL_W, VIRTUAL_H):
        screen.blit(canvas, (ox, oy))
    else:
        scaled = pygame.transform.scale(canvas, (sw, sh))
        screen.blit(scaled, (ox, oy))


load_level(current_level_idx)

running = True
while running:
    dt = clock.tick(60) / 1000.0

    raw_mouse_pos = pygame.mouse.get_pos()
    if raw_mouse_pos != last_raw_mouse_pos:
        last_raw_mouse_pos = raw_mouse_pos
        cursor_idle_timer = 0.0
        cursor_visible = True
    else:
        cursor_idle_timer += dt
        if cursor_idle_timer >= cursor_idle_delay:
            cursor_visible = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.VIDEORESIZE:
            new_w = max(640, event.w)
            new_h = max(480, event.h)
            screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            cursor_idle_timer = 0.0
            cursor_visible = True
            if event.button == 1:
                vx, vy_pos = get_virtual_mouse_pos()
                click_pt = (vx, vy_pos)
                if top_menu_btn_rect.collidepoint(click_pt):
                    menu_open = not menu_open
                    paused = menu_open
                elif top_restart_btn_rect.collidepoint(click_pt):
                    load_level(current_level_idx)
                elif menu_open:
                    if menu_exit_btn_rect.collidepoint(click_pt):
                        running = False
                    elif menu_restart_btn_rect.collidepoint(click_pt):
                        load_level(current_level_idx)
                    elif menu_resume_btn_rect.collidepoint(click_pt):
                        menu_open = False
                        paused = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                menu_open = not menu_open
                paused = menu_open
            elif event.key == pygame.K_r:
                load_level(current_level_idx)

    if not paused:
        update_exit_sequence(dt)

        if death_anim:
            death_timer += dt
            update_death_particles(dt)
            if death_timer >= death_duration:
                load_level(current_level_idx)
                continue

        if spawn_anim:
            spawn_timer += dt
            if spawn_timer >= spawn_duration:
                spawn_anim = False
                player_hidden = False

        if step_timer > 0.0:
            step_timer = max(0.0, step_timer - dt)

        keys = pygame.key.get_pressed()
        move_dir = 0
        if not player_hidden and not death_anim and not spawn_anim and not exit_anim_active:
            if keys[pygame.K_a]:
                move_dir -= 1
            if keys[pygame.K_d]:
                move_dir += 1
            if (keys[pygame.K_SPACE] or keys[pygame.K_w]) and on_ground:
                vy = jump_speed
                on_ground = False
                play_snd(snd_jump)

        if not death_anim:
            if move_dir != 0:
                facing_left = move_dir < 0
                if not player_hidden and not spawn_anim and not exit_anim_active and on_ground and step_timer <= 0.0:
                    play_snd(snd_step)
                    step_timer = step_delay

            hx += move_dir * speed * dt
            hitbox.x = int(round(hx))
            for rect in solid_rects:
                if hitbox.colliderect(rect):
                    if move_dir > 0:
                        hitbox.right = rect.left
                    elif move_dir < 0:
                        hitbox.left = rect.right
                    hx = float(hitbox.x)
            vy += gravity * dt
            hy += vy * dt
            hitbox.y = int(round(hy))
            on_ground = False
            for rect in solid_rects:
                if hitbox.colliderect(rect):
                    if vy > 0:
                        hitbox.bottom = rect.top
                        vy = 0.0
                        on_ground = True
                    elif vy < 0:
                        hitbox.top = rect.bottom
                        vy = 0.0
                    hy = float(hitbox.y)

            # Активация невидимых триггеров 'T': звук ловушки играет один раз на группу ловушек
            triggered_now = False
            for tz in trigger_zones:
                if not tz["triggered"] and hitbox.colliderect(tz["rect"]):
                    tz["triggered"] = True
                    for tb in tz["traps"]:
                        if not tb["falling"] and not tb["gone"]:
                            tb["falling"] = True
                            triggered_now = True
                            if tb["rect"] in solid_rects:
                                solid_rects.remove(tb["rect"])
                    for other_tz in trigger_zones:
                        if other_tz is not tz and any(t in tz["traps"] for t in other_tz["traps"]):
                            other_tz["triggered"] = True

            if triggered_now:
                play_snd(snd_trap)

            trap_accel = 2000.0
            max_trap_speed = 2000.0
            bottom_hide_y = max(map_bottom_y, VIRTUAL_H)

            for tb in trap_blocks:
                if tb["falling"] and not tb["gone"]:
                    tb["vy"] = min(max_trap_speed, tb["vy"] + trap_accel * dt)
                    tb["fy"] += tb["vy"] * dt
                    tb["rect"].y = int(round(tb["fy"]))
                    if tb["rect"].top >= bottom_hide_y:
                        tb["gone"] = True

            if not player_hidden and (hitbox.top > map_bottom_y or hitbox.top > VIRTUAL_H):
                start_death()

            if door_active and hitbox.colliderect(door_rect):
                start_exit_sequence()

        if not on_ground and jump_frame is not None:
            current_frame = jump_frame
        elif move_dir != 0:
            anim_timer += dt
            if anim_timer >= anim_delay:
                anim_timer -= anim_delay
                anim_index = (anim_index + 1) % len(frames)
            current_frame = frames[anim_index]
        else:
            anim_index = 0
            anim_timer = 0.0
            current_frame = frames[0]

        if facing_left:
            current_frame = pygame.transform.flip(current_frame, True, False)

    canvas.fill((247, 198, 79))
    if top_bar_rect.height > 0:
        pygame.draw.rect(canvas, top_bar_color, top_bar_rect)

    for rect in level_block_rects:
        canvas.blit(block_img, rect.topleft)

    for tb in trap_blocks:
        if not tb["gone"]:
            canvas.blit(block_img, tb["rect"].topleft)

    if door_active:
        canvas.blit(door_img, door_rect.topleft)

    if exit_door_active and current_exit_sprite is not None:
        canvas.blit(current_exit_sprite, exit_door_rect.topleft)

    if spawn_anim:
        p = min(1.0, spawn_timer / max(0.01, spawn_duration))
        draw_spawn_particles(p)
    elif death_anim:
        draw_death_particles()
    elif not player_hidden:
        foot_pad_y = int(round(sprite_h * 0.34))
        draw_x = hitbox.centerx - sprite_w // 2
        draw_y = hitbox.bottom - sprite_h + foot_pad_y
        canvas.blit(current_frame, (draw_x, draw_y))

        # хитбокс
        # pygame.draw.rect(canvas, (220, 40, 40), hitbox, 2)

    draw_top_ui()
    draw_pause_menu()
    draw_cursor()
    present_canvas()
    pygame.display.update()