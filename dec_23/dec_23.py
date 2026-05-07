from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import sys
from typing import Final, Self


@dataclass(frozen=True, match_args=False, kw_only=True, slots=True)
class Vector:
    r: int
    c: int

    def __add__(self, other: Self) -> Self:
        return self.__class__(r=self.r + other.r, c=self.c + other.c)

    def __neg__(self) -> Self:
        return self.__class__(r=-self.r, c=-self.c)


DIR_0: Final[Vector] = Vector(r=0, c=0)

DIR_N: Final[Vector] = Vector(r=-1, c=0)
DIR_S: Final[Vector] = -DIR_N
DIR_W: Final[Vector] = Vector(r=0, c=-1)
DIR_E: Final[Vector] = -DIR_W

DIR_NE: Final[Vector] = DIR_N + DIR_E
DIR_NW: Final[Vector] = DIR_N + DIR_W
DIR_SE: Final[Vector] = DIR_S + DIR_E
DIR_SW: Final[Vector] = DIR_S + DIR_W


@dataclass(init=False, repr=False, frozen=True, match_args=False, slots=True)
class Consideration:
    clear_dirs: frozenset[Vector]
    proposed_dir: Vector

    def __init__(
        self, *, clear_dirs: Iterable[Vector], proposed_dir: Vector,
    ) -> None:
        object.__setattr__(self, 'clear_dirs', frozenset(clear_dirs))
        object.__setattr__(self, 'proposed_dir', proposed_dir)
        assert len(self.clear_dirs) > 0

    def __repr__(self) -> str:
        return (
            self.__class__.__name__
            + f'(clear_dirs={set(self.clear_dirs)!r},'
            + f' proposed_dir={self.proposed_dir!r})'
        )


CONSIDER_0: Final[Consideration] = Consideration(
    clear_dirs=[DIR_N, DIR_S, DIR_W, DIR_E, DIR_NE, DIR_NW, DIR_SE, DIR_SW],
    proposed_dir=DIR_0,
)

CONSIDER_N: Final[Consideration] = Consideration(
    clear_dirs=[DIR_N, DIR_NE, DIR_NW], proposed_dir=DIR_N,
)
CONSIDER_S: Final[Consideration] = Consideration(
    clear_dirs=[DIR_S, DIR_SE, DIR_SW], proposed_dir=DIR_S,
)
CONSIDER_W: Final[Consideration] = Consideration(
    clear_dirs=[DIR_W, DIR_NW, DIR_SW], proposed_dir=DIR_W,
)
CONSIDER_E: Final[Consideration] = Consideration(
    clear_dirs=[DIR_E, DIR_NE, DIR_SE], proposed_dir=DIR_E,
)


ELF: Final[str] = '#'
EMPTY: Final[str] = '.'


class Elves:

    def __init__(self, elves: Iterable[Vector]) -> None:
        self.elves: list[Vector] = list(elves)
        assert len(self.elves) > 0
        self.considerations: list[Consideration] = [
            CONSIDER_N, CONSIDER_S, CONSIDER_W, CONSIDER_E,
        ]
        self.process_ended: bool = False
        self.round_counter: int = 0

    @classmethod
    def parse(cls, elves_string: str) -> Self:
        elves: list[Vector] = []
        for r, line in enumerate(elves_string.strip().split('\n')):
            for c, char in enumerate(line.strip()):
                if char == ELF:
                    elves.append(Vector(r=r, c=c))
                elif char != EMPTY:
                    raise ValueError(f'tried to parse unknown char: {char!r}')
        return cls(elves)

    def rectangle_corners(self) -> tuple[Vector, Vector]:
        elf_0 = self.elves[0]
        r_min, r_max = elf_0.r, elf_0.r
        c_min, c_max = elf_0.c, elf_0.c

        for elf in self.elves[1:]:
            r_min, r_max = min(elf.r, r_min), max(elf.r, r_max)
            c_min, c_max = min(elf.c, c_min), max(elf.c, c_max)

        return Vector(r=r_min, c=c_min), Vector(r=r_max, c=c_max)

    def __str__(self) -> str:
        min_corner, max_corner = self.rectangle_corners()

        elf_grid: list[list[str]] = []
        for _r in range(min_corner.r, max_corner.r + 1):
            empty_row = [EMPTY] * (max_corner.c - min_corner.c + 1)
            elf_grid.append(empty_row)

        for elf in self.elves:
            elf_grid[elf.r - min_corner.r][elf.c - min_corner.c] = ELF

        lines = [''.join(row) for row in elf_grid]
        return '\n'.join(lines)

    def iter_all_considerations(self) -> Iterator[Consideration]:
        yield CONSIDER_0
        yield from self.considerations

    def consider_moving(self) -> list[Vector]:
        elves_set = frozenset(self.elves)
        proposals: list[Vector] = []
        for elf in self.elves:
            proposal = elf  # Stay put
            for consider in self.iter_all_considerations():
                spaces = frozenset(elf + d for d in consider.clear_dirs)
                if len(elves_set.intersection(spaces)) == 0:
                    proposal = elf + consider.proposed_dir
                    break
            proposals.append(proposal)
        return proposals

    def actually_move(self, proposals: list[Vector]) -> None:
        proposal_counts: Counter[Vector] = Counter(proposals)
        moved_elves: list[Vector] = []
        for elf, proposal in zip(self.elves, proposals, strict=True):
            if proposal_counts[proposal] == 1:
                moved_elves.append(proposal)  # Move as proposed
            else:
                moved_elves.append(elf)  # Fail to move
        self.process_ended = self.elves == moved_elves
        self.elves = moved_elves

    def rotate_considerations(self) -> None:
        first_consideration = self.considerations.pop(0)
        self.considerations.append(first_consideration)

    def finish_one_round(self) -> None:
        if not self.process_ended:
            proposals = self.consider_moving()
            self.actually_move(proposals)
        self.rotate_considerations()
        self.round_counter += 1

    def compute_ground_covered(self) -> int:
        min_corner, max_corner = self.rectangle_corners()

        rectangle_rows = max_corner.r - min_corner.r + 1
        rectangle_cols = max_corner.c - min_corner.c + 1
        rectangle_area = rectangle_rows * rectangle_cols
        num_elves = len(self.elves)

        return rectangle_area - num_elves


NUM_ROUNDS: Final[int] = 10


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        elves = Elves.parse(f.read())
    for _ in range(NUM_ROUNDS):
        elves.finish_one_round()
    ground_covered = elves.compute_ground_covered()
    print('part 1:', ground_covered)


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        elves = Elves.parse(f.read())
    while not elves.process_ended:
        elves.finish_one_round()
    print('part 2:', elves.round_counter)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
