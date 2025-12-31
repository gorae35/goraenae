import random
import sys
from dataclasses import dataclass

import pygame

GRID_WIDTH = 10
GRID_HEIGHT = 20
BLOCK_SIZE = 30
SIDE_PANEL = 200
WINDOW_WIDTH = GRID_WIDTH * BLOCK_SIZE + SIDE_PANEL
WINDOW_HEIGHT = GRID_HEIGHT * BLOCK_SIZE
FPS = 60

COLORS = {
    "I": (0, 240, 240),
    "O": (240, 240, 0),
    "T": (160, 0, 240),
    "S": (0, 240, 0),
    "Z": (240, 0, 0),
    "J": (0, 0, 240),
    "L": (240, 160, 0),
    "G": (30, 30, 30),
    "BG": (10, 10, 10),
    "TXT": (240, 240, 240),
}

SHAPES = {
    "I": [
        ["....", "IIII", "....", "...."],
        ["..I.", "..I.", "..I.", "..I."],
    ],
    "O": [[".OO.", ".OO.", "....", "...."]],
    "T": [
        [".T..", "TTT.", "....", "...."],
        [".T..", ".TT.", ".T..", "...."],
        ["....", "TTT.", ".T..", "...."],
        [".T..", "TT..", ".T..", "...."],
    ],
    "S": [
        [".SS.", "SS..", "....", "...."],
        [".S..", ".SS.", "..S.", "...."],
    ],
    "Z": [
        ["ZZ..", ".ZZ.", "....", "...."],
        ["..Z.", ".ZZ.", ".Z..", "...."],
    ],
    "J": [
        ["J...", "JJJ.", "....", "...."],
        [".JJ.", ".J..", ".J..", "...."],
        ["....", "JJJ.", "..J.", "...."],
        [".J..", ".J..", "JJ..", "...."],
    ],
    "L": [
        ["..L.", "LLL.", "....", "...."],
        [".L..", ".L..", ".LL.", "...."],
        ["....", "LLL.", "L...", "...."],
        ["LL..", ".L..", ".L..", "...."],
    ],
}


@dataclass
class Piece:
    kind: str
    rotation: int
    x: int
    y: int

    @property
    def shape(self):
        return SHAPES[self.kind][self.rotation]


