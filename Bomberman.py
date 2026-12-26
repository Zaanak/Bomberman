import math
import random
from enum import Enum

import pygame as pg


pg.init()

CELL_SIZE = 56
HALF_CELL_SIZE = CELL_SIZE // 2
MOVEMENT_SPEED = 100
TICKS_PER_FRAME = 400

# 1 - стена, 9 - зона генерации блоков, 2 - разрушаемый блок,
# -1 - свободная клетка, -3 - выход
LEVEL_MAP = [
    [+1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1],
    [+1, -1, -1, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +1],
    [+1, -1, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1],
    [+1, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +1],
    [+1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1],
    [+1, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +1],
    [+1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1],
    [+1, +9, +9, +9, +9, +9, +9, +9, +9, +2, +9, +9, +9, +9, +1],
    [+1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1, +9, +1],
    [+1, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +9, +1],
    [+1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1, +1],
]


def clip_mid(value):
    """Выравнивает пиксельную координату по центру клетки."""
    cell = value // CELL_SIZE
    return cell * CELL_SIZE + HALF_CELL_SIZE


def is_centered(x, y, direction):
    """Проверяет, близок ли объект к центральной оси для поворота."""
    if direction in (Direction.UP, Direction.DOWN):
        return abs(x % CELL_SIZE - HALF_CELL_SIZE) < 10
    if direction in (Direction.LEFT, Direction.RIGHT):
        return abs(y % CELL_SIZE - HALF_CELL_SIZE) < 10

    return False


