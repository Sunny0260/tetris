import pygame
from copy import deepcopy
from random import choice, randrange
import os
import sys

pygame.init()
pygame.mixer.init()

# -------------------- PATH HELPERS --------------------
def get_base_path_for_reading():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.dirname(os.path.abspath(__file__))

def get_app_dir_for_writing():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_READ = get_base_path_for_reading()
APP_DIR = get_app_dir_for_writing()

def resource_path(relative_path):
    return os.path.join(BASE_READ, relative_path)

def data_path(relative_path):
    return os.path.join(APP_DIR, relative_path)

# -------------------- ЗВУКИ --------------------
def load_sound_safe(rel_path):
    path = resource_path(rel_path)
    if os.path.exists(path):
        try:
            return pygame.mixer.Sound(path)
        except Exception as e:
            print(f"Can't load sound {path}: {e}")
    return None

sound_drop = load_sound_safe("sounds/drop.wav")
sound_line = load_sound_safe("sounds/line.wav")

# -------------------- ПАРАМЕТРЫ --------------------
W, H = 10, 20
TILE = 35
GAME_RES = W * TILE, H * TILE
RES = 600, 760
FPS = 60

GAME_OFFSET_X = 30
GAME_OFFSET_Y = 10

GAME_RECT = pygame.Rect(
    GAME_OFFSET_X,
    GAME_OFFSET_Y,
    GAME_RES[0],
    GAME_RES[1]
)

sc = pygame.display.set_mode(RES)
pygame.display.set_caption("Tetris")
game_sc = pygame.Surface(GAME_RES)
clock = pygame.time.Clock()

font = pygame.font.SysFont("Arial", 30, bold=True)
font_big = pygame.font.SysFont("Arial", 50, bold=True)

grid = [pygame.Rect(x * TILE, y * TILE, TILE, TILE) for x in range(W) for y in range(H)]

figures_pos = [
    [(-1, 0), (-2, 0), (0, 0), (1, 0)],
    [(0, -1), (-1, -1), (-1, 0), (0, 0)],
    [(-1, 0), (-1, 1), (0, 0), (0, -1)],
    [(0, 0), (-1, 0), (0, 1), (-1, -1)],
    [(0, 0), (0, -1), (0, 1), (-1, -1)],
    [(0, 0), (0, -1), (0, 1), (1, -1)],
    [(0, 0), (0, -1), (0, 1), (-1, 0)]
]

