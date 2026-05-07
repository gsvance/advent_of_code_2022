from collections.abc import Iterator
from dataclasses import dataclass
import sys
from typing import Final, NamedTuple, Self


@dataclass(frozen=True, match_args=False, slots=True)
class Point:
    x: int  # Left wall is x=0, to the right is +x
    y: int  # Floor is y=0, upwards is +y

    def __add__(self, other: Self) -> Self:
        return self.__class__(self.x + other.x, self.y + other.y)

    def __neg__(self) -> Self:
        return self.__class__(-self.x, -self.y)

    def __sub__(self, other: Self) -> Self:
        return self + -other

    def __iadd__(self, other: Self) -> Self:
        return self + other


ROCK_CHAR: Final[str] = '#'
EMPTY_CHAR: Final[str] = '.'


@dataclass(init=False, repr=False, frozen=True, match_args=False, slots=True)
class RockShape:
    points: tuple[Point]

    def __init__(self, points: list[Point]) -> None:
        x_min = min(point.x for point in points)
        y_min = min(point.y for point in points)
        new_points = [point - Point(x_min, y_min) for point in points]
        new_points.sort(key=lambda point: (point.y, point.x))
        object.__setattr__(self, 'points', tuple(new_points))

    @classmethod
    def parse(cls, ascii_art_shape: str) -> Self:
        points: list[Point] = []
        for index, line in enumerate(ascii_art_shape.strip().split('\n')):
            y = -index
            for x, ch in enumerate(line.strip()):
                if ch == ROCK_CHAR:
                    points.append(Point(x, y))
        return cls(points)

    def __str__(self) -> str:
        x_max = max(point.x for point in self.points)
        y_max = max(point.y for point in self.points)
        text_lines: list[str] = []
        for y in reversed(range(y_max + 1)):
            line_chars: list[str] = []
            for x in range(x_max + 1):
                if Point(x, y) in self.points:
                    line_chars.append(ROCK_CHAR)
                else:
                    line_chars.append(EMPTY_CHAR)
            text_lines.append(''.join(line_chars))
        return '\n'.join(text_lines)

    def __repr__(self) -> str:
        return f'{self.__class__.__name__}({str(self)!r})'


ROCK_SHAPES_STRING: Final[str] = '''

####

.#.
###
.#.

..#
..#
###

#
#
#
#

##
##

'''

ROCK_SHAPES: Final[tuple[RockShape, ...]] = tuple(map(
    RockShape.parse, ROCK_SHAPES_STRING.strip().split('\n\n')
))


@dataclass(match_args=False, slots=True)
class Rock:
    lower_left: Point
    shape: RockShape

    def iter_points(self) -> Iterator[Point]:
        for point in self.shape.points:
            yield self.lower_left + point

    def move(self, point: Point) -> None:
        self.lower_left += point


JET_PUSHES: Final[dict[str, Point]] = {
    '<': Point(-1, 0),
    '>': Point(+1, 0),
}


def parse_jet_pattern(jets_string: str) -> tuple[Point, ...]:
    return tuple(JET_PUSHES[ch] for ch in jets_string.strip())


CORNER_CHAR: Final[str] = '+'
FLOOR_CHAR: Final[str] = '-'
WALL_CHAR: Final[str] = '|'

GRAVITY: Final[Point] = Point(0, -1)


