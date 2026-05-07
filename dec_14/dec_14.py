from dataclasses import dataclass
import sys
from typing import Final, Generator, Self, TypeAlias


def sign(x: int) -> int:
    if x == 0:
        return 0
    return +1 if x > 0 else -1


@dataclass(frozen=True, match_args=False, slots=True)
class Point:
    x: int
    y: int

    @classmethod
    def parse(cls, point_string: str) -> Self:
        x, y = map(int, point_string.strip().split(','))
        return cls(x, y)

    def as_unit(self) -> Self:
        if self.x != 0 and self.y == 0:
            return self.__class__(sign(self.x), 0)
        if self.x == 0 and self.y != 0:
            return self.__class__(0, sign(self.y))
        raise ValueError(f'as_unit method called on {self!r}')

    def __add__(self, other: Self) -> Self:
        return self.__class__(self.x + other.x, self.y + other.y)

    def __neg__(self) -> Self:
        return self.__class__(-self.x, -self.y)

    def __sub__(self, other: Self) -> Self:
        return self + -other

    def __iadd__(self, other: Self) -> Self:
        return self + other


Path: TypeAlias = list[Point]


def parse_scan(scan_string: str) -> list[Path]:
    paths: list[Path] = []
    for path_string in scan_string.strip().split('\n'):
        path: Path = list(map(Point.parse, path_string.strip().split('->')))
        paths.append(path)
    return paths


Line: TypeAlias = tuple[Point, Point]


def iter_path_lines(path: Path) -> Generator[Line, None, None]:
    assert len(path) >= 2
    for i in range(1, len(path)):
        line: Line = (path[i - 1], path[i])
        yield line


Tile: TypeAlias = str


ROCK_TILE: Final[Tile] = '#'
AIR_TILE: Final[Tile] = '.'
SOURCE_TILE: Final[Tile] = '+'
SAND_TILE: Final[Tile] = 'o'


DOWN: Final[Point] = Point(0, +1)
DOWN_LEFT: Final[Point] = Point(-1, +1)
DOWN_RIGHT: Final[Point] = Point(+1, +1)


class SandSimulation:

    def __init__(self, source: Point, rock_paths: list[Path]) -> None:
        self.tiles: dict[Point, Tile] = {}
        self.source: Point = source
        self.abyss_y: int = source.y + 1
        self._setup(rock_paths)

    def _setup(self, rock_paths: list[Path]) -> None:
        self.set(self.source, SOURCE_TILE)
        for rock_path in rock_paths:
            for point_a, point_b in iter_path_lines(rock_path):
                displacement = point_b - point_a
                unit_step = displacement.as_unit()
                put_rock_here = point_a
                while put_rock_here != point_b + unit_step:
                    self.set(put_rock_here, ROCK_TILE)
                    put_rock_here += unit_step

    def get(self, point: Point) -> Tile:
        try:
            return self.tiles[point]
        except KeyError:
            return AIR_TILE

    def set(self, point: Point, tile: Tile) -> None:
        self.tiles[point] = tile
        if tile == AIR_TILE:
            del self.tiles[point]
        else:
            self.abyss_y = max(self.abyss_y, point.y + 1)

    def _find_limits(self) -> tuple[Point, Point]:
        x_min, x_max = self.source.x, self.source.x
        y_min, y_max = self.source.y, self.source.y
        for point in self.tiles:
            x_min = min(x_min, point.x)
            x_max = max(x_max, point.x)
            y_min = min(y_min, point.y)
            y_max = max(y_max, point.y)
        top_left = Point(x_min, y_min)
        bottom_right = Point(x_max, y_max)
        return top_left, bottom_right

    def __str__(self) -> str:
        top_left, bottom_right = self._find_limits()
        border = 1
        y_range = range(top_left.y - border, bottom_right.y + border + 1)
        x_range = range(top_left.x - border, bottom_right.x + border + 1)
        rows: list[str] = []
        for y in y_range:
            row_chars: list[Tile] = []
            for x in x_range:
                ch = self.get(Point(x, y))
                row_chars.append(ch)
            rows.append(''.join(row_chars))
        return '\n'.join(rows)

    def add_sand_once(self) -> bool:
        sand = self.source
        while True:
            if sand.y > self.abyss_y:
                return False  # Fell into the abyss
            if self.get(sand + DOWN) not in (ROCK_TILE, SAND_TILE):
                sand += DOWN
            elif self.get(sand + DOWN_LEFT) not in (ROCK_TILE, SAND_TILE):
                sand += DOWN_LEFT
            elif self.get(sand + DOWN_RIGHT) not in (ROCK_TILE, SAND_TILE):
                sand += DOWN_RIGHT
            else:
                break  # Can't move any more
        self.set(sand, SAND_TILE)
        return True  # Sand came to rest

    def add_sand_until_abyss(self) -> None:
        while True:
            sand_came_to_rest = self.add_sand_once()
            if not sand_came_to_rest:
                return

    def count_tiles(self, tile: Tile) -> int:
        assert tile != AIR_TILE  # There are an infinite number of air tiles
        count = sum(1 for t in self.tiles.values() if t == tile)
        return count


SOURCE_POINT: Final[Point] = Point.parse('500,0')


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        rock_paths = parse_scan(f.read())
    sand_sim = SandSimulation(SOURCE_POINT, rock_paths)
    sand_sim.add_sand_until_abyss()
    resting_units_of_sand = sand_sim.count_tiles(SAND_TILE)
    # print(sand_sim)
    print('part 1:', resting_units_of_sand)


class SandSimulation2(SandSimulation):

    def __init__(self, source: Point, rock_paths: list[Path]) -> None:
        super().__init__(source, rock_paths)
        self.floor_y = self.abyss_y + 1

    def get(self, point: Point) -> Tile:
        if point.y >= self.floor_y:
            return ROCK_TILE  # Add the floor
        return super().get(point)

    def add_sand_until_blocked(self) -> None:
        while True:
            sand_came_to_rest = self.add_sand_once()
            assert sand_came_to_rest
            if self.get(self.source) == SAND_TILE:
                return


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        rock_paths = parse_scan(f.read())
    sand_sim = SandSimulation2(SOURCE_POINT, rock_paths)
    sand_sim.add_sand_until_blocked()
    resting_units_of_sand = sand_sim.count_tiles(SAND_TILE)
    # print(sand_sim)
    print('part 2:', resting_units_of_sand)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