def is_walkable(x, y):
    """Проверяет, свободна ли клетка по пиксельным координатам."""
    j = int(x // CELL_SIZE)
    i = int(y // CELL_SIZE)
    return LEVEL_MAP[i][j] <= 0


def draw_map(level_map):
    """Отрисовывает карту уровня на отдельный Surface."""
    surface = pg.Surface(
        (15 * CELL_SIZE, 11 * CELL_SIZE),
        flags=pg.SRCALPHA,
    )

    for i in range(11):
        for j in range(15):
            cell_type = level_map[i][j]
            rect = (j * CELL_SIZE, i * CELL_SIZE, CELL_SIZE, CELL_SIZE)

            if cell_type == 1:
                pg.draw.rect(surface, "grey", rect)
            elif cell_type == 2:
                pg.draw.rect(surface, "brown", rect)
            elif cell_type == -1:
                pg.draw.rect(surface, "green", rect)
            elif cell_type == -3:
                pg.draw.rect(surface, "black", rect)

    return surface


def update_time(tick, new_tick):
    """Возвращает текущее время кадра и tickdelta в миллисекундах."""
    return new_tick, new_tick - tick


class Direction(Enum):
    UP = pg.K_w
    DOWN = pg.K_s
    LEFT = pg.K_a
    RIGHT = pg.K_d


class Entity:
    def __init__(self, name, x, y):
        self.name = name
        self.x = x
        self.y = y


class Character(Entity):
    def move(self, direction, tickdelta):
        if not is_centered(self.x, self.y, direction):
            return

        frame_time = tickdelta / TICKS_PER_FRAME
        step = MOVEMENT_SPEED * frame_time

        if direction == Direction.UP:
            if is_walkable(self.x, self.y - step - HALF_CELL_SIZE):
                self.y -= step
                self.x = clip_mid(self.x)
        elif direction == Direction.DOWN:
            if is_walkable(self.x, self.y + step + HALF_CELL_SIZE):
                self.y += step
                self.x = clip_mid(self.x)
        elif direction == Direction.LEFT:
            if is_walkable(self.x - step - HALF_CELL_SIZE, self.y):
                self.x -= step
                self.y = clip_mid(self.y)
        elif direction == Direction.RIGHT:
            if is_walkable(self.x + step + HALF_CELL_SIZE, self.y):
                self.x += step
                self.y = clip_mid(self.y)

        print(
            "=",
            self.x,
            self.y,
            "|",
            self.x // CELL_SIZE,
            self.y // CELL_SIZE,
            "|",
            self.x % CELL_SIZE,
            self.y % CELL_SIZE,
        )


class Bomb(Entity):
    def __init__(self, x, y, delay=2000, explosion_range=1):
        super().__init__("Bomb", x, y)
        self.delay = delay
        self.explosion_range = explosion_range

    def update(self, tickdelta, ask_to_burn=None):
        self.delay -= tickdelta
        if self.delay < 0:
            print("Kaboom")

            j = int(self.x // CELL_SIZE)
            i = int(self.y // CELL_SIZE)

            if ask_to_burn is not None:
                ask_to_burn(i, j)
                ask_to_burn(i - 1, j)
                ask_to_burn(i + 1, j)
                ask_to_burn(i, j - 1)
                ask_to_burn(i, j + 1)

    def render(self, surface):
        pg.draw.circle(surface, "black", (self.x, self.y), HALF_CELL_SIZE)

        arc_rect = (
            self.x - HALF_CELL_SIZE,
            self.y - HALF_CELL_SIZE,
            CELL_SIZE,
            CELL_SIZE,
        )
        progress = max(0.0, self.delay / 2000.0)
        stop_angle = progress * 2 * math.pi

        if stop_angle > 0:
            pg.draw.arc(surface, "white", arc_rect, 0, stop_angle, width=3)
            print(self.x, self.y)


class Enemy(Entity):
    def __init__(self, name, x, y, direction=None):
        super().__init__(name, x, y)
        if direction is None:
            direction = random.choice(list(Direction))
        self.direction = direction

    def move(self, tickdelta, direction=None):       
        old_x = self.x
        old_y = self.y

        frame_time = tickdelta / TICKS_PER_FRAME
        step = MOVEMENT_SPEED * frame_time

        if self.direction == Direction.UP:
            if is_walkable(self.x, self.y - step - HALF_CELL_SIZE):
                self.y -= step
                self.x = clip_mid(self.x)
        elif self.direction == Direction.DOWN:
            if is_walkable(self.x, self.y + step + HALF_CELL_SIZE):
                self.y += step
                self.x = clip_mid(self.x)
        elif self.direction == Direction.LEFT:
            if is_walkable(self.x - step - HALF_CELL_SIZE, self.y):
                self.x -= step
                self.y = clip_mid(self.y)
        elif self.direction == Direction.RIGHT:
            if is_walkable(self.x + step + HALF_CELL_SIZE, self.y):
                self.x += step
                self.y = clip_mid(self.y)
        
        valid_direction = []
        for d in Direction:
            if d == Direction.UP and is_walkable(self.x, self.y - step - HALF_CELL_SIZE):
                valid_direction.append(d)
            elif d == Direction.DOWN and is_walkable(self.x, self.y + step + HALF_CELL_SIZE):
                valid_direction.append(d)
            elif d == Direction.LEFT and is_walkable(self.x - step - HALF_CELL_SIZE, self.y):
                valid_direction.append(d)
            elif d == Direction.RIGHT and is_walkable(self.x + step + HALF_CELL_SIZE, self.y):
                valid_direction.append(d)

        if self.direction not in valid_direction:
            abs(self.x - old_x) < 0.001 and abs(self.y - old_y) < 0.001
            self.direction = random.choice(valid_direction)

    def render(self, surface):
        pg.draw.circle(surface, "blue", (self.x, self.y), HALF_CELL_SIZE)


class Game:
    def __init__(self):
        self.finished = False
        self.bombs = []
        self.enemys = []
        self.player = Character("Bomberman", 84, 84)  # Центр клетки (1, 1)

        destructive_list = []
        for i in range(11):
            for j in range(15):
                if LEVEL_MAP[i][j] == 9:
                    if random.random() > 0.9:
                        LEVEL_MAP[i][j] = 2
                        destructive_list.append((i, j))
                    else:
                        LEVEL_MAP[i][j] = -1

        if destructive_list:
            self.exit_i, self.exit_j = random.choice(destructive_list)
        else:
            self.exit_i, self.exit_j = 9, 13
            LEVEL_MAP[self.exit_i][self.exit_j] = -3
        print(self.exit_i, self.exit_j)

        spawn_list = []
        player_i = int(self.player.y // CELL_SIZE)
        player_j = int(self.player.x // CELL_SIZE)
        for i in range(11):
            for j in range(15):
                center_x = int(j * CELL_SIZE + HALF_CELL_SIZE)
                center_y = int(i * CELL_SIZE + HALF_CELL_SIZE)
                if is_walkable(center_x, center_y) and (i, j) != (
                    player_i,
                    player_j,
                ):
                    spawn_list.append((i, j))

        enemy_count = int(input("Amount of enemy: "))
        for _ in range(enemy_count):
            if spawn_list:
                spawn_i, spawn_j = random.choice(spawn_list)
                spawn_x = spawn_j * CELL_SIZE + HALF_CELL_SIZE
                spawn_y = spawn_i * CELL_SIZE + HALF_CELL_SIZE

                self.enemys.append(Enemy("Enemy", spawn_x, spawn_y))
                spawn_list.remove((spawn_i, spawn_j))

    def process(self, events, tickdelta):
        if self.finished:
            return

        keys = pg.key.get_pressed()

        if keys[pg.K_w]:
            self.player.move(Direction.UP, tickdelta)
        elif keys[pg.K_s]:
            self.player.move(Direction.DOWN, tickdelta)
        elif keys[pg.K_d]:
            self.player.move(Direction.RIGHT, tickdelta)
        elif keys[pg.K_a]:
            self.player.move(Direction.LEFT, tickdelta)

        for enemy in self.enemys:
            enemy.move(tickdelta)

        player_cell = (int(self.player.y // CELL_SIZE), int(self.player.x // CELL_SIZE))

        for enemy in self.enemys:
            enemy_cell = (int(enemy.y // CELL_SIZE), int(enemy.x // CELL_SIZE))
            if enemy_cell == player_cell:
                self.finished = True

        if keys[pg.K_e]:
            new_bomb = Bomb(clip_mid(self.player.x), clip_mid(self.player.y))
            self.bombs.append(new_bomb)

        j = int(self.player.x // CELL_SIZE)
        i = int(self.player.y // CELL_SIZE)
        if LEVEL_MAP[i][j] == -3:
            self.finished = True

        # Итерируемся по копии списка, чтобы безопасно удалять взорванные бомбы
        for bomb in self.bombs[:]:
            bomb.update(tickdelta, self.burn_tile)
            if bomb.delay < 0:
                self.bombs.remove(bomb)

    def burn_tile(self, i, j):
        cell_type = LEVEL_MAP[i][j]
        player_j = self.player.x // CELL_SIZE
        player_i = self.player.y // CELL_SIZE

        if cell_type == 2:
            if i == self.exit_i and j == self.exit_j:
                LEVEL_MAP[i][j] = -3
            else:
                LEVEL_MAP[i][j] = -1

        if player_j == j and player_i == i:
            self.finished = True

        print("burning tile", i, j, "|", player_j, player_i)

    def render(self):
        surface = draw_map(LEVEL_MAP)

        pg.draw.circle(
            surface,
            "red",
            (self.player.x, self.player.y),
            HALF_CELL_SIZE,
        )

        for enemy in self.enemys:
            enemy.render(surface)

        for bomb in self.bombs:
            bomb.render(surface)

        return surface

screen = pg.display.set_mode((15 * CELL_SIZE, 11 * CELL_SIZE))
running = True
game = Game()
tick = pg.time.get_ticks()

while running and not game.finished:
    new_tick = pg.time.get_ticks()
    tick, tickdelta = update_time(tick, new_tick)

    events = pg.event.get()
    for event in events:
        if event.type == pg.QUIT:
            running = False

    screen.fill("orange")
    game.process(events, tickdelta)
    rendered = game.render()
    screen.blit(rendered, (0, 0))

    pg.display.flip()

pg.quit()