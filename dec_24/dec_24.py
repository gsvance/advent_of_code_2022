from dataclasses import dataclass
import sys
from typing import Final, Self


WALL: Final[str] = '#'
CLEAR: Final[str] = '.'

UP: Final[str] = '^'
DOWN: Final[str] = 'v'
LEFT: Final[str] = '<'
RIGHT: Final[str] = '>'


@dataclass(frozen=True, match_args=False, slots=True)
class Vector:
    x: int  # Columns, right is +x
    y: int  # Rows, down is -y

    @classmethod
    def from_char(cls, char: str) -> Self:
        if char == UP:
            return cls(x=0, y=+1)
        if char == DOWN:
            return cls(x=0, y=-1)
        if char == LEFT:
            return cls(x=-1, y=0)
        if char == RIGHT:
            return cls(x=+1, y=0)
        raise ValueError(f'cannot convert {char!r} to a vector')

    def is_unit(self) -> bool:
        if abs(self.x) == 1:
            return self.y == 0
        if abs(self.y) == 1:
            return self.x == 0
        return False

    def __add__(self, other: Self) -> Self:
        return self.__class__(self.x + other.x, self.y + other.y)

    def __neg__(self) -> Self:
        return self.__class__(-self.x, -self.y)

    def __sub__(self, other: Self) -> Self:
        return self + -other


@dataclass(init=False, repr=False, frozen=True, match_args=False, slots=True)
class Spacetime:
    xy: Vector
    t: int

    def __init__(
        self, x_or_xy: int | Vector, y_or_t: int, t: int | None = None,
    ) -> None:
        if t is None:
            assert isinstance(x_or_xy, Vector)
            object.__setattr__(self, 'xy', x_or_xy)
            object.__setattr__(self, 't', y_or_t)
        else:
            assert isinstance(x_or_xy, int)
            object.__setattr__(self, 'xy', Vector(x_or_xy, y_or_t))
            object.__setattr__(self, 't', t)

    @property
    def x(self) -> int:
        return self.xy.x

    @property
    def y(self) -> int:
        return self.xy.y

    def __repr__(self) -> str:
        repr_parts: list[str] = [
            self.__class__.__name__, '(x=', repr(self.x), ', y=', repr(self.y),
            ', t=', repr(self.t), ')',
        ]
        return ''.join(repr_parts)

    def __add__(self, other: Self) -> Self:
        return self.__class__(self.xy + other.xy, self.t + other.t)


@dataclass(match_args=False, slots=True)
class Blizzard:
    p: Vector  # Position
    d: Vector  # Direction of motion

    def __post_init__(self) -> None:
        assert self.d.is_unit()

    def as_char(self) -> str:
        for char in (UP, DOWN, LEFT, RIGHT):
            if Vector.from_char(char) == self.d:
                return char
        raise ValueError(f'as_char() method failed for {self!r}')


