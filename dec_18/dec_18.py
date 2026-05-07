from dataclasses import dataclass
from fractions import Fraction
import sys
from typing import Self


@dataclass(init=False, frozen=True, match_args=False, slots=True)
class Point:
    x: Fraction
    y: Fraction
    z: Fraction

    def __init__(
        self,
        x: int | Fraction,
        y: int | Fraction,
        z: int | Fraction,
    ) -> None:
        object.__setattr__(self, 'x', Fraction(x))
        object.__setattr__(self, 'y', Fraction(y))
        object.__setattr__(self, 'z', Fraction(z))

    @classmethod
    def parse(cls, point_string: str) -> Self:
        x_int, y_int, z_int = map(int, point_string.strip().split(','))
        return cls(x_int, y_int, z_int)

    def __add__(self, other: Self) -> Self:
        new_x = self.x + other.x
        new_y = self.y + other.y
        new_z = self.z + other.z
        return self.__class__(new_x, new_y, new_z)

    def __neg__(self) -> Self:
        return self.__class__(-self.x, -self.y, -self.z)

    def __sub__(self, other: Self) -> Self:
        return self + -other


@dataclass(init=False, frozen=True, match_args=False, slots=True)
class Cube:
    center: Point
    side_length: Fraction

    def __init__(self, center: Point, side_length: int | Fraction = 1) -> None:
        object.__setattr__(self, 'center', center)
        object.__setattr__(self, 'side_length', Fraction(side_length))
        assert self.side_length > Fraction(0)

    @classmethod
    def parse(cls, center_point_string: str) -> Self:
        return cls(Point.parse(center_point_string))

    def face_centers(self) -> frozenset[Point]:
        half_side_length = self.side_length * Fraction(1, 2)
        return frozenset({
            self.center + Point(half_side_length, 0, 0),
            self.center - Point(half_side_length, 0, 0),
            self.center + Point(0, half_side_length, 0),
            self.center - Point(0, half_side_length, 0),
            self.center + Point(0, 0, half_side_length),
            self.center - Point(0, 0, half_side_length),
        })


def parse_cubes(cubes_string: str) -> frozenset[Cube]:
    return frozenset(map(Cube.parse, cubes_string.strip().split('\n')))


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        cubes = parse_cubes(f.read())
    face_counters: dict[Point, int] = {}
    for cube in cubes:
        for face in cube.face_centers():
            face_counters[face] = face_counters.get(face, 0) + 1
    total_surface_area = sum(count == 1 for count in face_counters.values())
    print('part 1:', total_surface_area)


def cube_neighbors(cube: Cube) -> frozenset[Cube]:
    return frozenset(map(Cube, {
        cube.center + Point(cube.side_length, 0, 0),
        cube.center - Point(cube.side_length, 0, 0),
        cube.center + Point(0, cube.side_length, 0),
        cube.center - Point(0, cube.side_length, 0),
        cube.center + Point(0, 0, cube.side_length),
        cube.center - Point(0, 0, cube.side_length),
    }))


def surround_with_steam(
    obsidian_cubes: frozenset[Cube], border: int,
) -> frozenset[Cube]:
    assert len(obsidian_cubes) > 0
    assert border > 0

    x_min = min(cube.center.x for cube in obsidian_cubes) - border
    x_max = max(cube.center.x for cube in obsidian_cubes) + border
    y_min = min(cube.center.y for cube in obsidian_cubes) - border
    y_max = max(cube.center.y for cube in obsidian_cubes) + border
    z_min = min(cube.center.z for cube in obsidian_cubes) - border
    z_max = max(cube.center.z for cube in obsidian_cubes) + border

    steam_frontier: set[Cube] = {Cube(Point(x_min, y_min, z_min))}
    steam_filled: set[Cube] = set()

    while len(steam_frontier) > 0:
        steam_cube = steam_frontier.pop()
        for neighbor_cube in cube_neighbors(steam_cube):
            if not x_min <= neighbor_cube.center.x <= x_max:
                continue
            if not y_min <= neighbor_cube.center.y <= y_max:
                continue
            if not z_min <= neighbor_cube.center.z <= z_max:
                continue
            if neighbor_cube in obsidian_cubes:
                continue
            if neighbor_cube in steam_filled:
                continue
            steam_frontier.add(neighbor_cube)
        steam_filled.add(steam_cube)

    return frozenset(steam_filled)


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        obsidian_cubes = parse_cubes(f.read())
    obsidian_face_counters: dict[Point, int] = {}
    for obsidian_cube in obsidian_cubes:
        for obsidian_face in obsidian_cube.face_centers():
            obsidian_face_counters[obsidian_face] = (
                obsidian_face_counters.get(obsidian_face, 0) + 1
            )
    obsidian_faces = frozenset({
        obsidian_face
        for obsidian_face, count in obsidian_face_counters.items()
        if count == 1
    })
    steam_cubes = surround_with_steam(obsidian_cubes, border=1)
    steam_face_counters: dict[Point, int] = {}
    for steam_cube in steam_cubes:
        for steam_face in steam_cube.face_centers():
            steam_face_counters[steam_face] = (
                steam_face_counters.get(steam_face, 0) + 1
            )
    steam_faces = frozenset({
        steam_face
        for steam_face, count in steam_face_counters.items()
        if count == 1
    })
    steamed_obsidian_faces = steam_faces.intersection(obsidian_faces)
    print('part 2:', len(steamed_obsidian_faces))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