class Tetris:
    def __init__(self):
        self.grid = [[None for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.drop_timer = 0
        self.drop_interval = 700
        self.current = self._new_piece()
        self.next_piece = self._new_piece()
        self.game_over = False

    def _new_piece(self):
        kind = random.choice(list(SHAPES.keys()))
        return Piece(kind=kind, rotation=0, x=GRID_WIDTH // 2 - 2, y=0)

    def _valid_position(self, piece, offset_x=0, offset_y=0, rotation=None):
        rot = rotation if rotation is not None else piece.rotation
        shape = SHAPES[piece.kind][rot]
        for row_index, row in enumerate(shape):
            for col_index, cell in enumerate(row):
                if cell == ".":
                    continue
                x = piece.x + col_index + offset_x
                y = piece.y + row_index + offset_y
                if x < 0 or x >= GRID_WIDTH or y < 0 or y >= GRID_HEIGHT:
                    return False
                if self.grid[y][x] is not None:
                    return False
        return True

    def rotate(self):
        new_rotation = (self.current.rotation + 1) % len(SHAPES[self.current.kind])
        if self._valid_position(self.current, rotation=new_rotation):
            self.current.rotation = new_rotation
            return
        for offset in (-1, 1, -2, 2):
            if self._valid_position(self.current, offset_x=offset, rotation=new_rotation):
                self.current.x += offset
                self.current.rotation = new_rotation
                return

    def move(self, dx):
        if self._valid_position(self.current, offset_x=dx):
            self.current.x += dx

    def soft_drop(self):
        if self._valid_position(self.current, offset_y=1):
            self.current.y += 1
            return True
        self._lock_piece()
        return False

    def hard_drop(self):
        while self._valid_position(self.current, offset_y=1):
            self.current.y += 1
            self.score += 2
        self._lock_piece()

    def _lock_piece(self):
        for row_index, row in enumerate(self.current.shape):
            for col_index, cell in enumerate(row):
                if cell == ".":
                    continue
                x = self.current.x + col_index
                y = self.current.y + row_index
                if 0 <= y < GRID_HEIGHT:
                    self.grid[y][x] = self.current.kind
        self._clear_lines()
        self.current = self.next_piece
        self.next_piece = self._new_piece()
        if not self._valid_position(self.current):
            self.game_over = True

    def _clear_lines(self):
        full_rows = [i for i, row in enumerate(self.grid) if all(cell is not None for cell in row)]
        if not full_rows:
            return
        for row_index in sorted(full_rows, reverse=True):
            del self.grid[row_index]
            self.grid.insert(0, [None for _ in range(GRID_WIDTH)])
        cleared = len(full_rows)
        self.lines_cleared += cleared
        self.score += [0, 100, 300, 500, 800][cleared] * self.level
        if self.lines_cleared // 10 >= self.level:
            self.level += 1
            self.drop_interval = max(120, self.drop_interval - 60)

    def update(self, dt):
        if self.game_over:
            return
        self.drop_timer += dt
        if self.drop_timer >= self.drop_interval:
            self.drop_timer = 0
            self.soft_drop()


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.font = pygame.font.SysFont("malgungothic", 20)
        self.large_font = pygame.font.SysFont("malgungothic", 36, bold=True)

    def draw_grid(self, grid):
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                cell = grid[y][x]
                color = COLORS[cell] if cell else COLORS["G"]
                rect = pygame.Rect(x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
                pygame.draw.rect(self.screen, color, rect)
                pygame.draw.rect(self.screen, COLORS["BG"], rect, 1)

    def draw_piece(self, piece):
        for row_index, row in enumerate(piece.shape):
            for col_index, cell in enumerate(row):
                if cell == ".":
                    continue
                x = (piece.x + col_index) * BLOCK_SIZE
                y = (piece.y + row_index) * BLOCK_SIZE
                rect = pygame.Rect(x, y, BLOCK_SIZE, BLOCK_SIZE)
                pygame.draw.rect(self.screen, COLORS[piece.kind], rect)
                pygame.draw.rect(self.screen, COLORS["BG"], rect, 1)

    def draw_sidebar(self, tetris):
        panel_x = GRID_WIDTH * BLOCK_SIZE
        panel_rect = pygame.Rect(panel_x, 0, SIDE_PANEL, WINDOW_HEIGHT)
        pygame.draw.rect(self.screen, COLORS["BG"], panel_rect)

        title = self.large_font.render("TETRIS", True, COLORS["TXT"])
        self.screen.blit(title, (panel_x + 20, 20))

        score = self.font.render(f"점수: {tetris.score}", True, COLORS["TXT"])
        level = self.font.render(f"레벨: {tetris.level}", True, COLORS["TXT"])
        lines = self.font.render(f"라인: {tetris.lines_cleared}", True, COLORS["TXT"])
        self.screen.blit(score, (panel_x + 20, 80))
        self.screen.blit(level, (panel_x + 20, 110))
        self.screen.blit(lines, (panel_x + 20, 140))

        next_label = self.font.render("다음 블록", True, COLORS["TXT"])
        self.screen.blit(next_label, (panel_x + 20, 190))

        for row_index, row in enumerate(tetris.next_piece.shape):
            for col_index, cell in enumerate(row):
                if cell == ".":
                    continue
                x = panel_x + 40 + col_index * BLOCK_SIZE
                y = 230 + row_index * BLOCK_SIZE
                rect = pygame.Rect(x, y, BLOCK_SIZE, BLOCK_SIZE)
                pygame.draw.rect(self.screen, COLORS[tetris.next_piece.kind], rect)
                pygame.draw.rect(self.screen, COLORS["BG"], rect, 1)

        controls = [
            "조작법",
            "←/→ : 이동",
            "↑ : 회전",
            "↓ : 소프트 드롭",
            "Space : 하드 드롭",
            "P : 일시정지",
            "R : 다시 시작",
            "Esc : 종료",
        ]
        for idx, text in enumerate(controls):
            label = self.font.render(text, True, COLORS["TXT"])
            self.screen.blit(label, (panel_x + 20, 360 + idx * 24))

    def draw_game_over(self):
        overlay = pygame.Surface((GRID_WIDTH * BLOCK_SIZE, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        text = self.large_font.render("GAME OVER", True, COLORS["TXT"])
        sub = self.font.render("R 키로 다시 시작", True, COLORS["TXT"])
        x = (GRID_WIDTH * BLOCK_SIZE - text.get_width()) // 2
        y = WINDOW_HEIGHT // 2 - 30
        self.screen.blit(text, (x, y))
        self.screen.blit(sub, (x + 20, y + 50))


def run():
    pygame.init()
    pygame.display.set_caption("Python Tetris")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    tetris = Tetris()
    renderer = Renderer(screen)
    paused = False

    while True:
        dt = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_p:
                    paused = not paused
                if event.key == pygame.K_r:
                    tetris = Tetris()
                    paused = False
                if tetris.game_over or paused:
                    continue
                if event.key == pygame.K_LEFT:
                    tetris.move(-1)
                elif event.key == pygame.K_RIGHT:
                    tetris.move(1)
                elif event.key == pygame.K_UP:
                    tetris.rotate()
                elif event.key == pygame.K_DOWN:
                    tetris.soft_drop()
                elif event.key == pygame.K_SPACE:
                    tetris.hard_drop()

        if not paused and not tetris.game_over:
            tetris.update(dt)

        screen.fill(COLORS["BG"])
        renderer.draw_grid(tetris.grid)
        if not tetris.game_over:
            renderer.draw_piece(tetris.current)
        renderer.draw_sidebar(tetris)
        if paused:
            pause_text = renderer.large_font.render("PAUSED", True, COLORS["TXT"])
            x = (GRID_WIDTH * BLOCK_SIZE - pause_text.get_width()) // 2
            y = WINDOW_HEIGHT // 2 - 30
            screen.blit(pause_text, (x, y))
        if tetris.game_over:
            renderer.draw_game_over()

        pygame.display.flip()


if __name__ == "__main__":
    run()
