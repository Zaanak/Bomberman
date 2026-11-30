from enum import Enum
import math
import random
import pygame as pg

# Инициализация игры
pg.init()

# Константы игры
CELL_SIZE = 56
HALF_CELL_SIZE = CELL_SIZE // 2
MAP_ROWS = 11
MAP_COLS = 15

# Карта уровня: 1 - стены, 2 - разрушаемые блоки, -1 - где можно ходить,
# -3 - выход, 9 - место для генерации разрушаемых блоков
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


class Direction(Enum):
    """Направления движения (привязаны к клавишам WASD)."""
    UP = pg.K_w
    DOWN = pg.K_s
    LEFT = pg.K_a
    RIGHT = pg.K_d


def clip_mid(coord):
    """Выравнивание координаты в пикселях по центру клетки."""
    cell = coord // CELL_SIZE
    return cell * CELL_SIZE + HALF_CELL_SIZE


def is_centered(x, y, direction):
    """Проверка, находится ли объект достаточно близко к центру клетки для поворота."""
    if direction in (Direction.UP, Direction.DOWN):
        return abs(x % CELL_SIZE - HALF_CELL_SIZE) < 10
    if direction in (Direction.LEFT, Direction.RIGHT):
        return abs(y % CELL_SIZE - HALF_CELL_SIZE) < 10
    return False


def is_walkable(x, y):
    """Проверка, можно ли пройти по координатам в пикселях (x, y)."""
    j = x // CELL_SIZE
    i = y // CELL_SIZE
    return LEVEL_MAP[i][j] <= 0


def draw_map(level_map):
    """Создание графического холста (Surface) для всей карты уровня."""
    surface = pg.Surface(
        (MAP_COLS * CELL_SIZE, MAP_ROWS * CELL_SIZE),
        flags=pg.SRCALPHA,
    )

    for i in range(MAP_ROWS):
        for j in range(MAP_COLS):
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
    """Подсчет дельты времени между кадрами."""
    return new_tick, new_tick - tick


class Entity:
    """Базовый класс для любых объектов на карте (координаты x, y в пикселях)."""

    def __init__(self, name, x, y):
        self.name = name
        self.x = x
        self.y = y


class Character(Entity):
    """Класс персонажа."""

    def move(self, direction):
        if not is_centered(self.x, self.y, direction):
            return

        if direction == Direction.UP:
            if is_walkable(self.x, self.y - 1 - HALF_CELL_SIZE):
                self.y -= 1
                self.x = clip_mid(self.x)
        elif direction == Direction.DOWN:
            if is_walkable(self.x, self.y + 1 + HALF_CELL_SIZE):
                self.y += 1
                self.x = clip_mid(self.x)
        elif direction == Direction.LEFT:
            if is_walkable(self.x - 1 - HALF_CELL_SIZE, self.y):
                self.x -= 1
                self.y = clip_mid(self.y)
        elif direction == Direction.RIGHT:
            if is_walkable(self.x + 1 + HALF_CELL_SIZE, self.y):
                self.x += 1
                self.y = clip_mid(self.y)

        print(
            "=", self.x, self.y,
            "|", self.x // CELL_SIZE, self.y // CELL_SIZE,
            "|", self.x % CELL_SIZE, self.y % CELL_SIZE,
        )


class Bomb(Entity):
    """Класс бомбы."""

    def __init__(self, x, y, delay=2000, bomb_range=1):
        super().__init__("Bomb", x, y)
        self.delay = delay
        self.range = bomb_range

    def update(self, tickdelta, ask_to_burn=None):
        """Обновление таймера бомбы каждый кадр."""
        self.delay -= tickdelta
        if self.delay < 0:
            print("Kaboom")

            j = self.x // CELL_SIZE
            i = self.y // CELL_SIZE

            if ask_to_burn is not None:
                ask_to_burn(i, j)
                ask_to_burn(i - 1, j)
                ask_to_burn(i + 1, j)
                ask_to_burn(i, j - 1)
                ask_to_burn(i, j + 1)

    def render(self, surface):
        """Отрисовка бомбы и таймера-дуги."""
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


class Enemy(Entity):
    """Класс врага."""

    def __init__(self, name, x, y, direction=None):
        super().__init__(name, x, y)
        self.direction = direction if direction is not None else random.choice(list(Direction))

    def move(self):
        old_x = self.x
        old_y = self.y

        if self.direction == Direction.UP:
            if is_walkable(self.x, self.y - 1 - HALF_CELL_SIZE):
                self.y -= 1
                self.x = clip_mid(self.x)
        elif self.direction == Direction.DOWN:
            if is_walkable(self.x, self.y + 1 + HALF_CELL_SIZE):
                self.y += 1
                self.x = clip_mid(self.x)
        elif self.direction == Direction.LEFT:
            if is_walkable(self.x - 1 - HALF_CELL_SIZE, self.y):
                self.x -= 1
                self.y = clip_mid(self.y)
        elif self.direction == Direction.RIGHT:
            if is_walkable(self.x + 1 + HALF_CELL_SIZE, self.y):
                self.x += 1
                self.y = clip_mid(self.y)

        if self.x == old_x and self.y == old_y:
            self.direction = random.choice(list(Direction))

    def render(self, surface):
        pg.draw.circle(surface, "blue", (self.x, self.y), HALF_CELL_SIZE)