class Chamber:

    def __init__(self, width: int, jet_pattern: tuple[Point, ...]) -> None:
        self.width: int = width
        self.jet_pattern: tuple[Point, ...] = jet_pattern

        self.tiles: dict[Point, str] = {}
        self.time: int = 0
        self.y_max: int = self.floor

    def __str__(self) -> str:
        headroom = 1
        text_lines: list[str] = []
        for y in reversed(range(self.floor, self.y_max + headroom + 1)):
            line_chars: list[str] = []
            for x in range(self.left_wall, self.right_wall + 1):
                if y == self.floor:
                    if x in (self.left_wall, self.right_wall):
                        line_chars.append(CORNER_CHAR)
                    else:
                        line_chars.append(FLOOR_CHAR)
                elif x in (self.left_wall, self.right_wall):
                    line_chars.append(WALL_CHAR)
                else:
                    line_chars.append(self.get(Point(x, y)))
            text_lines.append(''.join(line_chars))
        return '\n'.join(text_lines)

    @property
    def left_wall(self) -> int:
        return 0

    @property
    def right_wall(self) -> int:
        return self.left_wall + self.width + 1

    @property
    def floor(self) -> int:
        return 0

    def get(self, point: Point) -> str:
        if not self.left_wall < point.x < self.right_wall:
            return ROCK_CHAR
        if point.y <= self.floor:
            return ROCK_CHAR
        return self.tiles.get(point, EMPTY_CHAR)

    def get_jet_push(self) -> Point:
        index = self.time % len(self.jet_pattern)
        push = self.jet_pattern[index]
        self.time += 1
        return push

    def has_collision(self, rock: Rock) -> bool:
        for point in rock.iter_points():
            if self.get(point) == ROCK_CHAR:
                return True
        return False

    def settle_rock(self, rock: Rock) -> None:
        for point in rock.iter_points():
            self.tiles[point] = ROCK_CHAR

    def drop_rock(self, rock: Rock) -> None:
        rock.move(Point(+1, self.y_max + 1))
        assert not self.has_collision(rock)

        while True:

            push = self.get_jet_push()
            rock.move(push)
            if self.has_collision(rock):
                rock.move(-push)

            rock.move(GRAVITY)
            if self.has_collision(rock):
                rock.move(-GRAVITY)
                break

        self.settle_rock(rock)
        new_y_max = max(point.y for point in rock.iter_points())
        self.y_max = max(self.y_max, new_y_max)


CHAMBER_WIDTH: Final[int] = 7

ROCK_LEFT_POSITION: Final[int] = 2
ROCK_UP_POSITION: Final[int] = 3

NUM_ROCKS_STOPPED: Final[int] = 2022


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        jet_pattern = parse_jet_pattern(f.read())
    chamber = Chamber(CHAMBER_WIDTH, jet_pattern)
    for i in range(NUM_ROCKS_STOPPED):
        rock_shape = ROCK_SHAPES[i % len(ROCK_SHAPES)]
        rock_position = Point(ROCK_LEFT_POSITION, ROCK_UP_POSITION)
        chamber.drop_rock(Rock(rock_position, rock_shape))
    tower_height = chamber.y_max
    print('part 1:', tower_height)


class Chamber2(Chamber):

    def column_depths(self) -> tuple[int, ...]:
        depths: list[int] = []
        for x in range(self.left_wall + 1, self.right_wall):
            dy = 0
            while self.get(Point(x, self.y_max - dy)) != ROCK_CHAR:
                dy += 1
            depths.append(dy)
        return tuple(depths)


class HashableState(NamedTuple):
    i_modded: int
    time_modded: int
    col_depths: tuple[int, ...]


class SavedData(NamedTuple):
    i: int
    y_max: int


NUM_ROCKS_STOPPED_2: Final[int] = 1_000_000_000_000


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        jet_pattern = parse_jet_pattern(f.read())
    chamber = Chamber2(CHAMBER_WIDTH, jet_pattern)
    cycle_memo: dict[HashableState, SavedData] = {}
    i = 0
    while True:
        rock_shape = ROCK_SHAPES[i % len(ROCK_SHAPES)]
        rock_position = Point(ROCK_LEFT_POSITION, ROCK_UP_POSITION)
        chamber.drop_rock(Rock(rock_position, rock_shape))
        i += 1
        state = HashableState(
            i_modded=i % len(ROCK_SHAPES),
            time_modded=chamber.time % len(chamber.jet_pattern),
            col_depths=chamber.column_depths(),
        )
        if state in cycle_memo:
            break
        cycle_memo[state] = SavedData(i=i, y_max=chamber.y_max)
    period = i - cycle_memo[state].i
    delta_y_max = chamber.y_max - cycle_memo[state].y_max
    more_periods = (NUM_ROCKS_STOPPED_2 - i) // period
    i += more_periods * period
    extra_y_max = more_periods * delta_y_max
    while i < NUM_ROCKS_STOPPED_2:
        rock_shape = ROCK_SHAPES[i % len(ROCK_SHAPES)]
        rock_position = Point(ROCK_LEFT_POSITION, ROCK_UP_POSITION)
        chamber.drop_rock(Rock(rock_position, rock_shape))
        i += 1
    tower_height = chamber.y_max + extra_y_max
    print('part 2:', tower_height)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
