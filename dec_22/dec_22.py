from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import re
import sys
from typing import Final, Self


@dataclass(frozen=True, match_args=True, slots=True)
class Vector:
    r: int
    c: int

    def __add__(self, other: Self) -> Self:
        return self.__class__(self.r + other.r, self.c + other.c)

    def __neg__(self) -> Self:
        return self.__class__(-self.r, -self.c)

    def __sub__(self, other: Self) -> Self:
        return self + -other

    def __iadd__(self, other: Self) -> Self:
        return self + other

    def is_unit(self) -> bool:
        if abs(self.r) == 1 and self.c == 0:
            return True
        if abs(self.c) == 1 and self.r == 0:
            return True
        return False


class Facing(Enum):
    RIGHT = 0
    DOWN = 1
    LEFT = 2
    UP = 3

    def vector(self) -> Vector:
        match self:
            case self.__class__.RIGHT:
                return Vector(r=0, c=1)
            case self.__class__.DOWN:
                return Vector(r=1, c=0)
            case self.__class__.LEFT:
                return Vector(r=0, c=-1)
            case self.__class__.UP:
                return Vector(r=-1, c=0)
            case _:
                raise RuntimeError('unreachable')

    @classmethod
    def from_vector(cls, vector: Vector) -> Self:
        if not vector.is_unit():
            raise ValueError(
                f'called {cls.__name__}.from_vector()'
                + f' with non-unit vector {vector!r}'
            )
        match vector:
            case Vector(r=0, c=1):
                return cls(cls.RIGHT.value)
            case Vector(r=1, c=0):
                return cls(cls.DOWN.value)
            case Vector(r=0, c=-1):
                return cls(cls.LEFT.value)
            case Vector(r=-1, c=0):
                return cls(cls.UP.value)
            case _:
                raise RuntimeError('unreachable')


class Tile(Enum):
    OPEN = '.'
    SOLID = '#'

    @classmethod
    def values(cls) -> Iterator[str]:
        return (tile.value for tile in cls)


def none_min(a: int | None, b: int | None) -> int:
    if a is not None:
        if b is not None:
            return min(a, b)
        return a
    if b is not None:
        return b
    raise ValueError('called none_min(None, None)')


def none_max(a: int | None, b: int | None) -> int:
    if a is not None:
        if b is not None:
            return max(a, b)
        return a
    if b is not None:
        return b
    raise ValueError('called none_max(None, None)')


START_R: Final[int] = 1
START_C: Final[int] = 1


class Board:

    def __init__(self) -> None:
        self.tiles: dict[Vector, Tile] = {}
        self.r_min: dict[int, int] = {}
        self.r_max: dict[int, int] = {}
        self.c_min: dict[int, int] = {}
        self.c_max: dict[int, int] = {}

    def get_tile(self, pos: Vector) -> Tile | None:
        return self.tiles.get(pos)

    def set_tile(self, pos: Vector, tile: Tile) -> None:
        self.tiles[pos] = tile
        self.r_min[pos.c] = none_min(self.r_min.get(pos.c), pos.r)
        self.r_max[pos.c] = none_max(self.r_max.get(pos.c), pos.r)
        self.c_min[pos.r] = none_min(self.c_min.get(pos.r), pos.c)
        self.c_max[pos.r] = none_max(self.c_max.get(pos.r), pos.c)

    @classmethod
    def parse(cls, board_string: str) -> Self:
        board = cls()
        board_lines = board_string.rstrip().split('\n')
        for r, line in enumerate(board_lines, start=START_R):
            trimmed_line = line.rstrip()
            for c, char in enumerate(trimmed_line, start=START_C):
                if char in Tile.values():
                    pos = Vector(r, c)
                    board.set_tile(pos, Tile(char))
        return board

    def next_pos(self, pos: Vector, facing: Facing) -> Vector:
        assert pos in self.tiles
        next_pos = pos + facing.vector()
        if next_pos in self.tiles:
            return next_pos
        match facing:
            case Facing.RIGHT:
                return Vector(pos.r, self.c_min[pos.r])
            case Facing.DOWN:
                return Vector(self.r_min[pos.c], pos.c)
            case Facing.LEFT:
                return Vector(pos.r, self.c_max[pos.r])
            case Facing.UP:
                return Vector(self.r_max[pos.c], pos.c)
            case _:
                raise RuntimeError('unreachable')


