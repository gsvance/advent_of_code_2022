import sys


def score(round):
    match round:
        case ('A', 'X'):
            return 1 + 3
        case ('A', 'Y'):
            return 2 + 6
        case ('A', 'Z'):
            return 3 + 0
        case ('B', 'X'):
            return 1 + 0
        case ('B', 'Y'):
            return 2 + 3
        case ('B', 'Z'):
            return 3 + 6
        case ('C', 'X'):
            return 1 + 6
        case ('C', 'Y'):
            return 2 + 0
        case ('C', 'Z'):
            return 3 + 3
        case _:
            assert False, repr(round)


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        rounds = [tuple(line.split()) for line in f]
    total_score = sum(score(round) for round in rounds)
    print('part 1:', total_score)


def new_score(round):
    match round:
        case ('A', 'X'):
            return 3 + 0
        case ('A', 'Y'):
            return 1 + 3
        case ('A', 'Z'):
            return 2 + 6
        case ('B', 'X'):
            return 1 + 0
        case ('B', 'Y'):
            return 2 + 3
        case ('B', 'Z'):
            return 3 + 6
        case ('C', 'X'):
            return 2 + 0
        case ('C', 'Y'):
            return 3 + 3
        case ('C', 'Z'):
            return 1 + 6
        case _:
            assert False, repr(round)


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        rounds = [tuple(line.split()) for line in f]
    total_new_score = sum(new_score(round) for round in rounds)
    print('part 2:', total_new_score)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
