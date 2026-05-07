from collections import namedtuple
import sys


ADDX = 'addx'
NOOP = 'noop'

Instruction = namedtuple('Instruction', ['name', 'arg'])


def parse_program(program_string):
    instructions = []
    for line in program_string.strip().split('\n'):
        parts = line.strip().split()
        if parts[0] == ADDX and len(parts) == 2:
            v = int(parts[1])
            instructions.append(Instruction(name=ADDX, arg=v))
        elif parts[0] == NOOP and len(parts) == 1:
            instructions.append(Instruction(name=NOOP, arg=None))
        else:
            raise ValueError(f'bad instruction: {line.strip()!r}')
    return instructions


X_START = 1

N_CYCLES = {ADDX: 2, NOOP: 1}


class ClockCPU:

    def __init__(self):
        self.x_register = X_START
        self.x_history = [X_START]
        self.most_recently_started_cycle = 0
        self.current_instruction = None
        self.current_instruction_cycles_remaining = 0

    def cycle(self):
        assert self.current_instruction is not None
        self.most_recently_started_cycle += 1
        assert len(self.x_history) == self.most_recently_started_cycle
        self.x_history.append(self.x_register)
        self.current_instruction_cycles_remaining -= 1
        if self.current_instruction_cycles_remaining == 0:
            if self.current_instruction.name == ADDX:
                self.x_register += self.current_instruction.arg
            self.current_instruction = None

    def run(self, program):
        for instruction in program:
            self.current_instruction = instruction
            cycles_needed = N_CYCLES[instruction.name]
            self.current_instruction_cycles_remaining = cycles_needed
            while self.current_instruction is not None:
                self.cycle()

    def signal_strength(self, cycle):
        return cycle * self.x_history[cycle]


INTERESTING_CYCLES = [20, 60, 100, 140, 180, 220]


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        program = parse_program(f.read())
    cpu = ClockCPU()
    cpu.run(program)
    sum_of_signal_strengths = sum(
        cpu.signal_strength(cycle) for cycle in INTERESTING_CYCLES
    )
    print('part 1:', sum_of_signal_strengths)


CRT_SPRITE_WIDTH = 3
CRT_SPRITE_RADIUS = (CRT_SPRITE_WIDTH - 1) // 2

CRT_PIXELS_WIDE = 40
CRT_PIXELS_HIGH = 6
CRT_PIXELS_TOTAL = CRT_PIXELS_WIDE * CRT_PIXELS_HIGH

CRT_LIT_PIXEL = '#'
CRT_DARK_PIXEL = '.'


class ClockCRT:

    def __init__(self):
        self.pixel_rows = []
        for _ in range(CRT_PIXELS_HIGH):
            self.pixel_rows.append(['?'] * CRT_PIXELS_WIDE)

    def run(self, x_values):
        for cycle_number, x_value in enumerate(x_values[1:], start=1):
            crt_y = ((cycle_number - 1) % CRT_PIXELS_TOTAL) // CRT_PIXELS_WIDE
            crt_x = ((cycle_number - 1) % CRT_PIXELS_TOTAL) % CRT_PIXELS_WIDE
            sprite_position = x_value
            if abs(crt_x - sprite_position) <= CRT_SPRITE_RADIUS:
                self.pixel_rows[crt_y][crt_x] = CRT_LIT_PIXEL
            else:
                self.pixel_rows[crt_y][crt_x] = CRT_DARK_PIXEL

    def __str__(self):
        return '\n'.join(''.join(pixel_row) for pixel_row in self.pixel_rows)


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        program = parse_program(f.read())
    cpu = ClockCPU()
    cpu.run(program)
    crt = ClockCRT()
    crt.run(cpu.x_history)
    print('part 2:', crt, sep='\n')


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