class MoveKind(Enum):
    MOVE = 'move'
    TURN = 'turn'


@dataclass(frozen=True, match_args=False, slots=True)
class Move:
    kind: MoveKind
    value: int

    def __post_init__(self) -> None:
        match self.kind:
            case MoveKind.MOVE:
                assert self.value > 0
            case MoveKind.TURN:
                assert self.value in (+1, -1)
            case _:
                raise RuntimeError('unreachable')

    @classmethod
    def parse(cls, move_string: str) -> Self:
        match move_string:
            case 'R':
                return cls(MoveKind.TURN, +1)
            case 'L':
                return cls(MoveKind.TURN, -1)
            case _:
                return cls(MoveKind.MOVE, int(move_string))


MOVE_REGEX: Final[re.Pattern[str]] = re.compile(r'(R|L|\d+)', re.ASCII)


def parse_moves(moves_string: str) -> list[Move]:
    moves: list[Move] = []
    for match in MOVE_REGEX.finditer(moves_string.strip()):
        move = Move.parse(str(match.group(1)))
        moves.append(move)
    return moves


def parse_monkey_notes(monkey_notes: str) -> tuple[Board, list[Move]]:
    board_string, moves_string = monkey_notes.rstrip().split('\n\n')
    board = Board.parse(board_string)
    moves = parse_moves(moves_string)
    return board, moves


def find_initial_position(board: Board) -> Vector:
    topmost_r = min(board.r_min.values())
    leftmost_c = min(board.c_min.values())
    pos = Vector(topmost_r, leftmost_c)
    while board.get_tile(pos) != Tile.OPEN:
        pos += Facing.RIGHT.vector()
    return pos


INITIAL_FACING: Final[Facing] = Facing.RIGHT


def follow_path(board: Board, path: list[Move]) -> tuple[Vector, Facing]:
    pos = find_initial_position(board)
    facing = INITIAL_FACING

    for move in path:
        match move.kind:

            case MoveKind.MOVE:
                num_steps = 0
                next_pos = board.next_pos(pos, facing)
                next_tile = board.get_tile(next_pos)
                assert next_tile is not None
                while next_tile != Tile.SOLID:
                    pos = next_pos
                    num_steps += 1
                    if num_steps == move.value:
                        break
                    next_pos = board.next_pos(pos, facing)
                    next_tile = board.get_tile(next_pos)
                    assert next_tile is not None

            case MoveKind.TURN:
                facing = Facing((facing.value + move.value) % len(Facing))

            case _:
                raise RuntimeError('unreachable')

    return pos, facing


MULTIPLY_R: Final[int] = 1_000
MULTIPLY_C: Final[int] = 4
MULTIPLY_F: Final[int] = 1


def compute_final_password(final_pos: Vector, final_facing: Facing) -> int:
    password = 0
    password += MULTIPLY_R * final_pos.r
    password += MULTIPLY_C * final_pos.c
    password += MULTIPLY_F * final_facing.value
    return password


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        monkey_notes = f.read()
    board, path = parse_monkey_notes(monkey_notes)
    final_pos, final_facing = follow_path(board, path)
    final_password = compute_final_password(final_pos, final_facing)
    print('part 1:', final_password)


@dataclass(frozen=True, match_args=False, slots=True)
class Vector3D:
    x: int = 0
    y: int = 0
    z: int = 0

    def __add__(self, other: Self) -> Self:
        new_x = self.x + other.x
        new_y = self.y + other.y
        new_z = self.z + other.z
        return self.__class__(new_x, new_y, new_z)

    def __neg__(self) -> Self:
        return self.__class__(-self.x, -self.y, -self.z)

    def __sub__(self, other: Self) -> Self:
        return self + -other

    def __rmul__(self, other: int) -> Self:
        return self.__class__(other * self.x, other * self.y, other * self.z)

    def __iadd__(self, other: Self) -> Self:
        return self + other

    def __isub__(self, other: Self) -> Self:
        return self - other


