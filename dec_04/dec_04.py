import sys


class Assignment:

    def __init__(self, assignment_string):
        self.lo, self.hi = map(int, assignment_string.strip().split('-'))
        assert self.lo <= self.hi

    def contains(self, other):
        return self.lo <= other.lo and other.hi <= self.hi


def parse_assignment_pair(pair_string):
    return tuple(map(Assignment, pair_string.strip().split(',')))


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        assignment_pairs = [
            parse_assignment_pair(line)
            for line in f.read().strip().split('\n')
        ]
    fully_contained_tally = 0
    for assignment_1, assignment_2 in assignment_pairs:
        if assignment_1.contains(assignment_2):
            fully_contained_tally += 1
        elif assignment_2.contains(assignment_1):
            fully_contained_tally += 1
    print('part 1:', fully_contained_tally)


def overlap(assignment_1, assignment_2):
    if assignment_1.hi < assignment_2.lo:
        return False
    if assignment_2.hi < assignment_1.lo:
        return False
    return True


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        assignment_pairs = [
            parse_assignment_pair(line)
            for line in f.read().strip().split('\n')
        ]
    overlapping_tally = 0
    for assignment_1, assignment_2 in assignment_pairs:
        if overlap(assignment_1, assignment_2):
            overlapping_tally += 1
    print('part 2:', overlapping_tally)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
