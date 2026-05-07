from collections import deque
import sys
from typing import Final, NamedTuple


def parse_encrypted_file(file_contents: str) -> list[int]:
    numbers = [int(number) for number in file_contents.strip().split()]
    return numbers


class MixingPair(NamedTuple):
    original_index: int
    number: int


def mix_file(encrypted_file: list[int]) -> list[int]:
    mixing_workspace: deque[MixingPair] = deque()
    for index, number in enumerate(encrypted_file):
        mixing_pair = MixingPair(original_index=index, number=number)
        mixing_workspace.append(mixing_pair)

    for index in range(len(encrypted_file)):
        while mixing_workspace[0].original_index != index:
            mixing_workspace.rotate(-1)
        mixing_pair = mixing_workspace.popleft()
        mixing_workspace.rotate(-mixing_pair.number)
        mixing_workspace.appendleft(mixing_pair)

    numbers = list(mixing_pair.number for mixing_pair in mixing_workspace)
    return numbers


COORDINATE_OFFSET_INDICES: Final[tuple[int, int, int]] = (1_000, 2_000, 3_000)
assert len(COORDINATE_OFFSET_INDICES) == 3
COORDINATE_OFFSET_STARTER: Final[int] = 0


def extract_grove_coordinates(mixed_file: list[int]) -> tuple[int, int, int]:
    start_index = mixed_file.index(COORDINATE_OFFSET_STARTER)
    coordinates_list: list[int] = []
    for offset_index in COORDINATE_OFFSET_INDICES:
        coordinate_index = (start_index + offset_index) % len(mixed_file)
        coordinate = mixed_file[coordinate_index]
        coordinates_list.append(coordinate)
    coordinates = tuple(coordinates_list)
    assert len(coordinates) == 3
    return coordinates


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        encrypted_file = parse_encrypted_file(f.read())
    mixed_file = mix_file(encrypted_file)
    grove_coordinates = extract_grove_coordinates(mixed_file)
    print('part 1:', sum(grove_coordinates))


DECRYPTION_KEY: Final[int] = 811589153
NUM_MIXES: Final[int] = 10


def mix_file_more(encrypted_file: list[int]) -> list[int]:
    mixing_workspace: deque[MixingPair] = deque()
    for index, number in enumerate(encrypted_file):
        multiplied = number * DECRYPTION_KEY
        mixing_pair = MixingPair(original_index=index, number=multiplied)
        mixing_workspace.append(mixing_pair)

    for _ in range(NUM_MIXES):
        for index in range(len(encrypted_file)):
            while mixing_workspace[0].original_index != index:
                mixing_workspace.rotate(-1)
            mixing_pair = mixing_workspace.popleft()
            mixing_workspace.rotate(-mixing_pair.number)
            mixing_workspace.appendleft(mixing_pair)

    numbers = list(mixing_pair.number for mixing_pair in mixing_workspace)
    return numbers


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        encrypted_file = parse_encrypted_file(f.read())
    mixed_file = mix_file_more(encrypted_file)
    grove_coordinates = extract_grove_coordinates(mixed_file)
    print('part 2:', sum(grove_coordinates))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
