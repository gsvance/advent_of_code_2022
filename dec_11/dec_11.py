from collections import deque, OrderedDict
import math
import operator as op
import sys
from typing import Callable, Final, Self


class Operation:

    def __init__(
        self,
        left: int | str,
        right: int | str,
        operator: Callable[[int, int], int],
    ) -> None:
        self.left: int | str = left
        self.right: int | str = right
        self.operator: Callable[[int, int], int] = operator

    @classmethod
    def parse(cls, operation_string: str) -> Self:
        left_string, operator_string, right_string = (
            operation_string.strip().removeprefix('Operation: new = ').split()
        )

        left = int(left_string) if left_string != 'old' else 'old'
        right = int(right_string) if right_string != 'old' else 'old'
        operator = {'+': op.add, '*': op.mul}[operator_string]

        return cls(left, right, operator)

    def __call__(self, old: int) -> int:
        left_arg = self.left if self.left != 'old' else old
        right_arg = self.right if self.right != 'old' else old
        assert isinstance(left_arg, int) and isinstance(right_arg, int)
        new = self.operator(left_arg, right_arg)
        return new


class Test:

    def __init__(
        self, divisor: int, throw_true: str, throw_false: str
    ) -> None:
        self.divisor: int = divisor
        self.throw_true: str = throw_true.title()
        self.throw_false: str = throw_false.title()

    @classmethod
    def parse(cls, test_string: str) -> Self:
        divisor_string, throw_true_string, throw_false_string = (
            test_string.strip().split('\n')
        )

        divisor = int(
            divisor_string.strip().removeprefix('Test: divisible by ')
        )
        throw_true = (
            throw_true_string.strip().removeprefix('If true: throw to ')
        )
        throw_false = (
            throw_false_string.strip().removeprefix('If false: throw to ')
        )

        return cls(divisor, throw_true, throw_false)

    def __call__(self, value: int) -> str:
        if value % self.divisor == 0:
            return self.throw_true
        return self.throw_false


class Monkey:

    def __init__(
        self, name: str, items: list[int], operation: Operation, test: Test
    ) -> None:
        self.name: str = name.title()
        self.items: deque[int] = deque(items)
        self.operation: Operation = operation
        self.test: Test = test

        self.inspection_count: int = 0

    @classmethod
    def parse(cls, monkey_string: str) -> Self:
        name_string, items_string, operation_string, test_string = (
            monkey_string.split('\n', maxsplit=3)
        )

        name = name_string.strip().removesuffix(':')
        items = list(map(
            int,
            items_string.strip().removeprefix('Starting items: ').split(', ')
        ))
        operation = Operation.parse(operation_string)
        test = Test.parse(test_string)

        return cls(name, items, operation, test)

    def take_turn(self, monkeys: OrderedDict[str, Self]) -> None:
        while len(self.items) > 0:
            item_worry_level = self.items.popleft()
            self.inspection_count += 1
            item_worry_level = self.operation(item_worry_level)
            item_worry_level //= 3  # Relief
            throw_to_monkey = self.test(item_worry_level)
            monkeys[throw_to_monkey].items.append(item_worry_level)


def parse_monkeys(monkeys_string: str) -> OrderedDict[str, Monkey]:
    monkeys = OrderedDict()
    for monkey_string in monkeys_string.strip().split('\n\n'):
        monkey = Monkey.parse(monkey_string)
        monkeys[monkey.name] = monkey
    return monkeys


def level_of_monkey_business(monkeys: OrderedDict[str, Monkey]) -> int:
    inspection_counts = [
        monkey.inspection_count for monkey in monkeys.values()
    ]
    inspection_counts.sort()
    return inspection_counts[-1] * inspection_counts[-2]


NUM_ROUNDS: Final[int] = 20


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        monkeys = parse_monkeys(f.read())
    for _round in range(NUM_ROUNDS):
        for monkey_name in sorted(monkeys.keys()):
            monkey = monkeys[monkey_name]
            monkey.take_turn(monkeys)
    monkey_business = level_of_monkey_business(monkeys)
    print('part 1:', monkey_business)


def take_turn_2(
    monkey: Monkey, monkeys: OrderedDict[str, Monkey], modulo: int
) -> None:
    while len(monkey.items) > 0:
        item_worry_level = monkey.items.popleft()
        monkey.inspection_count += 1
        item_worry_level = monkey.operation(item_worry_level)
        item_worry_level %= modulo  # Manage
        throw_to_monkey = monkey.test(item_worry_level)
        monkeys[throw_to_monkey].items.append(item_worry_level)


NUM_ROUNDS_2: Final[int] = 10_000


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        monkeys = parse_monkeys(f.read())
    modulo = math.lcm(*(monkey.test.divisor for monkey in monkeys.values()))
    for _round in range(NUM_ROUNDS_2):
        for monkey_name in sorted(monkeys.keys()):
            monkey = monkeys[monkey_name]
            take_turn_2(monkey, monkeys, modulo)
    monkey_business = level_of_monkey_business(monkeys)
    print('part 2:', monkey_business)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