@dataclass(match_args=False, slots=True)
class CubeFace:
    top_left: Vector
    top_left_3d: Vector3D
    positive_r: Vector3D
    positive_c: Vector3D
    normal_out: Vector3D
    edge_length: int

    def __post_init__(self) -> None:
        assert self.edge_length > 0

    @property
    def r_min(self) -> int:
        return self.top_left.r

    @property
    def r_max(self) -> int:
        return self.top_left.r + self.edge_length - 1

    @property
    def c_min(self) -> int:
        return self.top_left.c

    @property
    def c_max(self) -> int:
        return self.top_left.c + self.edge_length - 1

    def to_3d_pos(self, pos: Vector) -> Vector3D:
        assert self.r_min <= pos.r <= self.r_max
        assert self.c_min <= pos.c <= self.c_max
        pos_3d = self.top_left_3d
        pos_3d += (pos.r - self.top_left.r) * self.positive_r
        pos_3d += (pos.c - self.top_left.c) * self.positive_c
        return pos_3d


class Cube:

    def __init__(self, board: Board, edge_length: int) -> None:
        self.board: Board = board
        self.edge_length: int = edge_length
        self.faces: dict[Vector, CubeFace] = {}
        self.pos_in_3d: dict[Vector, Vector3D] = {}
        self.pos_in_2d: dict[Vector3D, Vector] = {}

        assert self.edge_length > 0

        self._discover_faces()

    def face_index(self, pos: Vector) -> Vector:
        r_index = (pos.r - START_R) // self.edge_length
        c_index = (pos.c - START_C) // self.edge_length
        return Vector(r_index, c_index)

    def face_top_left(self, face_index: Vector) -> Vector:
        r_top = face_index.r * self.edge_length + START_R
        c_left = face_index.c * self.edge_length + START_C
        return Vector(r_top, c_left)

    def _discover_faces(self) -> None:
        # Generate all six face indices for this cube
        face_indices: set[Vector] = set()
        for pos in self.board.tiles:
            face_index = self.face_index(pos)
            face_indices.add(face_index)
        assert len(face_indices) == 6

        # Make a todo list of faces to set up and do the first one
        todo_face_indices = set(face_indices)
        first_face_index = todo_face_indices.pop()
        first_face = CubeFace(
            top_left=self.face_top_left(first_face_index),
            top_left_3d=Vector3D(),
            positive_r=Vector3D(y=-1),
            positive_c=Vector3D(x=1),
            normal_out=Vector3D(z=1),
            edge_length=self.edge_length,
        )
        self.faces[first_face_index] = first_face

        # Work through the faces todo list we set up
        while len(todo_face_indices) > 0:

            # Find places where a todo face borders a completed one
            todo_borders: set[tuple[Vector, Vector]] = set()
            for todo_face_index in todo_face_indices:
                for done_face_index in self.faces:
                    diff = todo_face_index - done_face_index
                    if diff.is_unit():
                        todo_borders.add((todo_face_index, done_face_index))

            # Pick one of those borders at random to move forward
            todo_face_index, done_face_index = todo_borders.pop()
            del todo_borders
            diff = todo_face_index - done_face_index
            done_face = self.faces[done_face_index]

            # Construct the appropriate 3D vectors for the new face
            match Facing.from_vector(diff):
                case Facing.RIGHT:
                    new_top_left_3d = done_face.top_left_3d
                    new_top_left_3d += self.edge_length * done_face.positive_c
                    new_top_left_3d -= done_face.normal_out
                    new_positive_r = done_face.positive_r
                    new_positive_c = -done_face.normal_out
                    new_normal_out = done_face.positive_c
                case Facing.DOWN:
                    new_top_left_3d = done_face.top_left_3d
                    new_top_left_3d += self.edge_length * done_face.positive_r
                    new_top_left_3d -= done_face.normal_out
                    new_positive_r = -done_face.normal_out
                    new_positive_c = done_face.positive_c
                    new_normal_out = done_face.positive_r
                case Facing.LEFT:
                    new_top_left_3d = done_face.top_left_3d
                    new_top_left_3d -= done_face.positive_c
                    new_top_left_3d -= self.edge_length * done_face.normal_out
                    new_positive_r = done_face.positive_r
                    new_positive_c = done_face.normal_out
                    new_normal_out = -done_face.positive_c
                case Facing.UP:
                    new_top_left_3d = done_face.top_left_3d
                    new_top_left_3d -= done_face.positive_r
                    new_top_left_3d -= self.edge_length * done_face.normal_out
                    new_positive_r = done_face.normal_out
                    new_positive_c = done_face.positive_c
                    new_normal_out = -done_face.positive_r
                case _:
                    raise RuntimeError('unreachable')

            # Create the new face and remove its index from the todo list
            new_face = CubeFace(
                top_left=self.face_top_left(todo_face_index),
                top_left_3d=new_top_left_3d,
                positive_r=new_positive_r,
                positive_c=new_positive_c,
                normal_out=new_normal_out,
                edge_length=self.edge_length,
            )
            self.faces[todo_face_index] = new_face
            todo_face_indices.remove(todo_face_index)

        # Set up dicts to convert between 2D and 3D for every position
        for pos in self.board.tiles:
            face_index = self.face_index(pos)
            pos_3d = self.faces[face_index].to_3d_pos(pos)
            self.pos_in_3d[pos] = pos_3d
            self.pos_in_2d[pos_3d] = pos

    def next_pos(
        self, pos: Vector3D, facing: Vector3D,
    ) -> tuple[Vector3D, Vector3D]:
        assert pos in self.pos_in_2d
        assert self.pos_in_2d[pos] in self.board.tiles
        next_pos = pos + facing
        if next_pos in self.pos_in_2d:
            assert self.pos_in_2d[next_pos] in self.board.tiles
            return next_pos, facing
        face = self.faces[self.face_index(self.pos_in_2d[pos])]
        next_facing = -face.normal_out
        next_pos += next_facing
        assert next_pos in self.pos_in_2d
        assert self.pos_in_2d[next_pos] in self.board.tiles
        return next_pos, next_facing


