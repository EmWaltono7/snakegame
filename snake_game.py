import pygame
import sys
import random
import time
import math
import os

pygame.init()

# Config
CELL_SIZE = 30
GRID_SIZE = 20
WINDOW_SIZE = CELL_SIZE * GRID_SIZE
FPS = 60

# Colors
BG_TOP = (12, 18, 30)
BG_BOTTOM = (18, 36, 50)
WHITE = (230, 230, 230)
GREEN = (80, 220, 120)
RED = (255, 90, 90)
DARK_GREEN = (30, 140, 70)
GRAY = (140, 140, 140)

# Food color palette cycles every N eaten
FOOD_COLORS = [
    (255, 120, 120),  # pinkish red
    (120, 200, 255),  # light blue
    (255, 200, 80),   # amber
    (200, 120, 255),  # purple
]
FOOD_CHANGE_EVERY = 10


class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
        pygame.display.set_caption("Snake")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.big_font = pygame.font.Font(None, 64)
        self.game_state = "menu"
        self.highscore = self.load_highscore()
        self.background = self._create_background()
        self.reset()

    def _create_background(self):
        surf = pygame.Surface((WINDOW_SIZE, WINDOW_SIZE))
        for y in range(WINDOW_SIZE):
            t = y / (WINDOW_SIZE - 1)
            r = int(BG_TOP[0] * (1 - t) + BG_BOTTOM[0] * t)
            g = int(BG_TOP[1] * (1 - t) + BG_BOTTOM[1] * t)
            b = int(BG_TOP[2] * (1 - t) + BG_BOTTOM[2] * t)
            pygame.draw.line(surf, (r, g, b), (0, y), (WINDOW_SIZE, y))
        grid = pygame.Surface((WINDOW_SIZE, WINDOW_SIZE), pygame.SRCALPHA)
        for i in range(GRID_SIZE + 1):
            x = i * CELL_SIZE
            y = i * CELL_SIZE
            pygame.draw.line(grid, (255, 255, 255, 8), (x, 0), (x, WINDOW_SIZE))
            pygame.draw.line(grid, (255, 255, 255, 8), (0, y), (WINDOW_SIZE, y))
        surf.blit(grid, (0, 0))
        return surf

    def reset(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (0, 0)
        self.next_direction = (0, 0)
        self.food = self._place_food()
        self.score = 0
        self.game_speed = 0.18
        self.last_move_time = time.time()
        self.started = False
        self.paused = False
        self.particles = []
        self.exploding = False
        self.last_frame_time = time.time()
        center = lambda p: (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)
        self.render_start = [center(self.snake[0])]
        self.render_target = [center(self.snake[0])]
        self.move_progress = 1.0

    def _place_food(self):
        while True:
            c = (random.randrange(GRID_SIZE), random.randrange(GRID_SIZE))
            if c not in self.snake:
                return c

    def handle_input(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return False
            if ev.type == pygame.KEYDOWN:
                if self.game_state == "menu" and ev.key == pygame.K_SPACE:
                    self.game_state = "playing"
                    self.reset()
                    return True
                if self.game_state == "game_over" and ev.key == pygame.K_SPACE:
                    self.game_state = "playing"
                    self.reset()
                    return True
                if self.game_state == "playing":
                    if ev.key == pygame.K_p:
                        self.paused = not self.paused
                        return True
                    if ev.key == pygame.K_UP and self.direction != (0, 1):
                        self.next_direction = (0, -1); self.started = True
                    if ev.key == pygame.K_DOWN and self.direction != (0, -1):
                        self.next_direction = (0, 1); self.started = True
                    if ev.key == pygame.K_LEFT and self.direction != (1, 0):
                        self.next_direction = (-1, 0); self.started = True
                    if ev.key == pygame.K_RIGHT and self.direction != (-1, 0):
                        self.next_direction = (1, 0); self.started = True
        return True

    def _lerp(self, a, b, t):
        return a + (b - a) * t

    def update(self):
        now = time.time()
        dt = now - self.last_frame_time
        self.last_frame_time = now

        if self.exploding:
            self._update_particles(dt)
            return

        if self.game_state != "playing":
            return
        if self.paused:
            return

        if self.move_progress < 1.0:
            self.move_progress += dt / max(1e-6, self.game_speed)
            if self.move_progress > 1.0:
                self.move_progress = 1.0

        if not self.started:
            return

        if now - self.last_move_time < self.game_speed:
            return

        self.last_move_time = now
        if self.next_direction != (0, 0):
            self.direction = self.next_direction
        if self.direction == (0, 0):
            return

        hx, hy = self.snake[0]
        new_head = (hx + self.direction[0], hy + self.direction[1])

        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self._explode(new_head)
            return
        if new_head in self.snake:
            self._explode(new_head)
            return

        old = list(self.render_target)
        self.snake.insert(0, new_head)
        grew = False
        if new_head == self.food:
            self.score += 1
            self.food = self._place_food()
            self.game_speed = max(0.06, self.game_speed * 0.95)
            grew = True
            if self.score > self.highscore:
                self.highscore = self.score
                self.save_highscore()
        if not grew:
            self.snake.pop()

        center = lambda p: (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)
        new_targets = [center(p) for p in self.snake]
        if len(old) < len(new_targets):
            old = old + [old[-1]] * (len(new_targets) - len(old))
        if len(old) > len(new_targets):
            old = old[: len(new_targets)]
        self.render_start = old
        self.render_target = new_targets
        self.move_progress = 0.0

    def _explode(self, hit):
        pts = []
        pts.append((hit[0] * CELL_SIZE + CELL_SIZE / 2, hit[1] * CELL_SIZE + CELL_SIZE / 2))
        for x, y in self.snake:
            pts.append((x * CELL_SIZE + CELL_SIZE / 2, y * CELL_SIZE + CELL_SIZE / 2))
        self.particles = []
        for cx, cy in pts:
            for _ in range(10):
                ang = random.uniform(0, 2 * math.pi)
                sp = random.uniform(80, 320)
                vx = math.cos(ang) * sp
                vy = math.sin(ang) * sp
                life = random.uniform(0.6, 1.2)
                col = (int(RED[0] * random.uniform(0.6, 1.0)), int(RED[1] * random.uniform(0.6, 1.0)), int(RED[2] * random.uniform(0.6, 1.0)))
                self.particles.append({'pos': [cx, cy], 'vel': [vx, vy], 'life': life, 'maxlife': life, 'color': col})
        self.snake = []
        self.exploding = True
        self.game_state = 'dying'

    def _update_particles(self, dt):
        g = 600.0
        for p in list(self.particles):
            p['vel'][1] += g * dt
            p['pos'][0] += p['vel'][0] * dt
            p['pos'][1] += p['vel'][1] * dt
            p['life'] -= dt
            if p['life'] <= 0:
                try:
                    self.particles.remove(p)
                except ValueError:
                    pass
        if not self.particles:
            self.exploding = False
            self.game_state = 'game_over'

    def _draw_food(self):
        if not self.food:
            return
        fx, fy = self.food
        cx = fx * CELL_SIZE + CELL_SIZE / 2
        cy = fy * CELL_SIZE + CELL_SIZE / 2
        palette = FOOD_COLORS
        idx = (self.score // FOOD_CHANGE_EVERY) % len(palette)
        base = palette[idx]
        for i, a in enumerate([50, 120, 200]):
            s = pygame.Surface((CELL_SIZE * 1.6, CELL_SIZE * 1.6), pygame.SRCALPHA)
            r = int(CELL_SIZE * (0.7 - i * 0.18))
            glow = (base[0], base[1], base[2], a)
            pygame.draw.circle(s, glow, (s.get_width() // 2, s.get_height() // 2), r)
            self.screen.blit(s, (cx - s.get_width() // 2, cy - s.get_height() // 2))
        pygame.draw.circle(self.screen, base, (int(cx), int(cy)), int(CELL_SIZE * 0.34))

    def draw(self):
        if self.game_state == 'menu':
            self.screen.fill(BG_TOP)
            self.draw_text_centered('SNAKE', WINDOW_SIZE // 3, GREEN, big=True)
            self.draw_text_centered('Press SPACE to start', WINDOW_SIZE // 2, WHITE)
            pygame.display.flip()
            return
        self.screen.blit(self.background, (0, 0))
        if not self.exploding and hasattr(self, 'render_target'):
            positions = []
            for i in range(len(self.render_target)):
                if self.move_progress >= 1.0:
                    px, py = self.render_target[i]
                else:
                    sx, sy = self.render_start[i]
                    tx, ty = self.render_target[i]
                    t = self.move_progress
                    t = t * t * (3 - 2 * t)
                    px = self._lerp(sx, tx, t)
                    py = self._lerp(sy, ty, t)
                positions.append((int(px), int(py)))
            for idx, (px, py) in enumerate(positions):
                rect = pygame.Rect(0, 0, CELL_SIZE - 6, CELL_SIZE - 6)
                rect.center = (px, py)
                pygame.draw.rect(self.screen, GREEN if idx == 0 else DARK_GREEN, rect, border_radius=8)
        if self.exploding:
            for p in self.particles:
                lf = max(0, p['life'] / p['maxlife'])
                col = tuple(int(c * lf) for c in p['color'])
                pygame.draw.circle(self.screen, col, (int(p['pos'][0]), int(p['pos'][1])), max(1, int(6 * lf)))
        self._draw_food()
        score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_surf, (8, 8))
        hs = self.font.render(f"High: {self.highscore}", True, WHITE)
        self.screen.blit(hs, (WINDOW_SIZE - hs.get_width() - 8, 8))
        if self.paused:
            self.draw_text_centered('PAUSED', WINDOW_SIZE // 2, WHITE, big=True)
        if self.game_state == 'game_over':
            self.draw_text_centered('GAME OVER', WINDOW_SIZE // 2 - 30, RED, big=True)
            self.draw_text_centered('Press SPACE to restart', WINDOW_SIZE // 2 + 20, WHITE)
        pygame.display.flip()

    def draw_text_centered(self, text, y, color, big=False):
        font = self.big_font if big else self.font
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=(WINDOW_SIZE // 2, y))
        self.screen.blit(surf, rect)

    def load_highscore(self):
        try:
            path = os.path.join(os.path.dirname(__file__), 'highscore.txt')
            with open(path, 'r') as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0

    def save_highscore(self):
        try:
            path = os.path.join(os.path.dirname(__file__), 'highscore.txt')
            with open(path, 'w') as f:
                f.write(str(int(self.highscore)))
        except Exception:
            pass

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            running = self.handle_input()
            self.update()
            self.draw()
        pygame.quit()
        sys.exit()


if __name__ == '__main__':
    SnakeGame().run()
    RED = (255, 90, 90)
    DARK_GREEN = (30, 140, 70)
    GRAY = (140, 140, 140)

            # Food color palette cycles every 10 eaten
    FOOD_COLORS = [
                (255, 120, 120),  # pinkish red
                (120, 200, 255),  # light blue
                (255, 200, 80),   # amber
                (200, 120, 255),  # purple
            ]


    class SnakeGame:
                """Single-file Snake with improved visuals and food color cycling."""

                def __init__(self):
                    self.screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
                    pygame.display.set_caption("Snake")
                    self.clock = pygame.time.Clock()
                    self.font = pygame.font.Font(None, 32)
                    self.big_font = pygame.font.Font(None, 64)
                    self.game_state = "menu"
                    self.highscore = self.load_highscore()
                    self.bg = self._create_background()
                    self.reset()

                def _create_background(self):
                    surf = pygame.Surface((WINDOW_SIZE, WINDOW_SIZE))
                    for y in range(WINDOW_SIZE):
                        t = y / (WINDOW_SIZE - 1)
                        r = int(BG_TOP[0] * (1 - t) + BG_BOTTOM[0] * t)
                        g = int(BG_TOP[1] * (1 - t) + BG_BOTTOM[1] * t)
                        b = int(BG_TOP[2] * (1 - t) + BG_BOTTOM[2] * t)
                        pygame.draw.line(surf, (r, g, b), (0, y), (WINDOW_SIZE, y))
                    grid = pygame.Surface((WINDOW_SIZE, WINDOW_SIZE), pygame.SRCALPHA)
                    for i in range(GRID_SIZE + 1):
                        x = i * CELL_SIZE
                        y = i * CELL_SIZE
                        pygame.draw.line(grid, (255, 255, 255, 8), (x, 0), (x, WINDOW_SIZE))
                        pygame.draw.line(grid, (255, 255, 255, 8), (0, y), (WINDOW_SIZE, y))
                    surf.blit(grid, (0, 0))
                    return surf

                def reset(self):
                    self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
                    self.direction = (0, 0)
                    self.next_direction = (0, 0)
                    self.food = self._place_food()
                    self.score = 0
                    self.game_speed = 0.18
                    self.last_move_time = time.time()
                    self.started = False
                    self.paused = False
                    self.particles = []
                    self.exploding = False
                    self.last_frame_time = time.time()
                    center = lambda p: (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)
                    self.render_start = [center(self.snake[0])]
                    self.render_target = [center(self.snake[0])]
                    self.move_progress = 1.0

                def _place_food(self):
                    while True:
                        cell = (random.randrange(GRID_SIZE), random.randrange(GRID_SIZE))
                        if cell not in self.snake:
                            return cell

                def handle_input(self):
                    for ev in pygame.event.get():
                        if ev.type == pygame.QUIT:
                            return False
                        if ev.type == pygame.KEYDOWN:
                            if self.game_state == "menu" and ev.key == pygame.K_SPACE:
                                self.game_state = "playing"
                                self.reset()
                                return True
                            if self.game_state == "game_over" and ev.key == pygame.K_SPACE:
                                self.game_state = "playing"
                                self.reset()
                                return True
                            if self.game_state == "playing":
                                if ev.key == pygame.K_p:
                                    self.paused = not self.paused
                                    return True
                                if ev.key == pygame.K_UP and self.direction != (0, 1):
                                    self.next_direction = (0, -1); self.started = True
                                if ev.key == pygame.K_DOWN and self.direction != (0, -1):
                                    self.next_direction = (0, 1); self.started = True
                                if ev.key == pygame.K_LEFT and self.direction != (1, 0):
                                    self.next_direction = (-1, 0); self.started = True
                                if ev.key == pygame.K_RIGHT and self.direction != (-1, 0):
                                    self.next_direction = (1, 0); self.started = True
                    return True

                def _lerp(self, a, b, t):
                    return a + (b - a) * t

                def update(self):
                    now = time.time()
                    dt = now - self.last_frame_time
                    self.last_frame_time = now

                    if self.exploding:
                        self._update_particles(dt)
                        return

                    if self.game_state != "playing":
                        return
                    if self.paused:
                        return

                    if self.move_progress < 1.0:
                        self.move_progress += dt / max(1e-6, self.game_speed)
                        if self.move_progress > 1.0:
                            self.move_progress = 1.0

                    if not self.started:
                        return

                    if now - self.last_move_time < self.game_speed:
                        return

                    self.last_move_time = now
                    if self.next_direction != (0, 0):
                        self.direction = self.next_direction
                    if self.direction == (0, 0):
                        return

                    hx, hy = self.snake[0]
                    new_head = (hx + self.direction[0], hy + self.direction[1])

                    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
                        self._explode(new_head)
                        return
                    if new_head in self.snake:
                        self._explode(new_head)
                        return

                    old_render = list(self.render_target)
                    self.snake.insert(0, new_head)
                    grew = False
                    if new_head == self.food:
                        self.score += 1
                        self.food = self._place_food()
                        self.game_speed = max(0.06, self.game_speed * 0.95)
                        grew = True
                        if self.score > self.highscore:
                            self.highscore = self.score
                            self.save_highscore()
                    if not grew:
                        self.snake.pop()

                    center = lambda p: (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)
                    new_targets = [center(p) for p in self.snake]
                    if len(old_render) < len(new_targets):
                        old_render = old_render + [old_render[-1]] * (len(new_targets) - len(old_render))
                    if len(old_render) > len(new_targets):
                        old_render = old_render[: len(new_targets)]
                    self.render_start = old_render
                    self.render_target = new_targets
                    self.move_progress = 0.0

                def _explode(self, hit):
                    pts = []
                    pts.append((hit[0] * CELL_SIZE + CELL_SIZE / 2, hit[1] * CELL_SIZE + CELL_SIZE / 2))
                    for x, y in self.snake:
                        pts.append((x * CELL_SIZE + CELL_SIZE / 2, y * CELL_SIZE + CELL_SIZE / 2))
                    self.particles = []
                    for cx, cy in pts:
                        for _ in range(10):
                            ang = random.uniform(0, 2 * math.pi)
                            sp = random.uniform(80, 320)
                            vx = math.cos(ang) * sp
                            vy = math.sin(ang) * sp
                            life = random.uniform(0.6, 1.2)
                            col = (
                                int(RED[0] * random.uniform(0.6, 1.0)),
                                int(RED[1] * random.uniform(0.6, 1.0)),
                                int(RED[2] * random.uniform(0.6, 1.0)),
                            )
                            self.particles.append({'pos': [cx, cy], 'vel': [vx, vy], 'life': life, 'maxlife': life, 'color': col})
                    self.snake = []
                    self.exploding = True
                    self.game_state = 'dying'

                def _update_particles(self, dt):
                    g = 600.0
                    for p in list(self.particles):
                        p['vel'][1] += g * dt
                        p['pos'][0] += p['vel'][0] * dt
                        p['pos'][1] += p['vel'][1] * dt
                        p['life'] -= dt
                        if p['life'] <= 0:
                            try:
                                self.particles.remove(p)
                            except ValueError:
                                pass
                    if not self.particles:
                        self.exploding = False
                        self.game_state = 'game_over'

                def _draw_food(self):
                    if not self.food:
                        return
                    fx, fy = self.food
                    cx = fx * CELL_SIZE + CELL_SIZE / 2
                    cy = fy * CELL_SIZE + CELL_SIZE / 2
                    # choose palette index by score, change every 10 eaten
                    palette = FOOD_COLORS
                    idx = (self.score // 10) % len(palette)
                    base_col = palette[idx]
                    for i, a in enumerate([50, 120, 200]):
                        s = pygame.Surface((CELL_SIZE * 1.6, CELL_SIZE * 1.6), pygame.SRCALPHA)
                        r = int(CELL_SIZE * (0.7 - i * 0.18))
                        glow_col = (base_col[0], base_col[1], base_col[2], a)
                        pygame.draw.circle(s, glow_col, (s.get_width() // 2, s.get_height() // 2), r)
                        self.screen.blit(s, (cx - s.get_width() // 2, cy - s.get_height() // 2))
                    pygame.draw.circle(self.screen, base_col, (int(cx), int(cy)), int(CELL_SIZE * 0.34))

                def draw(self):
                    if self.game_state == 'menu':
                        self.screen.fill(BG_TOP)
                        self.draw_text_centered('SNAKE', WINDOW_SIZE // 3, GREEN, big=True)
                        self.draw_text_centered('Press SPACE to start', WINDOW_SIZE // 2, WHITE)
                        pygame.display.flip()
                        return
                    self.screen.blit(self.bg, (0, 0))
                    if not self.exploding and hasattr(self, 'render_target'):
                        positions = []
                        for i in range(len(self.render_target)):
                            if self.move_progress >= 1.0:
                                px, py = self.render_target[i]
                            else:
                                sx, sy = self.render_start[i]
                                tx, ty = self.render_target[i]
                                t = self.move_progress
                                t = t * t * (3 - 2 * t)
                                px = self._lerp(sx, tx, t)
                                py = self._lerp(sy, ty, t)
                            positions.append((int(px), int(py)))
                        for idx, (px, py) in enumerate(positions):
                            rect = pygame.Rect(0, 0, CELL_SIZE - 6, CELL_SIZE - 6)
                            rect.center = (px, py)
                            pygame.draw.rect(self.screen, GREEN if idx == 0 else DARK_GREEN, rect, border_radius=8)
                    if self.exploding:
                        for p in self.particles:
                            lf = max(0, p['life'] / p['maxlife'])
                            col = tuple(int(c * lf) for c in p['color'])
                            pygame.draw.circle(self.screen, col, (int(p['pos'][0]), int(p['pos'][1])), max(1, int(6 * lf)))
                    self._draw_food()
                    score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
                    self.screen.blit(score_surf, (8, 8))
                    hs = self.font.render(f"High: {self.highscore}", True, WHITE)
                    self.screen.blit(hs, (WINDOW_SIZE - hs.get_width() - 8, 8))
                    if self.paused:
                        self.draw_text_centered('PAUSED', WINDOW_SIZE // 2, WHITE, big=True)
                    if self.game_state == 'game_over':
                        self.draw_text_centered('GAME OVER', WINDOW_SIZE // 2 - 30, RED, big=True)
                        self.draw_text_centered('Press SPACE to restart', WINDOW_SIZE // 2 + 20, WHITE)
                    pygame.display.flip()

                def draw_text_centered(self, text, y, color, big=False):
                    font = self.big_font if big else self.font
                    surf = font.render(text, True, color)
                    rect = surf.get_rect(center=(WINDOW_SIZE // 2, y))
                    self.screen.blit(surf, rect)

                def load_highscore(self):
                    try:
                        path = os.path.join(os.path.dirname(__file__), 'highscore.txt')
                        with open(path, 'r') as f:
                            return int(f.read().strip() or 0)
                    except Exception:
                        return 0

                def save_highscore(self):
                    try:
                        path = os.path.join(os.path.dirname(__file__), 'highscore.txt')
                        with open(path, 'w') as f:
                            f.write(str(int(self.highscore)))
                    except Exception:
                        pass

                def run(self):
                    running = True
                    while running:
                        self.clock.tick(FPS)
                        running = self.handle_input()
                        self.update()
                        self.draw()
                    pygame.quit()
                    sys.exit()


    if __name__ == '__main__':
                SnakeGame().run()
                self.exploding = False
                self.last_frame_time = time.time()
        # Pre-render background for nicer visuals
                self.bg_surface = self.create_background()
                self.reset()

    def create_background(self):
        surf = pygame.Surface((WINDOW_SIZE, WINDOW_SIZE))
        # vertical gradient from dark to a faint teal
        top = (12, 18, 30)
        bottom = (18, 36, 50)
        for y in range(WINDOW_SIZE):
            t = y / (WINDOW_SIZE - 1)
            r = int(top[0] * (1 - t) + bottom[0] * t)
            g = int(top[1] * (1 - t) + bottom[1] * t)
            b = int(top[2] * (1 - t) + bottom[2] * t)
            pygame.draw.line(surf, (r, g, b), (0, y), (WINDOW_SIZE, y))
        # subtle grid overlay
        grid_surf = pygame.Surface((WINDOW_SIZE, WINDOW_SIZE), pygame.SRCALPHA)
        for i in range(GRID_SIZE + 1):
            x = i * CELL_SIZE
            y = i * CELL_SIZE
            pygame.draw.line(grid_surf, (255, 255, 255, 12), (x, 0), (x, WINDOW_SIZE))
            pygame.draw.line(grid_surf, (255, 255, 255, 12), (0, y), (WINDOW_SIZE, y))
        surf.blit(grid_surf, (0, 0))
        return surf

    def reset(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (0, 0)
        self.next_direction = (0, 0)
        self.food = self.new_food()
        self.score = 0
        self.game_speed = 0.18
        self.last_move_time = time.time()
        self.started = False
        self.paused = False
        self.particles = []
        self.exploding = False
        self.last_frame_time = time.time()
        # Rendering/interpolation state
        center_fn = lambda p: (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)
        self.render_positions = [center_fn(self.snake[0])]
        self.render_start = list(self.render_positions)
        self.render_target = list(self.render_positions)
        self.move_progress = 1.0

    def new_food(self):
        while True:
            cell = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
            if cell not in self.snake:
                return cell

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if self.game_state == "menu" and event.key == pygame.K_SPACE:
                    self.game_state = "playing"
                    self.reset()
                    return True

                if self.game_state == "game_over" and event.key == pygame.K_SPACE:
                    self.game_state = "playing"
                    self.reset()
                    return True

                if self.game_state == "playing":
                    if event.key == pygame.K_p:
                        self.paused = not self.paused
                        return True

                    # movement keys
                    if event.key == pygame.K_UP and self.direction != (0, 1):
                        self.next_direction = (0, -1)
                        self.started = True
                    elif event.key == pygame.K_DOWN and self.direction != (0, -1):
                        self.next_direction = (0, 1)
                        self.started = True
                    elif event.key == pygame.K_LEFT and self.direction != (1, 0):
                        self.next_direction = (-1, 0)
                        self.started = True
                    elif event.key == pygame.K_RIGHT and self.direction != (-1, 0):
                        self.next_direction = (1, 0)
                        self.started = True

        return True

    def lerp(self, a, b, t):
        return a + (b - a) * t

    def update(self):
        # frame delta
        now = time.time()
        dt = now - self.last_frame_time
        self.last_frame_time = now

        # update particles if exploding/dying
        if self.game_state == "dying" or self.exploding:
            self.update_particles(dt)
            return

        if self.game_state != "playing":
            return

        if self.paused:
            return

        # Advance interpolation progress
        if self.move_progress < 1.0:
            # use game_speed as the duration of each grid step
            self.move_progress += dt / max(1e-6, self.game_speed)
            if self.move_progress > 1.0:
                self.move_progress = 1.0

        if not self.started:
            return

        # time to take next grid step?
        if now - self.last_move_time < self.game_speed:
            return

        # perform grid move and set up interpolation
        self.last_move_time = now

        if self.next_direction != (0, 0):
            self.direction = self.next_direction

        if self.direction == (0, 0):
            return

        head_x, head_y = self.snake[0]
        new_head = (head_x + self.direction[0], head_y + self.direction[1])

        # capture old render positions
        old_render = list(self.render_positions)

        # collisions
        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.start_explosion(new_head)
            return

        if new_head in self.snake:
            self.start_explosion(new_head)
            return

        # grid update
        self.snake.insert(0, new_head)

        grew = False
        if new_head == self.food:
            self.score += 1
            self.food = self.new_food()
            self.game_speed = max(0.06, self.game_speed * 0.95)
            grew = True
            if self.score > self.highscore:
                self.highscore = self.score
                self.save_highscore()

        if not grew:
            self.snake.pop()

        # set up new render targets
        center_fn = lambda p: (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)
        new_targets = [center_fn(p) for p in self.snake]

        # if lengths differ, make old_render match by repeating last
        if len(old_render) < len(new_targets):
            old_render = old_render + [old_render[-1]] * (len(new_targets) - len(old_render))
        if len(old_render) > len(new_targets):
            old_render = old_render[: len(new_targets)]

        self.render_start = old_render
        self.render_target = new_targets
        self.render_positions = list(self.render_start)
        self.move_progress = 0.0

    def start_explosion(self, hit_pos=None):
        # Create particles originating from the snake segments and optional hit cell
        self.particles = []
        points = []
        if hit_pos is not None:
            # convert grid pos to pixel center
            points.append((hit_pos[0] * CELL_SIZE + CELL_SIZE / 2,
                           hit_pos[1] * CELL_SIZE + CELL_SIZE / 2))

        for sx, sy in self.snake:
            points.append((sx * CELL_SIZE + CELL_SIZE / 2, sy * CELL_SIZE + CELL_SIZE / 2))

        for cx, cy in points:
            for _ in range(12):
                angle = random.uniform(0, 2 * math.pi)
                speed = random.uniform(80, 380)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed
                life = random.uniform(0.6, 1.3)
                base = random.random()
                color = (int(RED[0] * (0.7 + base * 0.4)), int(RED[1] * (0.6 + base * 0.5)), int(RED[2] * (0.6 + base * 0.4))) if random.random() < 0.45 else (int(GREEN[0] * (0.7 + base * 0.4)), int(GREEN[1] * (0.6 + base * 0.5)), int(GREEN[2] * (0.6 + base * 0.4)))
                self.particles.append({
                    'pos': [cx, cy],
                    'vel': [vx, vy],
                    'life': life,
                    'maxlife': life,
                    'color': color,
                })

        # hide snake and enter dying state
        self.snake = []
        self.exploding = True
        self.game_state = "dying"

    def update_particles(self, dt):
        gravity = 600.0
        for p in list(self.particles):
            p['vel'][1] += gravity * dt
            p['pos'][0] += p['vel'][0] * dt
            p['pos'][1] += p['vel'][1] * dt
            p['life'] -= dt
            if p['life'] <= 0:
                try:
                    self.particles.remove(p)
                except ValueError:
                    pass

        if not self.particles:
            self.exploding = False
            self.game_state = "game_over"

    def draw_text_centered(self, text, y, color, big=False):
        font = self.big_font if big else self.font
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=(WINDOW_SIZE // 2, y))
        self.screen.blit(surf, rect)

    def draw_game(self):
        # background
        self.screen.blit(self.bg_surface, (0, 0))

        # border
        pygame.draw.rect(self.screen, WHITE, (0, 0, WINDOW_SIZE, WINDOW_SIZE), 2, border_radius=8)

        # Draw glowing food
        if self.food and not self.exploding:
            fx, fy = self.food
            cx = fx * CELL_SIZE + CELL_SIZE / 2
            cy = fy * CELL_SIZE + CELL_SIZE / 2
            # glow layers
            for i, alpha in enumerate([40, 80, 140]):
                s = pygame.Surface((CELL_SIZE * 1.6, CELL_SIZE * 1.6), pygame.SRCALPHA)
                rr = int(CELL_SIZE * (0.7 - i * 0.18))
                pygame.draw.circle(s, (255, 80, 80, alpha), (s.get_width() // 2, s.get_height() // 2), rr)
                self.screen.blit(s, (cx - s.get_width() // 2, cy - s.get_height() // 2), special_flags=pygame.BLEND_PREMULTIPLIED)
            # solid center
            pygame.draw.circle(self.screen, (255, 120, 120), (int(cx), int(cy)), int(CELL_SIZE / 3))

        # Draw snake (interpolated positions for smooth motion), hidden while exploding
        if not self.exploding:
            # compute interpolation positions
            positions = []
            for i in range(len(self.render_target)):
                if self.move_progress >= 1.0:
                    px, py = self.render_target[i]
                else:
                    sx, sy = self.render_start[i]
                    tx, ty = self.render_target[i]
                    tt = self.move_progress
                    tt = tt * tt * (3 - 2 * tt)  # smoothstep
                    px = self.lerp(sx, tx, tt)
                    py = self.lerp(sy, ty, tt)
                positions.append((int(px), int(py)))

            for i, (px, py) in enumerate(positions):
                rect = pygame.Rect(0, 0, CELL_SIZE - 6, CELL_SIZE - 6)
                rect.center = (px, py)
                color = GREEN if i == 0 else DARK_GREEN
                pygame.draw.rect(self.screen, color, rect, border_radius=8)

        # Draw particles if exploding with fade
        if self.exploding:
            for p in self.particles:
                life_frac = max(0.0, p['life'] / p['maxlife'])
                r = max(1, int(life_frac * 6))
                color = tuple(int(c * life_frac) for c in p['color'])
                pygame.draw.circle(self.screen, color, (int(p['pos'][0]), int(p['pos'][1])), r)

        # Draw score and highscore
        score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_surf, (10, 10))
        hs_surf = self.font.render(f"High: {self.highscore}", True, WHITE)
        hs_rect = hs_surf.get_rect(topright=(WINDOW_SIZE - 10, 10))
        self.screen.blit(hs_surf, hs_rect)

        # Hint and pause overlay
        if not self.started and not self.exploding:
            self.draw_text_centered("Press an Arrow Key to Start", WINDOW_SIZE // 2, GRAY)

        if self.paused:
            self.draw_text_centered("PAUSED", WINDOW_SIZE // 2, GRAY, big=True)

        pause_hint = self.font.render("Press P to Pause", True, GRAY)
        self.screen.blit(pause_hint, (10, WINDOW_SIZE - 30))

    def draw(self):
        if self.game_state == "menu":
            self.screen.fill(BLACK)
            self.draw_text_centered("SNAKE", WINDOW_SIZE // 3, GREEN, big=True)
            self.draw_text_centered("Press SPACE to Start", WINDOW_SIZE // 2, WHITE)
            self.draw_text_centered("Use Arrow Keys to Move", WINDOW_SIZE * 2 // 3, GRAY)
            self.draw_text_centered(f"High Score: {self.highscore}", WINDOW_SIZE * 2 // 3 + 28, WHITE)
            self.draw_text_centered("Tip: Press P during play to pause", WINDOW_SIZE * 2 // 3 + 56, GRAY)
        elif self.game_state in ("playing", "dying"):
            self.draw_game()
        elif self.game_state == "game_over":
            # draw last frame and overlay game over text
            self.draw_game()
            self.draw_text_centered("GAME OVER", WINDOW_SIZE // 2 - 40, RED, big=True)
            self.draw_text_centered(f"Score: {self.score}", WINDOW_SIZE // 2 + 10, WHITE)
            self.draw_text_centered("Press SPACE to Restart", WINDOW_SIZE // 2 + 60, GREEN)

        pygame.display.flip()

    def load_highscore(self):
        try:
            path = os.path.join(os.path.dirname(__file__), "highscore.txt")
            with open(path, "r") as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0

    def save_highscore(self):
        try:
            path = os.path.join(os.path.dirname(__file__), "highscore.txt")
            with open(path, "w") as f:
                f.write(str(int(self.highscore)))
        except Exception:
            pass

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            running = self.handle_input()
            self.update()
            self.draw()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = SnakeGame()
    game.run()
# Constants
CELL_SIZE = 30
GRID_SIZE = 20
WINDOW_SIZE = CELL_SIZE * GRID_SIZE
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
RED = (220, 50, 50)
DARK_GREEN = (0, 150, 0)
GRAY = (140, 140, 140)


class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
        pygame.display.set_caption("Snake Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.big_font = pygame.font.Font(None, 64)
        self.game_state = "menu"  # menu, playing, dying, game_over
        self.highscore = self.load_highscore()
        self.particles = []
        self.exploding = False
        self.last_frame_time = time.time()
        # Pre-render background for nicer visuals
        self.bg_surface = self.create_background()
        self.reset()

    def reset(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (0, 0)
        self.next_direction = (0, 0)
        self.food = self.new_food()
        self.score = 0
        self.game_speed = 0.18
        self.last_move_time = time.time()
        self.started = False
        self.paused = False
        self.particles = []
        self.exploding = False
        self.last_frame_time = time.time()
        # Rendering/interpolation state
        center = lambda p: (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)
        self.render_positions = [center(self.snake[0])]
        self.render_start = list(self.render_positions)
        self.render_target = list(self.render_positions)
        self.move_progress = 1.0

    def new_food(self):
        while True:
            cell = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
            if cell not in self.snake:
                return cell

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if self.game_state == "menu" and event.key == pygame.K_SPACE:
                    self.game_state = "playing"
                    self.reset()
                    return True

                if self.game_state == "game_over" and event.key == pygame.K_SPACE:
                    self.game_state = "playing"
                    self.reset()
                    return True

                if self.game_state == "playing":
                    if event.key == pygame.K_p:
                        self.paused = not self.paused
                        return True

                    # movement keys
                    if event.key == pygame.K_UP and self.direction != (0, 1):
                        self.next_direction = (0, -1)
                        self.started = True
                    elif event.key == pygame.K_DOWN and self.direction != (0, -1):
                        self.next_direction = (0, 1)
                        self.started = True
                    elif event.key == pygame.K_LEFT and self.direction != (1, 0):
                        self.next_direction = (-1, 0)
                        self.started = True
                    elif event.key == pygame.K_RIGHT and self.direction != (-1, 0):
                        self.next_direction = (1, 0)
                        self.started = True

        return True

    def update(self):
        # frame delta for particles
        now = time.time()
        dt = now - self.last_frame_time
        self.last_frame_time = now

        # update particles if exploding/dying
        if self.game_state == "dying" or self.exploding:
            self.update_particles(dt)
            return

        if self.game_state != "playing":
            return

        if self.paused:
            return

        if not self.started:
            return

        if now - self.last_move_time < self.game_speed:
            return

        # Start a movement step and set up interpolation targets
        self.last_move_time = now

        if self.next_direction != (0, 0):
            self.direction = self.next_direction

        if self.direction == (0, 0):
            return

        head_x, head_y = self.snake[0]
        new_head = (head_x + self.direction[0], head_y + self.direction[1])

        # Prepare render interpolation: capture start and calculate targets
        old_render = list(self.render_positions)

        # Wall collision -> explosion
        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.start_explosion(new_head)
            return

        # Self collision -> explosion
        if new_head in self.snake:
            self.start_explosion(new_head)
            return

        # Move (grid update)
        self.snake.insert(0, new_head)

        # Eat food
        grew = False
        if new_head == self.food:
            self.score += 1
            self.food = self.new_food()
            self.game_speed = max(0.06, self.game_speed * 0.95)
            grew = True
            if self.score > self.highscore:
                self.highscore = self.score
                self.save_highscore()
        if not grew:
            self.snake.pop()

        # Build render targets for interpolation
        def center(p):
            return (p[0] * CELL_SIZE + CELL_SIZE / 2, p[1] * CELL_SIZE + CELL_SIZE / 2)

        new_targets = [center(p) for p in self.snake]
        # If length changed (grew), ensure old_render has same length by repeating last
        if len(old_render) < len(new_targets):
            old_render = old_render + [old_render[-1]] * (len(new_targets) - len(old_render))

        # Align old_render length if it's longer
        if len(old_render) > len(new_targets):
            old_render = old_render[: len(new_targets)]

        self.render_start = old_render
        self.render_target = new_targets
        self.render_positions = list(self.render_start)
        self.move_progress = 0.0

    # interpolate helper
    def lerp(self, a, b, t):
        return a + (b - a) * t

    def start_explosion(self, hit_pos=None):
        # Create particles originating from the snake segments and optional hit cell
        self.particles = []
        points = []
        if hit_pos is not None:
            # convert grid pos to pixel center
            points.append((hit_pos[0] * CELL_SIZE + CELL_SIZE / 2,
                           hit_pos[1] * CELL_SIZE + CELL_SIZE / 2))

        for sx, sy in self.snake:
            points.append((sx * CELL_SIZE + CELL_SIZE / 2, sy * CELL_SIZE + CELL_SIZE / 2))

        for cx, cy in points:
            for _ in range(10):
                angle = random.uniform(0, 2 * math.pi)
                speed = random.uniform(80, 340)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed
                life = random.uniform(0.6, 1.2)
                color = RED if random.random() < 0.35 else GREEN
                self.particles.append({
                    'pos': [cx, cy],
                    'vel': [vx, vy],
                    'life': life,
                    'maxlife': life,
                    'color': color,
                })

        # hide snake and enter dying state
        self.snake = []
        self.exploding = True
        self.game_state = "dying"

    def update_particles(self, dt):
        gravity = 400.0
        for p in list(self.particles):
            p['vel'][1] += gravity * dt
            p['pos'][0] += p['vel'][0] * dt
            p['pos'][1] += p['vel'][1] * dt
            p['life'] -= dt
            if p['life'] <= 0:
                try:
                    self.particles.remove(p)
                except ValueError:
                    pass

        if not self.particles:
            self.exploding = False
            self.game_state = "game_over"

        # During particle update, also advance any ongoing interpolation to completion
        if self.move_progress < 1.0:
            self.move_progress = 1.0

    def draw_text_centered(self, text, y, color, big=False):
        font = self.big_font if big else self.font
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=(WINDOW_SIZE // 2, y))
        self.screen.blit(surf, rect)

    def draw_game(self):
        # use pre-rendered background for nicer visuals
        self.screen.blit(self.bg_surface, (0, 0))

        # border
        pygame.draw.rect(self.screen, WHITE, (0, 0, WINDOW_SIZE, WINDOW_SIZE), 2, border_radius=8)

        # Draw food (only when not exploding)
        if not self.exploding and self.food:
            fx, fy = self.food
            pygame.draw.rect(self.screen, RED, (fx * CELL_SIZE + 2, fy * CELL_SIZE + 2,
                                               CELL_SIZE - 4, CELL_SIZE - 4))

        # Draw snake (interpolated positions for smooth motion), hidden while exploding
        if not self.exploding:
            # advance interpolation progress toward 1.0
            if self.move_progress < 1.0:
                # ease-out curve
                t = min(1.0, self.move_progress + (time.time() - self.last_frame_time) / max(1e-6, self.game_speed))
                self.move_progress = t

            for i, target in enumerate(self.render_target if self.move_progress >= 1.0 else self.render_target):
                if self.move_progress >= 1.0:
                    px, py = target
                else:
                    sx, sy = self.render_start[i]
                    tx, ty = self.render_target[i]
                    # smoothstep for nicer motion
                    tt = self.move_progress
                    tt = tt * tt * (3 - 2 * tt)
                    px = self.lerp(sx, tx, tt)
                    py = self.lerp(sy, ty, tt)

                rect = pygame.Rect(0, 0, CELL_SIZE - 6, CELL_SIZE - 6)
                rect.center = (int(px), int(py))
                color = GREEN if i == 0 else DARK_GREEN
                pygame.draw.rect(self.screen, color, rect, border_radius=8)

        # Draw particles if exploding with fade
        if self.exploding:
            for p in self.particles:
                life_frac = max(0.0, p['life'] / p['maxlife'])
                r = max(1, int(life_frac * 6))
                color = tuple(int(c * life_frac) for c in p['color'])
                pygame.draw.circle(self.screen, color, (int(p['pos'][0]), int(p['pos'][1])), r)

        # Draw score and highscore
        score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_surf, (10, 10))
        hs_surf = self.font.render(f"High: {self.highscore}", True, WHITE)
        hs_rect = hs_surf.get_rect(topright=(WINDOW_SIZE - 10, 10))
        self.screen.blit(hs_surf, hs_rect)

        # Hint and pause overlay
        if not self.started and not self.exploding:
            self.draw_text_centered("Press an Arrow Key to Start", WINDOW_SIZE // 2, GRAY)

        if self.paused:
            self.draw_text_centered("PAUSED", WINDOW_SIZE // 2, GRAY, big=True)

        pause_hint = self.font.render("Press P to Pause", True, GRAY)
        self.screen.blit(pause_hint, (10, WINDOW_SIZE - 30))

        # Draw glowing food
        if self.food and not self.exploding:
            fx, fy = self.food
            cx = fx * CELL_SIZE + CELL_SIZE / 2
            cy = fy * CELL_SIZE + CELL_SIZE / 2
            # glow layers
            for i, alpha in enumerate([40, 80, 140]):
                s = pygame.Surface((CELL_SIZE * 1.6, CELL_SIZE * 1.6), pygame.SRCALPHA)
                rr = int(CELL_SIZE * (0.7 - i * 0.18))
                pygame.draw.circle(s, (255, 80, 80, alpha), (s.get_width() // 2, s.get_height() // 2), rr)
                self.screen.blit(s, (cx - s.get_width() // 2, cy - s.get_height() // 2), special_flags=pygame.BLEND_PREMULTIPLIED)
            # solid center
            pygame.draw.circle(self.screen, (255, 120, 120), (int(cx), int(cy)), int(CELL_SIZE / 3))

    def draw(self):
        if self.game_state == "menu":
            self.screen.fill(BLACK)
            self.draw_text_centered("SNAKE", WINDOW_SIZE // 3, GREEN, big=True)
            self.draw_text_centered("Press SPACE to Start", WINDOW_SIZE // 2, WHITE)
            self.draw_text_centered("Use Arrow Keys to Move", WINDOW_SIZE * 2 // 3, GRAY)
            self.draw_text_centered(f"High Score: {self.highscore}", WINDOW_SIZE * 2 // 3 + 28, WHITE)
            self.draw_text_centered("Tip: Press P during play to pause", WINDOW_SIZE * 2 // 3 + 56, GRAY)
        elif self.game_state in ("playing", "dying"):
            self.draw_game()
        elif self.game_state == "game_over":
            # draw last frame and overlay game over text
            self.draw_game()
            self.draw_text_centered("GAME OVER", WINDOW_SIZE // 2 - 40, RED, big=True)
            self.draw_text_centered(f"Score: {self.score}", WINDOW_SIZE // 2 + 10, WHITE)
            self.draw_text_centered("Press SPACE to Restart", WINDOW_SIZE // 2 + 60, GREEN)

        pygame.display.flip()

    def load_highscore(self):
        try:
            path = os.path.join(os.path.dirname(__file__), "highscore.txt")
            with open(path, "r") as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0

    def save_highscore(self):
        try:
            path = os.path.join(os.path.dirname(__file__), "highscore.txt")
            with open(path, "w") as f:
                f.write(str(int(self.highscore)))
        except Exception:
            pass

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            running = self.handle_input()
            self.update()
            self.draw()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = SnakeGame()
    game.run()
import pygame
import sys
import random
import time
import math

# Initialize Pygame
pygame.init()

# Constants
CELL_SIZE = 30
GRID_SIZE = 20
WINDOW_SIZE = CELL_SIZE * GRID_SIZE
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
RED = (220, 50, 50)
DARK_GREEN = (0, 150, 0)
GRAY = (140, 140, 140)


class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
        pygame.display.set_caption("Snake Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.big_font = pygame.font.Font(None, 64)
        self.game_state = "menu"  # "menu", "playing", "game_over"
        self.highscore = self.load_highscore()
        self.paused = False

        # Draw hint if not started
        if not self.started:
            self.draw_text_centered("Press an Arrow Key to Start", WINDOW_SIZE // 2, GRAY)

        # Draw paused overlay if paused
        if self.paused:
            self.draw_text_centered("PAUSED", WINDOW_SIZE // 2, GRAY, big=True)

        # Draw pause hint at bottom-left
        pause_hint = self.font.render("Press P to Pause", True, GRAY)
        self.screen.blit(pause_hint, (10, WINDOW_SIZE - 30))

    def draw(self):
        if self.game_state == "menu":
            self.screen.fill(BLACK)
            self.draw_text_centered("SNAKE", WINDOW_SIZE // 3, GREEN, big=True)
            self.draw_text_centered("Press SPACE to Start", WINDOW_SIZE // 2, WHITE)
            self.draw_text_centered("Use Arrow Keys to Move", WINDOW_SIZE * 2 // 3, GRAY)
            self.draw_text_centered(f"High Score: {self.highscore}", WINDOW_SIZE * 2 // 3 + 28, WHITE)
            # Pause hint on menu
            self.draw_text_centered("Tip: Press P during play to pause", WINDOW_SIZE * 2 // 3 + 56, GRAY)
        elif self.game_state == "playing":
            self.draw_game()
        elif self.game_state == "game_over":
            # draw last frame
            self.draw_game()
            self.draw_text_centered("GAME OVER", WINDOW_SIZE // 2 - 40, RED, big=True)
            self.draw_text_centered(f"Score: {self.score}", WINDOW_SIZE // 2 + 10, WHITE)
            self.draw_text_centered("Press SPACE to Restart", WINDOW_SIZE // 2 + 60, GREEN)

        pygame.display.flip()

    # High score persistence
    def load_highscore(self):
        try:
            with open("highscore.txt", "r") as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0

    def save_highscore(self):
        try:
            with open("highscore.txt", "w") as f:
                f.write(str(int(self.highscore)))
        except Exception:
            pass

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            running = self.handle_input()
            self.update()
            self.draw()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = SnakeGame()
    game.run()


# Initialize Pygame
pygame.init()

# Constants
CELL_SIZE = 30
GRID_SIZE = 20
WINDOW_SIZE = CELL_SIZE * GRID_SIZE
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
DARK_GREEN = (0, 200, 0)
GRAY = (128, 128, 128)

class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
        pygame.display.set_caption("Snake Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.game_state = "menu"  # "menu", "playing", "game_over"
        self.reset()

    def reset(self):
        # Start snake in the middle
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (0, 0)  # Start stationary
        self.next_direction = (0, 0)
        self.food = self.new_food()
        self.score = 0
        self.game_speed = 0.2  # Seconds between moves
        self.last_move_time = time.time()
        self.started = False

    def reset(self):
        # Start snake in the middle
        mid_x = self.grid_width // 2
        mid_y = self.grid_height // 2
        self.snake = [(mid_x, mid_y)]
        self.direction = (0, 0)  # Start stationary
        self.next_direction = self.direction
        self.food = self.new_food()
        self.score = 0
        self.frame_count = 0
        self.move_frames = 30  # Much slower speed (30 frames between moves)
        self.started_moving = False  # Track if player has started moving

    def new_food(self):
        while True:
            food = (random.randint(0, GRID_SIZE - 1),
                   random.randint(0, GRID_SIZE - 1))
            if food not in self.snake:
                return food

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if self.game_state == "menu" and event.key == pygame.K_SPACE:
                    self.game_state = "playing"
                elif self.game_state == "game_over" and event.key == pygame.K_SPACE:
                    self.game_state = "playing"
                    self.reset()
                
                # Handle movement keys
                if self.game_state == "playing":
                    if event.key == pygame.K_UP and self.direction != (0, 1):
                        self.next_direction = (0, -1)
                        self.started = True
                    elif event.key == pygame.K_DOWN and self.direction != (0, -1):
                        self.next_direction = (0, 1)
                        self.started = True
                    elif event.key == pygame.K_LEFT and self.direction != (1, 0):
                        self.next_direction = (-1, 0)
                        self.started = True
                    elif event.key == pygame.K_RIGHT and self.direction != (-1, 0):
                        self.next_direction = (1, 0)
                        self.started = True
        return True

    def update(self):
        if self.game_state != "playing" or not self.started:
            return

        current_time = time.time()
        if current_time - self.last_move_time >= self.game_speed:
            self.last_move_time = current_time
            
            # Update direction
            self.direction = self.next_direction
            
            # Get new head position
            head_x, head_y = self.snake[0]
            new_head = (head_x + self.direction[0], head_y + self.direction[1])
            
            # Check for collisions with walls
            if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or 
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
                self.game_state = "game_over"
                return
            
            # Check for collisions with self
            if new_head in self.snake:
                self.game_state = "game_over"
                return
            
            # Move snake
            self.snake.insert(0, new_head)
            
            # Check for food
            if new_head == self.food:
                self.score += 1
                self.food = self.new_food()
                # Increase speed slightly
                if self.game_speed > 0.1:
                    self.game_speed *= 0.95
            else:
                self.snake.pop()
                
            # Don't move if player hasn't started yet
            if not self.started_moving:
                return

            # Update snake position every few frames for smoother control
            self.frame_count = (self.frame_count + 1) % self.move_frames
            if self.frame_count == 0:
                # Update direction and move snake
                self.direction = self.next_direction
                head_x, head_y = self.snake[0]
                new_head = (head_x + self.direction[0], head_y + self.direction[1])

                # Check wall collision
                if (new_head[0] < 0 or new_head[0] >= self.grid_width or
                    new_head[1] < 0 or new_head[1] >= self.grid_height):
                    self.game_state = "game_over"
                    return

                # Check self collision
                if new_head in self.snake:
                    self.game_state = "game_over"
                    return

                # Move snake
                self.snake.insert(0, new_head)

                # Check food collision
                if new_head == self.food:
                    self.score += 1
                    self.food = self.new_food()
                    # Increase speed every 5 points, but keep it playable
                    if self.score % 5 == 0 and self.move_frames > 15:
                        self.move_frames -= 2
                else:
                    self.snake.pop()

        # move
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)
        self.snake.insert(0, new_head)

        # check food
        if new_head == self.food:
            self.food = self.new_food()
            self.score += 1
        else:
            self.snake.pop()

        # check collision
        x, y = new_head
        if (
            x < 0 or x >= 120 or y < 0 or y >= 120 or
            new_head in self.snake[1:]
        ):
            self.alive = False

    def draw_text_centered(self, text, y, color):
        text_surface = self.font.render(text, True, color)
        text_rect = text_surface.get_rect(center=(WINDOW_SIZE // 2, y))
        self.screen.blit(text_surface, text_rect)

    def draw(self):
        self.screen.fill(BLACK)

        if self.game_state == "menu":
            # Draw title
            self.draw_text_centered("SNAKE GAME", WINDOW_SIZE // 3, GREEN)
            self.draw_text_centered("Press SPACE to Start", WINDOW_SIZE // 2, WHITE)
            self.draw_text_centered("Use Arrow Keys to Move", WINDOW_SIZE * 2 // 3, GRAY)
            
            # Draw snake logo
            for i in range(3):
                pygame.draw.rect(self.screen, GREEN, 
                               (WINDOW_SIZE // 2 - 45 + i * 30, 
                                WINDOW_SIZE // 2 - 60, 25, 25))

        elif self.game_state == "game_over":
            # Draw final game state
            self.draw_game()
            self.draw_text_centered("GAME OVER", WINDOW_SIZE // 2 - 50, RED)
            self.draw_text_centered(f"Score: {self.score}", WINDOW_SIZE // 2, WHITE)
            self.draw_text_centered("Press SPACE to Restart", WINDOW_SIZE // 2 + 50, GREEN)

        else:  # playing
            self.draw_game()

        pygame.display.flip()

    def draw_game(self):
        # Draw border
        pygame.draw.rect(self.screen, WHITE, 
                        (0, 0, WINDOW_SIZE, WINDOW_SIZE), 1)

        # Draw snake
        for i, (x, y) in enumerate(self.snake):
            color = GREEN if i == 0 else DARK_GREEN
            pygame.draw.rect(self.screen, color,
                           (x * CELL_SIZE + 1, y * CELL_SIZE + 1,
                            CELL_SIZE - 2, CELL_SIZE - 2))

        # Draw food
        fx, fy = self.food
        pygame.draw.rect(self.screen, RED,
                        (fx * CELL_SIZE + 1, fy * CELL_SIZE + 1,
                         CELL_SIZE - 2, CELL_SIZE - 2))

        # Draw score
        score_surface = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_surface, (10, 10))

        # Draw start message if not started
        if not self.started and self.game_state == "playing":
            self.draw_text_centered("Press an Arrow Key to Start", 
                                  WINDOW_SIZE // 2, WHITE)

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            running = self.handle_input()
            self.update()
            self.draw()

        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = SnakeGame()
    game.run()
