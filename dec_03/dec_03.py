import sys


def find_item_in_both(rucksack):
    half = len(rucksack) // 2
    left = set(rucksack[:half])
    right = set(rucksack[half:])
    both = left & right
    return both.pop()


def priority(item):
    if ord('a') <= ord(item) <= ord('z'):
        return ord(item) - ord('a') + 1
    if ord('A') <= ord(item) <= ord('Z'):
        return ord(item) - ord('A') + 27


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        rucksacks = [line for line in f.read().strip().split('\n')]
    items_in_both = [find_item_in_both(rucksack) for rucksack in rucksacks]
    print('part 1:', sum(priority(item) for item in items_in_both))


def find_badge_item(group):
    intersect = set(group[0])
    for rucksack in group[1:]:
        intersect = intersect & set(rucksack)
    return intersect.pop()


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        rucksacks = [line for line in f.read().strip().split('\n')]
    group_size = 3
    sum_of_priorities = 0
    for i in range(len(rucksacks) // group_size):
        a = group_size * i
        b = a + group_size
        group = rucksacks[a:b]
        badge_item = find_badge_item(group)
        sum_of_priorities += priority(badge_item)
    print('part 2:', sum_of_priorities)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
