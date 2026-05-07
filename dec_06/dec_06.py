import sys


SOP_MARKER_LENGTH = 4


def detect_sop_marker(datastream_buffer):
    processed_characters = 0
    processed_characters += SOP_MARKER_LENGTH
    while processed_characters <= len(datastream_buffer):
        start_index = processed_characters - SOP_MARKER_LENGTH
        end_index = processed_characters
        most_recent = datastream_buffer[start_index:end_index]
        if len(set(most_recent)) == SOP_MARKER_LENGTH:
            return processed_characters
        processed_characters += 1
    raise RuntimeError('end of datastream buffer')


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        datastream_buffer = f.read().strip()
    print('part 1:', detect_sop_marker(datastream_buffer))


SOM_MARKER_LENGTH = 14


def detect_som_marker(datastream_buffer):
    processed_characters = 0
    processed_characters += SOM_MARKER_LENGTH
    while processed_characters <= len(datastream_buffer):
        start_index = processed_characters - SOM_MARKER_LENGTH
        end_index = processed_characters
        most_recent = datastream_buffer[start_index:end_index]
        if len(set(most_recent)) == SOM_MARKER_LENGTH:
            return processed_characters
        processed_characters += 1
    raise RuntimeError('end of datastream buffer')


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        datastream_buffer = f.read().strip()
    print('part 2:', detect_som_marker(datastream_buffer))


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
