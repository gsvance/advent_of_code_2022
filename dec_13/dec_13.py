import ast
from dataclasses import dataclass
import sys
from typing import Any, Final, Self


@dataclass(repr=False, order=True, frozen=True, match_args=False, slots=True)
class Integer:
    value: int

    def __repr__(self) -> str:
        return repr(self.value)


@dataclass(init=False, repr=False, frozen=True, match_args=False, slots=True)
class List:
    elements: tuple['List | Integer', ...]

    def __init__(self, elements: list[list | int]) -> None:
        processed_elements: list[Self | Integer] = []
        for list_or_int in elements:
            if isinstance(list_or_int, int):
                processed_elements.append(Integer(list_or_int))
            elif isinstance(list_or_int, list):
                processed_elements.append(self.__class__(list_or_int))
            else:
                raise TypeError(
                    f'expected list or int but found {type(list_or_int)}'
                )
        object.__setattr__(self, 'elements', tuple(processed_elements))

    @classmethod
    def parse(cls, packet_string: str) -> Self:
        raw_list = ast.literal_eval(packet_string.strip())
        assert isinstance(raw_list, list)
        return cls(raw_list)

    def __repr__(self) -> str:
        parts = (repr(e) for e in self.elements)
        return '[' + ','.join(parts) + ']'

    def __len__(self) -> int:
        return len(self.elements)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, List):
            return False
        if len(self) != len(other):
            return False
        for self_e, other_e in zip(self.elements, other.elements):
            if self_e != other_e:
                return False
        return True

    def __ne__(self, other: Any) -> bool:
        return not self == other

    def __lt__(self, other: Any) -> bool:
        if isinstance(other, Integer):
            temp = self.__class__([other.value])
            return self < temp
        if isinstance(other, List):
            for self_e, other_e in zip(self.elements, other.elements):
                if self_e < other_e:
                    return True
                if self_e > other_e:
                    return False
            return len(self) < len(other)
        return NotImplemented

    def __gt__(self, other: Any) -> bool:
        if isinstance(other, Integer):
            temp = self.__class__([other.value])
            return temp < self
        if isinstance(other, List):
            return other < self
        return NotImplemented


def parse_packet_pairs(packets_string):
    packet_pairs: list[tuple[List, List]] = []
    for pair_string in packets_string.strip().split('\n\n'):
        left_string, right_string = pair_string.strip().split('\n')
        left = List.parse(left_string)
        right = List.parse(right_string)
        packet_pairs.append((left, right))
    return packet_pairs


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        packet_pairs = parse_packet_pairs(f.read())
    sum_of_indices = 0
    for index, (left, right) in enumerate(packet_pairs, start=1):
        if left < right:
            sum_of_indices += index
    print('part 1:', sum_of_indices)


DIVIDER_PACKET_1: Final[List] = List.parse('[[2]]')
DIVIDER_PACKET_2: Final[List] = List.parse('[[6]]')


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        packet_pairs = parse_packet_pairs(f.read())
    all_packets: list[List] = []
    for left, right in packet_pairs:
        if left < right:
            all_packets.extend([left, right])
        else:
            all_packets.extend([right, left])
    all_packets.extend([DIVIDER_PACKET_1, DIVIDER_PACKET_2])
    all_packets.sort()
    index_1 = all_packets.index(DIVIDER_PACKET_1) + 1
    index_2 = all_packets.index(DIVIDER_PACKET_2) + 1
    decoder_key = index_1 * index_2
    print('part 2:', decoder_key)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
