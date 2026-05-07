from collections import namedtuple
from pathlib import Path
import re
import sys


Point = namedtuple('Point', ['x', 'y'])
Interval = namedtuple('Interval', ['lo', 'hi'])


SENSOR_DATA_REGEX = re.compile(
    r'^Sensor at x=([-0-9]+), y=([-0-9]+):'
    r' closest beacon is at x=([-0-9]+), y=([-0-9]+)$',
    re.MULTILINE,
)


def parse_sensor_data(sensor_data_string):
    data = []
    for match in SENSOR_DATA_REGEX.finditer(sensor_data_string):
        sensor_x = int(match.group(1))
        sensor_y = int(match.group(2))
        beacon_x = int(match.group(3))
        beacon_y = int(match.group(4))
        sensor = Point(sensor_x, sensor_y)
        beacon = Point(beacon_x, beacon_y)
        data.append((sensor, beacon))
    return data


def manhattan_distance(point_1, point_2):
    delta_x = point_2.x - point_1.x
    delta_y = point_2.y - point_1.y
    return abs(delta_x) + abs(delta_y)


def manhattan_circle_interval(center, radius, y_value):
    vertical_distance = abs(center.y - y_value)
    if vertical_distance > radius:
        return None
    additional_distance = radius - vertical_distance
    lo_x = center.x - additional_distance
    hi_x = center.x + additional_distance
    return Interval(lo_x, hi_x)


def intervals_touch(interval_1, interval_2):
    if interval_1.hi + 1 < interval_2.lo:
        return False
    if interval_2.hi + 1 < interval_1.lo:
        return False
    return True


def merge_intervals(interval_1, interval_2):
    new_lo = min(interval_1.lo, interval_2.lo)
    new_hi = max(interval_1.hi, interval_2.hi)
    return Interval(new_lo, new_hi)


def interval_contains(interval, x_value):
    return interval.lo <= x_value <= interval.hi


def interval_length(interval):
    return interval.hi - interval.lo + 1


def split_interval(interval, x_value):
    if interval_length(interval) == 1:
        return []
    if x_value == interval.lo:
        return [Interval(interval.lo + 1, interval.hi)]
    if x_value == interval.hi:
        return [Interval(interval.lo, interval.hi - 1)]
    lower = Interval(interval.lo, x_value - 1)
    upper = Interval(x_value + 1, interval.hi)
    return [lower, upper]


class ClosedIntervalSet:

    def __init__(self):
        self.intervals = []

    def add_interval(self, interval):
        self.intervals.append(interval)
        num_intervals_changed = True
        while num_intervals_changed:
            num_intervals = len(self.intervals)
            self._consolidate()
            num_intervals_changed = len(self.intervals) != num_intervals

    def _consolidate(self):
        self.intervals.sort(key=lambda i: i.lo)
        new_intervals = []
        i = 0
        while i < len(self.intervals):
            if i == len(self.intervals) - 1:
                new_intervals.append(self.intervals[i])
                i += 1
                continue
            interval_1 = self.intervals[i]
            interval_2 = self.intervals[i + 1]
            if intervals_touch(interval_1, interval_2):
                merged = merge_intervals(interval_1, interval_2)
                new_intervals.append(merged)
                i += 2
            else:
                new_intervals.append(interval_1)
                i += 1
        self.intervals = new_intervals
        self.intervals.sort(key=lambda i: i.lo)

    def remove_point(self, x_value):
        new_intervals = []
        for interval in self.intervals:
            if interval_contains(interval, x_value):
                new_intervals.extend(split_interval(interval, x_value))
            else:
                new_intervals.append(interval)
        self.intervals = new_intervals

    def __len__(self):
        length = 0
        for interval in self.intervals:
            length += interval_length(interval)
        return length


ROW_OF_INTEREST = {
    'example_1': 10,
    'input': 2_000_000,
}


def part_1(fname):
    with open(fname, 'r', encoding='ascii') as f:
        sensor_data = parse_sensor_data(f.read())
    y_of_interest = ROW_OF_INTEREST[Path(fname).stem]
    excluded_x_positions = ClosedIntervalSet()
    for sensor, beacon in sensor_data:
        radius = manhattan_distance(sensor, beacon)
        interval = manhattan_circle_interval(sensor, radius, y_of_interest)
        if interval is not None:
            excluded_x_positions.add_interval(interval)
    for beacon in {beacon for _sensor, beacon in sensor_data}:
        if beacon.y == y_of_interest:
            excluded_x_positions.remove_point(beacon.x)
    num_excluded_points = len(excluded_x_positions)
    print('part 1:', num_excluded_points)


class ClosedIntervalSet2(ClosedIntervalSet):

    def trim_down(self, min_max_interval):
        new_intervals = []
        for interval in self.intervals:
            if interval_contains(interval, min_max_interval.lo - 1):
                split = split_interval(interval, min_max_interval.lo - 1)
                assert len(split) in (1, 2)
                interval = split.pop()
            if interval_contains(interval, min_max_interval.hi + 1):
                split = split_interval(interval, min_max_interval.hi + 1)
                assert len(split) in (1, 2)
                interval = split.pop(0)
            new_intervals.append(interval)
        self.intervals = new_intervals

    def find_hole(self):
        assert len(self.intervals) == 2
        interval_1 = self.intervals[0]
        interval_2 = self.intervals[1]
        assert interval_1.hi + 2 == interval_2.lo
        return interval_1.hi + 1


TUNING_FREQUENCY_X_MULTIPLIER = 4_000_000


def determine_tuning_frequency(distress_beacon):
    tuning_frequency = distress_beacon.x * TUNING_FREQUENCY_X_MULTIPLIER
    tuning_frequency += distress_beacon.y
    return tuning_frequency


MIN_X_OR_Y = {
    'example_1': 0,
    'input': 0,
}
MAX_X_OR_Y = {
    'example_1': 20,
    'input': 4_000_000,
}


def part_2(fname):
    with open(fname, 'r', encoding='ascii') as f:
        sensor_data = parse_sensor_data(f.read())
    min_x_or_y = MIN_X_OR_Y[Path(fname).stem]
    max_x_or_y = MAX_X_OR_Y[Path(fname).stem]
    x_search_interval = Interval(min_x_or_y, max_x_or_y)
    possible_distress_beacons = []
    for y in range(min_x_or_y, max_x_or_y + 1):
        excluded_x_positions = ClosedIntervalSet2()
        for sensor, beacon in sensor_data:
            radius = manhattan_distance(sensor, beacon)
            interval = manhattan_circle_interval(sensor, radius, y)
            if interval is not None:
                excluded_x_positions.add_interval(interval)
        excluded_x_positions.trim_down(x_search_interval)
        if len(excluded_x_positions) < interval_length(x_search_interval):
            non_excluded_x = excluded_x_positions.find_hole()
            possible_distress_beacons.append(Point(non_excluded_x, y))
    assert len(possible_distress_beacons) == 1
    distress_beacon = possible_distress_beacons.pop()
    tuning_frequency = determine_tuning_frequency(distress_beacon)
    print('part 2:', tuning_frequency)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
