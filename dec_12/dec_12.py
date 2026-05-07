from collections import defaultdict
from dataclasses import dataclass
import sys
from typing import Final, Generator, Self, TypeAlias


LOWEST_CH: Final[str] = 'a'
HIGHEST_CH: Final[str] = 'z'

START_CH: Final[str] = 'S'
END_CH: Final[str] = 'E'


Heightmap: TypeAlias = list[list[str]]


def parse_heightmap(heightmap_string: str) -> Heightmap:
    heightmap: Heightmap = []
    for line in heightmap_string.strip().split('\n'):
        row = list(line.strip())
        heightmap.append(row)

    row_lengths = {len(row) for row in heightmap}
    assert len(row_lengths) == 1

    return heightmap


@dataclass(frozen=True, match_args=False, slots=True)
class Point:
    r: int  # Row number
    c: int  # Column number

    def __add__(self, other: Self) -> Self:
        return self.__class__(self.r + other.r, self.c + other.c)


def locate_start_and_end(heightmap: Heightmap) -> tuple[Point, Point]:
    start, end = None, None

    for r, row in enumerate(heightmap):
        for c, elevation_ch in enumerate(row):

            if start is None and elevation_ch == START_CH:
                start = Point(r, c)
            if end is None and elevation_ch == END_CH:
                end = Point(r, c)

    assert start is not None and end is not None
    return start, end


def get_elevation(heightmap: Heightmap, point: Point) -> int | None:
    n_rows, n_cols = len(heightmap), len(heightmap[0])
    if point.r not in range(n_rows) or point.c not in range(n_cols):
        return None

    elevation_ch = heightmap[point.r][point.c]

    if LOWEST_CH <= elevation_ch <= HIGHEST_CH:
        return ord(elevation_ch) - ord(LOWEST_CH)

    if elevation_ch == START_CH:
        return ord(LOWEST_CH) - ord(LOWEST_CH)
    if elevation_ch == END_CH:
        return ord(HIGHEST_CH) - ord(LOWEST_CH)

    raise ValueError(f'found bad elevation char: {elevation_ch!r}')


DIRECTIONS: Final[frozenset[Point]] = frozenset([
    Point(+1, 0), Point(-1, 0),
    Point(0, +1), Point(0, -1),
])


def iter_neighbors(
    heightmap: Heightmap, my_point: Point
) -> Generator[Point, None, None]:
    my_elevation = get_elevation(heightmap, my_point)
    assert my_elevation is not None

    for direction in DIRECTIONS:
        adjacent_point = my_point + direction
        point_elevation = get_elevation(heightmap, adjacent_point)

        if point_elevation is None:
            continue
        if point_elevation <= my_elevation + 1:
            yield adjacent_point


def city_block_distance(point_1: Point, point_2: Point) -> int:
    return abs(point_1.r - point_2.r) + abs(point_1.c - point_2.c)


INFINITY: Final[float] = float('+inf')


def find_shortest_route_length(
    heightmap: Heightmap, start: Point, end: Point
) -> int:
    """Try using the A* algorithm to find the shortest path length."""
    # The open set contains all points currently under consideration
    open_set: set[Point] = {start}

    # A point's g score is the currently known shortest path to it from start
    g_score: defaultdict[Point, int | float] = defaultdict(lambda: INFINITY)
    g_score[start] = 0

    # A point's f score is an estimate of how long a path from start to end
    # will be if that path goes through it
    f_score: defaultdict[Point, int | float] = defaultdict(lambda: INFINITY)
    f_score[start] = city_block_distance(start, end)

    while len(open_set) > 0:

        # Find the open set point with the lowest estimated distance to end
        current = min(open_set, key=lambda point: f_score[point])
        if current == end:
            route_length = g_score[end]
            assert isinstance(route_length, int)
            return route_length
        open_set.remove(current)

        # Add neighbors of current point to consideration
        neighbor_distance = 1  # All neighbors are 1 step away
        for neighbor in iter_neighbors(heightmap, current):
            new_g_score = g_score[current] + neighbor_distance
            if new_g_score < g_score[neighbor]:
                g_score[neighbor] = new_g_score
                f_score[neighbor] = (
                    new_g_score + city_block_distance(neighbor, end)
                )
                open_set.add(neighbor)

    raise RuntimeError('failed to find a route from start to end')


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        heightmap = parse_heightmap(f.read())
    start, end = locate_start_and_end(heightmap)
    fewest_steps = find_shortest_route_length(heightmap, start, end)
    print('part 1:', fewest_steps)


def locate_starting_points_and_end(
    heightmap: Heightmap
) -> tuple[set[Point], Point]:
    end: Point | None = None
    starting_points: set[Point] = set()

    for r, row in enumerate(heightmap):
        for c, elevation_ch in enumerate(row):

            if end is None and elevation_ch == END_CH:
                end = Point(r, c)
            if elevation_ch in (LOWEST_CH, START_CH):
                starting_points.add(Point(r, c))

    assert end is not None and len(starting_points) > 0
    return starting_points, end


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        heightmap = parse_heightmap(f.read())
    starting_points, end = locate_starting_points_and_end(heightmap)
    best_fewest_steps: int | float = INFINITY
    for start in starting_points:
        try:
            fewest_steps = find_shortest_route_length(heightmap, start, end)
        except RuntimeError as e:
            assert e.args == ('failed to find a route from start to end',)
            fewest_steps = INFINITY
        best_fewest_steps = min(best_fewest_steps, fewest_steps)
    assert isinstance(best_fewest_steps, int)
    print('part 2:', best_fewest_steps)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