class Valley:

    def __init__(self) -> None:
        self.walls: set[Vector] = set()
        self.blizzards: list[Blizzard] = []
        self.minute: int = 0
        self.safety: set[Spacetime] = set()

    def add_wall(self, position: Vector) -> None:
        assert self.minute == 0
        self.walls.add(position)

    def add_blizzard(self, position: Vector, direction: Vector) -> None:
        assert self.minute == 0
        blizzard = Blizzard(position, direction)
        self.blizzards.append(blizzard)

    @classmethod
    def parse(cls, valley_string: str) -> Self:
        valley = cls()
        for r, line in enumerate(valley_string.strip().split('\n')):
            y = -r
            for x, char in enumerate(line.strip()):
                if char == WALL:
                    valley.add_wall(Vector(x, y))
                elif char in (UP, DOWN, LEFT, RIGHT):
                    direction = Vector.from_char(char)
                    valley.add_blizzard(Vector(x, y), direction)
                elif char != CLEAR:
                    raise ValueError(f'unexpected char in string: {char!r}')
        return valley

    def rectangle_corners(self) -> tuple[Vector, Vector]:
        x_min = min(wall.x for wall in self.walls)
        x_max = max(wall.x for wall in self.walls)
        y_min = min(wall.y for wall in self.walls)
        y_max = max(wall.y for wall in self.walls)

        return Vector(x_min, y_min), Vector(x_max, y_max)

    def __str__(self) -> str:
        min_corner, max_corner = self.rectangle_corners()
        char_array: list[list[str]] = []

        for _y in range(min_corner.y, max_corner.y + 1):
            clear_row = [CLEAR] * (max_corner.x - min_corner.x + 1)
            char_array.append(clear_row)

        for wall in self.walls:
            r = max_corner.y - wall.y
            c = wall.x - min_corner.x
            char_array[r][c] = WALL

        for blizzard in self.blizzards:
            r = max_corner.y - blizzard.p.y
            c = blizzard.p.x - min_corner.x
            char_array[r][c] = blizzard.as_char()

        lines = [''.join(char_row) for char_row in char_array]
        return '\n'.join(lines)

    def update_safety(self) -> None:
        min_corner, max_corner = self.rectangle_corners()

        for y in range(min_corner.y, max_corner.y + 1):
            for x in range(min_corner.x, max_corner.x + 1):
                position = Vector(x, y)
                if position not in self.walls:
                    self.safety.add(Spacetime(position, self.minute))

        for blizzard in self.blizzards:
            self.safety.discard(Spacetime(blizzard.p, self.minute))

    def move_blizzards(self) -> None:
        for blizzard in self.blizzards:
            blizzard.p += blizzard.d
            if blizzard.p in self.walls:
                blizzard.p -= blizzard.d
                while blizzard.p not in self.walls:
                    blizzard.p -= blizzard.d
                blizzard.p += blizzard.d

    def advance_time(self) -> None:
        if self.minute == 0:
            self.update_safety()
        self.move_blizzards()
        self.minute += 1
        self.update_safety()

    def is_safe(self, spacetime: Spacetime) -> bool:
        while self.minute < spacetime.t or self.minute == 0:
            self.advance_time()
        return spacetime in self.safety

    def find_start_and_finish(self) -> tuple[Vector, Vector]:
        min_corner, max_corner = self.rectangle_corners()
        right = Vector.from_char(RIGHT)

        start = Vector(min_corner.x, max_corner.y)
        while start in self.walls:
            start += right

        finish = Vector(min_corner.x, min_corner.y)
        while finish in self.walls:
            finish += right

        return start, finish


def taxicab_distance(a: Vector, b: Vector) -> int:
    diff = b - a
    return abs(diff.x) + abs(diff.y)


SPACETIME_MOVES: Final[list[Spacetime]] = [
    Spacetime(Vector(0, 0), 1),  # Wait in place for 1 minute
    Spacetime(Vector.from_char(UP), 1),  # Move up for 1 minute
    Spacetime(Vector.from_char(DOWN), 1),  # Move down for 1 minute
    Spacetime(Vector.from_char(LEFT), 1),  # Move left for 1 minute
    Spacetime(Vector.from_char(RIGHT), 1),  # Move right for 1 minute
]


def find_spacetime_neighbors(
    valley: Valley, spacetime: Spacetime,
) -> list[Spacetime]:
    neighbors: list[Spacetime] = []
    for move in SPACETIME_MOVES:
        potential_neighbor = spacetime + move
        if valley.is_safe(potential_neighbor):
            neighbors.append(potential_neighbor)
    return neighbors


def quickly_navigate_blizzards(
    valley: Valley, start: Vector, finish: Vector, begin_time: int = 0
) -> int:
    begin = Spacetime(start, begin_time)
    assert valley.is_safe(begin)
    frontier: set[Spacetime] = {begin}
    estimate: dict[Spacetime, int] = {begin: taxicab_distance(start, finish)}

    while len(frontier) > 0:
        current = min(frontier, key=lambda st: estimate[st])
        if current.xy == finish:
            return current.t - begin_time
        frontier.remove(current)

        for neighbor in find_spacetime_neighbors(valley, current):
            if neighbor not in estimate:
                estimate[neighbor] = (
                    neighbor.t + taxicab_distance(neighbor.xy, finish)
                )
                frontier.add(neighbor)

    raise RuntimeError('failed to find any route from start to finish')


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        valley_string = f.read()
    valley = Valley.parse(valley_string)
    start, finish = valley.find_start_and_finish()
    fewest_minutes_required = quickly_navigate_blizzards(valley, start, finish)
    print('part 1:', fewest_minutes_required)


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        valley_string = f.read()
    valley = Valley.parse(valley_string)
    start, finish = valley.find_start_and_finish()
    fewest_minutes_required = quickly_navigate_blizzards(valley, start, finish)
    fewest_minutes_required += quickly_navigate_blizzards(
        valley, start=finish, finish=start, begin_time=fewest_minutes_required
    )
    fewest_minutes_required += quickly_navigate_blizzards(
        valley, start, finish, begin_time=fewest_minutes_required
    )
    print('part 2:', fewest_minutes_required)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
