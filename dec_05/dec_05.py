from collections import namedtuple
import sys


def parse_crates(crates_string):
    *crate_lines, stack_labels_line = crates_string.split('\n')
    crate_lines.reverse()
    crates = {}
    for i, ch in enumerate(stack_labels_line):
        if ch.isspace():
            continue
        stack_label = int(ch)
        stack = []
        for crate_line in crate_lines:
            if not crate_line[i].isspace():
                stack.append(crate_line[i])
        crates[stack_label] = stack
    return crates


Move = namedtuple('Move', ['count', 'from_stack', 'to_stack'])


def parse_moves(moves_string):
    moves = []
    for move_line in moves_string.strip().split('\n'):
        parts = move_line.strip().split()
        to_stack = int(parts.pop())
        assert parts.pop() == 'to'
        from_stack = int(parts.pop())
        assert parts.pop() == 'from'
        count = int(parts.pop())
        assert parts.pop() == 'move'
        assert len(parts) == 0
        move = Move(count=count, from_stack=from_stack, to_stack=to_stack)
        moves.append(move)
    return moves


def execute_move(crates, move):
    for _ in range(move.count):
        crate = crates[move.from_stack].pop()
        crates[move.to_stack].append(crate)


def create_stack_top_message(crates):
    message = ''
    for stack in sorted(crates.keys()):
        assert len(crates[stack]) > 0
        message += crates[stack][-1]
    return message


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        crates_string, moves_string = f.read().rstrip().split('\n\n')
    crates = parse_crates(crates_string)
    moves = parse_moves(moves_string)
    for move in moves:
        execute_move(crates, move)
    print('part 1:', create_stack_top_message(crates))


def execute_multicrate_move(crates, move):
    multicrate = []
    for _ in range(move.count):
        crate = crates[move.from_stack].pop()
        multicrate.append(crate)
    for _ in range(move.count):
        crate = multicrate.pop()
        crates[move.to_stack].append(crate)


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        crates_string, moves_string = f.read().rstrip().split('\n\n')
    crates = parse_crates(crates_string)
    moves = parse_moves(moves_string)
    for move in moves:
        execute_multicrate_move(crates, move)
    print('part 2:', create_stack_top_message(crates))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