class Game:
    """Главный класс игры, управляющий логикой и отрисовкой."""

    def __init__(self):
        self.finished = False
        self.bombs = []
        self.player = Character("Bomberman", 84, 84)

        # Генерация разрушаемых блоков (9 заменяем на 2 или -1)
        destructive_list = []
        for i in range(MAP_ROWS):
            for j in range(MAP_COLS):
                if LEVEL_MAP[i][j] == 9:
                    if random.random() > 0.9:
                        LEVEL_MAP[i][j] = 2
                        destructive_list.append((i, j))
                    else:
                        LEVEL_MAP[i][j] = -1

        # Определение тайла выхода (exit_i — строка, exit_j — столбец)
        if destructive_list:
            self.exit_i, self.exit_j = random.choice(destructive_list)
        else:
            self.exit_i, self.exit_j = 9, 13
            LEVEL_MAP[self.exit_i][self.exit_j] = -3

        print(self.exit_i, self.exit_j)

        # Поиск свободных тайлов для спавна врага
        player_j = self.player.x // CELL_SIZE
        player_i = self.player.y // CELL_SIZE

        spawn_tiles = []
        for i in range(MAP_ROWS):
            for j in range(MAP_COLS):
                tile_center_x = j * CELL_SIZE + HALF_CELL_SIZE
                tile_center_y = i * CELL_SIZE + HALF_CELL_SIZE
                if is_walkable(tile_center_x, tile_center_y) and (i, j) != (player_i, player_j):
                    spawn_tiles.append((i, j))

        if spawn_tiles:
            spawn_i, spawn_j = random.choice(spawn_tiles)
            spawn_x = spawn_j * CELL_SIZE + HALF_CELL_SIZE
            spawn_y = spawn_i * CELL_SIZE + HALF_CELL_SIZE
        else:
            spawn_x = 13 * CELL_SIZE + HALF_CELL_SIZE
            spawn_y = 9 * CELL_SIZE + HALF_CELL_SIZE

        self.enemy = Enemy("Enemy", spawn_x, spawn_y)

    def process(self, events, tickdelta):
        if self.finished:
            return

        keys = pg.key.get_pressed()

        # Движение игрока
        if keys[pg.K_w]:
            self.player.move(Direction.UP)
        elif keys[pg.K_s]:
            self.player.move(Direction.DOWN)
        elif keys[pg.K_d]:
            self.player.move(Direction.RIGHT)
        elif keys[pg.K_a]:
            self.player.move(Direction.LEFT)

        self.enemy.move()

        # Установка бомбы по нажатию клавиши 'E'
        if keys[pg.K_e]:
            new_bomb = Bomb(clip_mid(self.player.x), clip_mid(self.player.y))
            self.bombs.append(new_bomb)

        # Проверка, наступил ли игрок на финиш
        player_j = self.player.x // CELL_SIZE
        player_i = self.player.y // CELL_SIZE
        if LEVEL_MAP[player_i][player_j] == -3:
            self.finished = True

        # Обновление таймеров бомб (итерируемся по копии списка для безопасного удаления)
        for bomb in self.bombs[:]:
            bomb.update(tickdelta, self.burn_tile)
            if bomb.delay < 0:
                self.bombs.remove(bomb)

    def burn_tile(self, i, j):
        """Логика взрыва тайла (i, j) и проверки гибели игрока."""
        cell_type = LEVEL_MAP[i][j]

        player_j = self.player.x // CELL_SIZE
        player_i = self.player.y // CELL_SIZE

        if cell_type == 2:
            if i == self.exit_i and j == self.exit_j:
                LEVEL_MAP[i][j] = -3
            else:
                LEVEL_MAP[i][j] = -1

        if player_i == i and player_j == j:
            self.finished = True

        print("burning tile", i, j, "|", player_i, player_j)

    def render(self):
        """Сборка всей графики кадра в единый холст."""
        surface = draw_map(LEVEL_MAP)
        pg.draw.circle(surface, "red", (self.player.x, self.player.y), HALF_CELL_SIZE)
        self.enemy.render(surface)

        for bomb in self.bombs:
            bomb.render(surface)

        return surface


def main():
    screen = pg.display.set_mode((MAP_COLS * CELL_SIZE, MAP_ROWS * CELL_SIZE))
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


if __name__ == "__main__":
    main()