def follow_path_on_cube(cube: Cube, path: list[Move]) -> tuple[Vector, Facing]:
    pos_2d = find_initial_position(cube.board)
    facing_2d = INITIAL_FACING
    pos_3d = cube.pos_in_3d[pos_2d]
    if pos_2d + facing_2d.vector() in cube.pos_in_3d:
        facing_3d = cube.pos_in_3d[pos_2d + facing_2d.vector()] - pos_3d
    else:
        facing_3d = -(cube.pos_in_3d[pos_2d - facing_2d.vector()] - pos_3d)

    for move in path:
        match move.kind:

            case MoveKind.MOVE:
                num_steps = 0
                next_pos, next_facing = cube.next_pos(pos_3d, facing_3d)
                next_tile = cube.board.get_tile(cube.pos_in_2d[next_pos])
                assert next_tile is not None
                while next_tile != Tile.SOLID:
                    pos_3d, facing_3d = next_pos, next_facing
                    num_steps += 1
                    if num_steps == move.value:
                        break
                    next_pos, next_facing = cube.next_pos(pos_3d, facing_3d)
                    next_tile = cube.board.get_tile(cube.pos_in_2d[next_pos])
                    assert next_tile is not None

            case MoveKind.TURN:
                face = cube.faces[cube.face_index(cube.pos_in_2d[pos_3d])]
                four_facings = [
                    face.positive_c, face.positive_r,
                    -face.positive_c, -face.positive_r,
                ]
                i = four_facings.index(facing_3d)
                facing_3d = four_facings[(i + move.value) % 4]

            case _:
                raise RuntimeError('unreachable')

    pos_2d = cube.pos_in_2d[pos_3d]
    if pos_3d + facing_3d in cube.pos_in_2d:
        facing_2d = Facing.from_vector(
            cube.pos_in_2d[pos_3d + facing_3d] - pos_2d
        )
    else:
        facing_2d = Facing.from_vector(
            -(cube.pos_in_2d[pos_3d - facing_3d] - pos_2d)
        )
    return pos_2d, facing_2d


CUBE_EDGE_LENGTH: dict[str, int] = {'example_1': 4, 'input': 50}


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        monkey_notes = f.read()
    board, path = parse_monkey_notes(monkey_notes)
    cube_edge_length = CUBE_EDGE_LENGTH[Path(fname).stem]
    cube = Cube(board, cube_edge_length)
    final_pos, final_facing = follow_path_on_cube(cube, path)
    final_password = compute_final_password(final_pos, final_facing)
    print('part 2:', final_password)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
