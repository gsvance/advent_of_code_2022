import sys


def parse_elf(string):
    return tuple(map(int, string.split('\n')))


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        elves = list(map(parse_elf, f.read().strip().split('\n\n')))
    print('part 1:', max(sum(elf) for elf in elves))


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        elves = list(map(parse_elf, f.read().strip().split('\n\n')))
    elves.sort(key=sum, reverse=True)
    print('part 2:', sum(sum(elf) for elf in elves[:3]))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
