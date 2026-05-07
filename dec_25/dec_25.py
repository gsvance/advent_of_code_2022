from collections.abc import Iterable
import sys
from typing import Final, Self


SNAFU_BASE: Final[int] = 5

SNAFU_DIGITS: Final[tuple[str, ...]] = ('=', '-', '0', '1', '2')
SNAFU_VALUES: Final[tuple[int, ...]] = (-2, -1, 0, 1, 2)
assert SNAFU_BASE == len(SNAFU_DIGITS) == len(SNAFU_VALUES)

SNAFU_VALUE_BY_DIGIT: Final[dict[str, int]] = dict(
    zip(SNAFU_DIGITS, SNAFU_VALUES)
)
SNAFU_DIGIT_BY_VALUE: Final[dict[int, str]] = dict(
    zip(SNAFU_VALUES, SNAFU_DIGITS)
)


class SNAFUNumber:

    def __init__(self, digit_values: Iterable[int]) -> None:
        self.digit_values: list[int] = list(digit_values)
        self.normalize()

    def normalize(self) -> None:
        i = 0
        while i < len(self.digit_values):

            while self.digit_values[i] > max(SNAFU_VALUES):
                self.digit_values[i] -= SNAFU_BASE
                try:
                    self.digit_values[i + 1] += SNAFU_VALUE_BY_DIGIT['1']
                except IndexError:
                    self.digit_values.append(SNAFU_VALUE_BY_DIGIT['1'])

            while self.digit_values[i] < min(SNAFU_VALUES):
                self.digit_values[i] += SNAFU_BASE
                try:
                    self.digit_values[i + 1] += SNAFU_VALUE_BY_DIGIT['-']
                except IndexError:
                    self.digit_values.append(SNAFU_VALUE_BY_DIGIT['-'])

            i += 1

        if len(self.digit_values) == 0:
            self.digit_values.append(SNAFU_VALUE_BY_DIGIT['0'])
        else:
            while (
                len(self.digit_values) > 1
                and self.digit_values[-1] == SNAFU_VALUE_BY_DIGIT['0']
            ):
                self.digit_values.pop()

    @classmethod
    def parse(cls, snafu_string: str) -> Self:
        digit_values: list[int] = []
        for digit in reversed(snafu_string.strip()):
            digit_values.append(SNAFU_VALUE_BY_DIGIT[digit])
        return cls(digit_values)

    def __repr__(self) -> str:
        return f'{self.__class__.__name__}({self.digit_values!r})'

    def __str__(self) -> str:
        return ''.join(
            SNAFU_DIGIT_BY_VALUE[digit_value]
            for digit_value in reversed(self.digit_values)
        )

    def __int__(self) -> int:
        decimal = 0
        for i, digit_value in enumerate(self.digit_values):
            decimal += digit_value * SNAFU_BASE**i
        return decimal

    def __add__(self, other: Self) -> Self:
        digit_values: list[int] = []
        i = 0
        while i < min(len(self.digit_values), len(other.digit_values)):
            digit_values.append(self.digit_values[i] + other.digit_values[i])
            i += 1
        if len(digit_values) < len(self.digit_values):
            digit_values.extend(self.digit_values[len(digit_values):])
        elif len(digit_values) < len(other.digit_values):
            digit_values.extend(other.digit_values[len(digit_values):])
        return self.__class__(digit_values)


def parse_snafu_fuel_numbers(fuel_numbers_string: str) -> list[SNAFUNumber]:
    return list(map(SNAFUNumber.parse, fuel_numbers_string.strip().split()))


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        snafu_fuel_numbers = parse_snafu_fuel_numbers(f.read())
    snafu_total = SNAFUNumber.parse(SNAFU_DIGIT_BY_VALUE[0])
    for snafu_fuel_number in snafu_fuel_numbers:
        snafu_total = snafu_total + snafu_fuel_number
    answer_string = str(snafu_total)
    # answer_string += f' ({int(snafu_total)})'
    print('part 1:', answer_string)


def part_2(fname: str) -> None:
    _ = fname
    print('part 2:', '*')


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
