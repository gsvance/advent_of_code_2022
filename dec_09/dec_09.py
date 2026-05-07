from collections import namedtuple
import sys


Point = namedtuple('Point', ['x', 'y'])


def add_points(p1, p2):
    return Point(p1.x + p2.x, p1.y + p2.y)


MOVES = {
    'L': Point(-1, 0),
    'R': Point(+1, 0),
    'U': Point(0, +1),
    'D': Point(0, -1),
}


def parse_moves(moves_string):
    moves = []
    for line in moves_string.strip().split('\n'):
        direction, number = line.strip().split()
        moves.extend([MOVES[direction]] * int(number))
    return moves


def tail_follow(head, tail):
    dx = head.x - tail.x
    dy = head.y - tail.y

    # Already touching
    if abs(dx) < 2 and abs(dy) < 2:
        return tail

    # Two steps away in the same row
    if abs(dx) == 2 and dy == 0:
        return add_points(tail, Point(dx // abs(dx), 0))

    # Two steps away in the same column
    if abs(dy) == 2 and dx == 0:
        return add_points(tail, Point(0, dy // abs(dy)))

    # Not in the same row or the same column
    return add_points(tail, Point(dx // abs(dx), dy // abs(dy)))


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        moves = parse_moves(f.read())
    head, tail = Point(0, 0), Point(0, 0)
    tail_visited = set()
    tail_visited.add(tail)
    for move in moves:
        head = add_points(head, move)
        tail = tail_follow(head, tail)
        tail_visited.add(tail)
    print('part 1:', len(tail_visited))


ROPE_LENGTH = 10


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        moves = parse_moves(f.read())
    rope = [Point(0, 0)] * ROPE_LENGTH
    tail_visited = set()
    tail_visited.add(rope[-1])
    for move in moves:
        rope[0] = add_points(rope[0], move)
        for i in range(1, ROPE_LENGTH):
            rope[i] = tail_follow(rope[i - 1], rope[i])
            tail_visited.add(rope[-1])
    print('part 2:', len(tail_visited))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
