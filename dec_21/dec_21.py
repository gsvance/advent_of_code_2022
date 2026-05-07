from dataclasses import dataclass
import sys
from typing import Any, Final, NamedTuple

import sympy as sp


class Monkey(NamedTuple):
    name: str
    job: int | tuple[str, str, str]


ADD: Final[str] = '+'
SUB: Final[str] = '-'
MUL: Final[str] = '*'
DIV: Final[str] = '/'

OPS: Final[frozenset[str]] = frozenset([ADD, SUB, MUL, DIV])


def parse_monkeys(monkeys_string: str) -> list[Monkey]:
    monkeys: list[Monkey] = []
    for monkey_string in monkeys_string.strip().split('\n'):
        name_string, *job_strings = monkey_string.strip().split()
        name = name_string.strip().removesuffix(':')
        if len(job_strings) == 1:
            number = int(job_strings.pop())
            monkeys.append(Monkey(name, job=number))
        else:
            first, op, second = job_strings
            assert op in OPS
            monkeys.append(Monkey(name, job=(first, op, second)))
    return monkeys


@dataclass(eq=False, match_args=False, slots=True)
class MonkeyMathNode:
    monkey: Monkey
    value: int | None = None

    @property
    def name(self) -> str:
        return self.monkey.name

    @property
    def job(self) -> int | tuple[str, str, str]:
        return self.monkey.job

    @property
    def number(self) -> int | None:
        if isinstance(self.monkey.job, tuple):
            return None
        return self.monkey.job

    @property
    def first(self) -> str | None:
        if isinstance(self.monkey.job, int):
            return None
        first, _op, _second = self.monkey.job
        return first

    @property
    def op(self) -> str | None:
        if isinstance(self.monkey.job, int):
            return None
        _first, op, _second = self.monkey.job
        return op

    @property
    def second(self) -> str | None:
        if isinstance(self.monkey.job, int):
            return None
        _first, _op, second = self.monkey.job
        return second


def do_math(first_value: int, op: str, second_value: int) -> int:
    if op == ADD:
        return first_value + second_value
    if op == SUB:
        return first_value - second_value
    if op == MUL:
        return first_value * second_value
    if op == DIV:
        quotient, remainder = divmod(first_value, second_value)
        assert remainder == 0
        return quotient
    raise ValueError(f'bad op in do_math: {op!r}')


class MonkeyMathTree:

    def __init__(self, monkeys: list[Monkey]) -> None:
        self.nodes: dict[str, MonkeyMathNode] = {}
        for monkey in monkeys:
            self.nodes[monkey.name] = MonkeyMathNode(monkey)

    def __getitem__(self, name: str) -> MonkeyMathNode:
        return self.nodes[name]

    def work_out(self) -> None:
        for node in self.nodes.values():
            if node.number is not None:
                node.value = node.number

        sans_value = set(
            name for (name, node) in self.nodes.items() if node.value is None
        )
        while len(sans_value) > 0:
            avec_value: set[str] = set()
            for name in sans_value:
                node = self.nodes[name]
                assert isinstance(node.job, tuple)
                first, op, second = node.job
                first_node = self.nodes[first]
                if first_node.value is None:
                    continue
                second_node = self.nodes[second]
                if second_node.value is None:
                    continue
                node.value = do_math(first_node.value, op, second_node.value)
                avec_value.add(name)
            sans_value -= avec_value


ROOT: Final[str] = 'root'


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        monkeys = parse_monkeys(f.read())
    monkey_math_tree = MonkeyMathTree(monkeys)
    monkey_math_tree.work_out()
    root_yells = monkey_math_tree[ROOT].value
    assert root_yells is not None
    print('part 1:', root_yells)


@dataclass(init=False, eq=False, match_args=False, slots=True)
class MonkeyAlgebraNode:
    name: str
    job: int | tuple[str, str, str] | sp.Symbol
    value: Any

    def __init__(self, monkey: Monkey) -> None:
        self.name = monkey.name
        self.job = monkey.job
        self.value = None

    @property
    def number(self) -> int | None:
        if not isinstance(self.job, int):
            return None
        return self.job

    @property
    def first(self) -> str | None:
        if not isinstance(self.job, tuple):
            return None
        first, _op, _second = self.job
        return first

    @property
    def op(self) -> str | None:
        if not isinstance(self.job, tuple):
            return None
        _first, op, _second = self.job
        return op

    @property
    def second(self) -> str | None:
        if not isinstance(self.job, tuple):
            return None
        _first, _op, second = self.job
        return second

    @property
    def symbol(self) -> sp.Symbol | None:
        if not isinstance(self.job, sp.Symbol):
            return None
        return self.job


EQU: Final[str] = '='


def do_algebra(first_value: Any, op: str, second_value: Any) -> Any:
    if op == ADD:
        return first_value + second_value
    if op == SUB:
        return first_value - second_value
    if op == MUL:
        return first_value * second_value
    if op == DIV:
        return first_value / second_value
    if op == EQU:
        return sp.Eq(first_value, second_value)
    raise ValueError(f'bad op in do_algebra: {op!r}')


class MonkeyAlgebraTree:

    def __init__(self, monkeys: list[Monkey]) -> None:
        self.nodes: dict[str, MonkeyAlgebraNode] = {}
        for monkey in monkeys:
            self.nodes[monkey.name] = MonkeyAlgebraNode(monkey)

    def __getitem__(self, name: str) -> MonkeyAlgebraNode:
        return self.nodes[name]

    def work_out(self) -> None:
        for node in self.nodes.values():
            if node.number is not None:
                node.value = sp.Integer(node.number)
            elif node.symbol is not None:
                node.value = node.symbol

        sans_value = set(
            name for (name, node) in self.nodes.items() if node.value is None
        )
        while len(sans_value) > 0:
            avec_value: set[str] = set()
            for name in sans_value:
                node = self.nodes[name]
                assert isinstance(node.job, tuple)
                first, op, second = node.job
                first_node = self.nodes[first]
                if first_node.value is None:
                    continue
                second_node = self.nodes[second]
                if second_node.value is None:
                    continue
                node.value = do_algebra(
                    first_node.value, op, second_node.value
                )
                avec_value.add(name)
            sans_value -= avec_value


def update_root_job(monkey_algebra_tree: MonkeyAlgebraTree) -> None:
    root_job = monkey_algebra_tree[ROOT].job
    assert isinstance(root_job, tuple)
    first, _op, second = root_job
    monkey_algebra_tree[ROOT].job = (first, EQU, second)


HUMN: Final[str] = 'humn'


def update_humn_job(monkey_algebra_tree: MonkeyAlgebraTree) -> None:
    monkey_algebra_tree[HUMN].job = sp.Symbol(HUMN)


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        monkeys = parse_monkeys(f.read())
    monkey_algebra_tree = MonkeyAlgebraTree(monkeys)
    update_root_job(monkey_algebra_tree)
    update_humn_job(monkey_algebra_tree)
    monkey_algebra_tree.work_out()
    equation = monkey_algebra_tree[ROOT].value
    solutions = sp.solve(equation, monkey_algebra_tree[HUMN].symbol)
    assert len(solutions) == 1
    i_must_yell = int(solutions.pop())
    print('part 2:', i_must_yell)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
