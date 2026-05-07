from collections import namedtuple
import sys


PROMPT_CHAR = '$'
DIR_KEYWORD = 'dir'

CHANGE_CMD = 'cd'
LIST_CMD = 'ls'

ROOT_DIR = '/'
PARENT_DIR = '..'


CmdEntry = namedtuple('Command', ['name', 'arg', 'items'])
DirEntry = namedtuple('DirEntry', ['name'])
FileEntry = namedtuple('FileEntry', ['name', 'size'])


def parse_terminal_output(terminal_output_string):
    lines = terminal_output_string.strip().split('\n')

    output = []
    in_list_mode = False
    for line in lines:
        parts = line.strip().split()

        # We are parsing a user command on this line
        if parts[0] == PROMPT_CHAR:
            assert 2 <= len(parts) <= 3
            name = parts[1]
            arg = parts[2] if len(parts) == 3 else None
            if name == CHANGE_CMD:
                in_list_mode = False
                assert arg is not None
                items = None
            elif name == LIST_CMD:
                in_list_mode = True
                assert arg is None
                items = []
            else:
                raise ValueError(f'unknown command {name!r}')
            output.append(CmdEntry(name=name, arg=arg, items=items))

        # We must be reading a list of items from ls
        else:
            assert in_list_mode
            list_items = output[-1].items
            if parts[0] == DIR_KEYWORD:
                _, name = parts
                list_items.append(DirEntry(name=name))
            else:
                size, name = parts
                list_items.append(FileEntry(name=name, size=int(size)))

    return output


def build_filesystem(terminal_output):
    filesystem = {ROOT_DIR: {}}
    current_dir = filesystem
    path_stack = []

    for command in terminal_output:

        if command.name == CHANGE_CMD and command.arg != PARENT_DIR:
            path_stack.append(current_dir)
            current_dir = current_dir[command.arg]

        elif command.name == CHANGE_CMD and command.arg == PARENT_DIR:
            current_dir = path_stack.pop()

        elif command.name == LIST_CMD:
            for item in command.items:
                if isinstance(item, DirEntry):
                    current_dir[item.name] = {}
                elif isinstance(item, FileEntry):
                    current_dir[item.name] = item.size
                else:
                    raise TypeError(f'bad list item type: {type(item)}')

        else:
            raise ValueError(f'unknown command {command.name!r}')

    return filesystem


class DirectoryScanner:

    def __init__(self, filesystem):
        self.filesystem = filesystem
        self.all_dir_sizes = []

    def run(self, directory=None):
        if directory is None:
            directory = self.filesystem[ROOT_DIR]

        total_size = 0
        for item in directory.values():

            if isinstance(item, int):
                total_size += item
            else:
                self.run(directory=item)
                total_size += self.all_dir_sizes[-1]

        self.all_dir_sizes.append(total_size)

    def report(self):
        return iter(self.all_dir_sizes)


MAX_DIR_SIZE = 100_000


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        terminal_output = parse_terminal_output(f.read())
    filesystem = build_filesystem(terminal_output)
    scanner = DirectoryScanner(filesystem)
    scanner.run()
    sizes_sum = sum(size for size in scanner.report() if size <= MAX_DIR_SIZE)
    print('part 1:', sizes_sum)


TOTAL_DISK_SPACE = 70_000_000
NEEDED_DISK_SPACE = 30_000_000


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        terminal_output = parse_terminal_output(f.read())
    filesystem = build_filesystem(terminal_output)
    scanner = DirectoryScanner(filesystem)
    scanner.run()
    sizes = list(scanner.report())
    root_size = max(sizes)
    total_free_space = TOTAL_DISK_SPACE - root_size
    still_need_to_free_up = NEEDED_DISK_SPACE - total_free_space
    dirs_we_could_delete = [
        size for size in sizes if size >= still_need_to_free_up
    ]
    print('part 2:', min(dirs_we_could_delete))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
