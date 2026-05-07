from collections import namedtuple
import sys


SHORTEST = 0
TALLEST = 9

ROTATIONS = 4


Tree = namedtuple('Tree', ['height', 'visible'], defaults=[False])


def parse_trees(trees_string):
    tree_rows = []
    for line in trees_string.strip().split('\n'):
        heights = map(int, line.strip())
        trees = [Tree(height=height) for height in heights]
        tree_rows.append(trees)
    row_lengths = set(map(len, tree_rows))
    assert len(row_lengths) == 1
    return tree_rows


def rotated_90_cw(trees):
    n_rows, n_cols = len(trees), len(trees[0])
    new_rows = []
    for x in range(n_cols):
        new_rows.append([])
        for y in reversed(range(n_rows)):
            new_rows[-1].append(trees[y][x])
    return new_rows


def view_trees(trees):
    for row in trees:
        tallest_tree_yet = SHORTEST - 1
        for i, tree in enumerate(row):
            if tree.height > tallest_tree_yet:
                tallest_tree_yet = tree.height
                row[i] = Tree(height=tree.height, visible=True)
            if tallest_tree_yet >= TALLEST:
                break


def count_visible_trees(trees):
    tally = 0
    for row in trees:
        for tree in row:
            if tree.visible:
                tally += 1
    return tally


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        trees = parse_trees(f.read())
    for i in range(ROTATIONS):
        if i > 0:
            trees = rotated_90_cw(trees)
        view_trees(trees)
    trees_visible = count_visible_trees(trees)
    print('part 1:', trees_visible)


def product(it):
    p = 1
    for i in it:
        p *= i
    return p


def compute_scenic_score(trees, my_x, my_y):
    my_height = trees[my_y][my_x].height
    distances = []

    x = my_x - 1
    while x >= 0 and trees[my_y][x].height < my_height:
        x -= 1
    x = max(x, 0)
    distances.append(my_x - x)

    x = my_x + 1
    while x < len(trees[0]) and trees[my_y][x].height < my_height:
        x += 1
    x = min(x, len(trees[0]) - 1)
    distances.append(x - my_x)

    y = my_y - 1
    while y >= 0 and trees[y][my_x].height < my_height:
        y -= 1
    y = max(y, 0)
    distances.append(my_y - y)

    y = my_y + 1
    while y < len(trees) and trees[y][my_x].height < my_height:
        y += 1
    y = min(y, len(trees) - 1)
    distances.append(y - my_y)

    return product(distances)


def iter_scenic_scores(trees):
    for y, row in enumerate(trees):
        for x, _tree in enumerate(row):
            yield compute_scenic_score(trees, x, y)


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        trees = parse_trees(f.read())
    scenic_scores = iter_scenic_scores(trees)
    print('part 2:', max(scenic_scores))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