figures = [[pygame.Rect(x + W // 2, y + 1, 1, 1) for x, y in fig] for fig in figures_pos]
figure_rect = pygame.Rect(0, 0, TILE - 2, TILE - 2)
field = [[0 for _ in range(W)] for _ in range(H)]

get_color = lambda: (randrange(30, 256), randrange(30, 256), randrange(30, 256))

figure = deepcopy(choice(figures))
next_figure = deepcopy(choice(figures))
color = get_color()
next_color = get_color()

anim_count = 0
anim_speed = 30
base_anim_limit = 1200

score = 0
lines = 0
level = 1
scores = {0: 0, 1: 100, 2: 300, 3: 700, 4: 1500}
paused = False
dx = 0
rotate = False
fast_drop = False

# -------------------- РЕКОРД --------------------
def load_record():
    rec_path = data_path("record.txt")
    if not os.path.exists(rec_path):
        with open(rec_path, "w") as f:
            f.write("0")
    with open(rec_path, "r") as f:
        return int(f.read())

def save_record(score):
    rec_path = data_path("record.txt")
    rec = max(load_record(), score)
    with open(rec_path, "w") as f:
        f.write(str(rec))

record = load_record()

# -------------------- ПРОВЕРКА СТОЛКНОВЕНИЙ --------------------
def check_borders():
    for i in range(4):
        if figure[i].x < 0 or figure[i].x >= W:
            return False
        if figure[i].y >= H:
            return False
        if field[figure[i].y][figure[i].x]:
            return False
    return True

# -------------------- СБРОС ИГРЫ --------------------
def reset_game():
    global field, score, lines, level, anim_count
    global figure, next_figure, color, next_color, fast_drop, state

    field[:] = [[0 for _ in range(W)] for _ in range(H)]
    score = 0
    lines = 0
    level = 1
    anim_count = 0
    fast_drop = False

    figure = deepcopy(choice(figures))
    next_figure = deepcopy(choice(figures))
    color = get_color()
    next_color = get_color()
    state = "playing"

# -------------------- СОСТОЯНИЕ --------------------
state = "playing"
button_rect = pygame.Rect(0, 0, 240, 70)

# ===================== ИГРОВОЙ ЦИКЛ =====================
while True:
    sc.fill((15, 15, 25))
    game_sc.fill((25, 25, 25))
    dx = 0
    rotate = False

    # ---------- СОБЫТИЯ ----------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            save_record(score)
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                paused = not paused
            if event.key == pygame.K_r:
                reset_game()

            if state == "playing" and not paused:
                if event.key == pygame.K_LEFT:
                    dx = -1
                elif event.key == pygame.K_RIGHT:
                    dx = 1
                elif event.key == pygame.K_UP:
                    rotate = True
                elif event.key == pygame.K_DOWN:
                    fast_drop = True

        if event.type == pygame.KEYUP:
            if event.key == pygame.K_DOWN:
                fast_drop = False

        if state == "game_over" and event.type == pygame.MOUSEBUTTONDOWN:
            if button_rect.collidepoint(event.pos):
                reset_game()

    if paused:
        sc.blit(font_big.render("PAUSE", True, (255, 255, 255)), (220, 300))
        pygame.display.update()
        clock.tick(FPS)
        continue

    if state == "playing":
        # движение
        old = deepcopy(figure)
        for i in range(4):
            figure[i].x += dx
            if not check_borders():
                figure = old
                break

        # поворот
        if rotate:
            center = figure[0]
            old = deepcopy(figure)
            for i in range(4):
                x = figure[i].y - center.y
                y = figure[i].x - center.x
                figure[i].x = center.x - x
                figure[i].y = center.y + y
                if not check_borders():
                    figure = old
                    break

        # падение
        anim_count += anim_speed
        limit = 50 if fast_drop else max(100, base_anim_limit - level * 80)

        if anim_count > limit:
            anim_count = 0
            old = deepcopy(figure)
            for i in range(4):
                figure[i].y += 1
                if not check_borders():
                    for j in range(4):
                        field[old[j].y][old[j].x] = color
                    if sound_drop:
                        sound_drop.play()
                    figure = next_figure
                    color = next_color
                    next_figure = deepcopy(choice(figures))
                    next_color = get_color()
                    break

        # game over
        for i in range(4):
            if field[figure[i].y][figure[i].x]:
                save_record(score)
                state = "game_over"

        # линии
        line = H - 1
        cleared = 0
        for row in range(H - 1, -1, -1):
            count = sum(1 for x in field[row] if x)
            field[line] = field[row][:]
            if count < W:
                line -= 1
            else:
                cleared += 1

        if cleared:
            score += scores[cleared]
            lines += cleared
            if sound_line:
                sound_line.play()

        level = lines // 10 + 1

    # ---------- РИСОВАНИЕ ----------
    for r in grid:
        pygame.draw.rect(game_sc, (50, 50, 50), r, 1)

    if state == "playing":
        for i in range(4):
            figure_rect.x = figure[i].x * TILE
            figure_rect.y = figure[i].y * TILE
            pygame.draw.rect(game_sc, color, figure_rect)

    for y in range(H):
        for x in range(W):
            if field[y][x]:
                figure_rect.x = x * TILE
                figure_rect.y = y * TILE
                pygame.draw.rect(game_sc, field[y][x], figure_rect)

    sc.blit(game_sc, GAME_RECT.topleft)

    # ---------- GAME OVER ----------
    if state == "game_over":
        overlay = pygame.Surface(GAME_RES, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        sc.blit(overlay, GAME_RECT.topleft)

        text = font_big.render("GAME OVER", True, (255, 80, 80))
        text_rect = text.get_rect(center=(GAME_RECT.centerx, GAME_RECT.centery - 40))
        sc.blit(text, text_rect)

        button_rect.center = (GAME_RECT.centerx, GAME_RECT.centery + 40)
        pygame.draw.rect(sc, (80, 90, 220), button_rect, border_radius=10)
        pygame.draw.rect(sc, (255, 255, 255), button_rect, 3, border_radius=10)

        btn_text = font.render("New Game", True, (255, 255, 255))
        sc.blit(btn_text, btn_text.get_rect(center=button_rect.center))

    # ---------- ПАНЕЛЬ ----------
    pygame.draw.rect(sc, (10, 10, 18), (380, 0, 220, 700))
    sc.blit(font_big.render("TETRIS", True, (255, 200, 0)), (400, 30))
    sc.blit(font.render(f"Score: {score}", True, (255, 255, 255)), (400, 120))
    record = max(record, score)
    sc.blit(font.render(f"Record: {record}", True, (100, 255, 100)), (400, 160))
    sc.blit(font.render(f"Level: {level}", True, (200, 150, 255)), (400, 200))

    pygame.display.update()
    clock.tick(FPS)
