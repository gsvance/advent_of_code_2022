from collections.abc import Iterable
from dataclasses import dataclass, field
import re
import sys
from typing import Final


@dataclass(frozen=True, match_args=False, slots=True)
class ValveData:
    name: str
    flow_rate: int
    tunnels_to: frozenset[str]

    def __post_init__(self) -> None:
        assert len(self.name) == 2
        assert self.name.isalpha()
        assert self.name.upper() == self.name
        assert self.flow_rate >= 0
        assert len(self.tunnels_to) > 0


VALVE_REPORT_REGEX: Final[re.Pattern[str]] = re.compile(
    (
        r'^Valve ([A-Z]{2}) has flow rate=([0-9]+); '
        + r'tunnels? leads? to valves? ([A-Z, ]{2,})$'
    ),
    re.MULTILINE,
)


def parse_valves(device_report: str) -> frozenset[ValveData]:
    valves: set[ValveData] = set()
    for match in VALVE_REPORT_REGEX.finditer(device_report):
        name = str(match.group(1))
        flow_rate = int(str(match.group(2)))
        tunnels_to = frozenset(str(match.group(3)).strip().split(', '))
        valves.add(ValveData(name, flow_rate, tunnels_to))
    return frozenset(valves)


HUGE: Final[int] = 2**63 - 1


class VolcanoMap:

    def __init__(self, valves: frozenset[ValveData]) -> None:
        self.valve_flow_rates: Final[dict[str, int]] = {
            valve.name: valve.flow_rate for valve in valves
        }
        self.tunnels: Final[frozenset[tuple[str, str]]] = frozenset(
            (valve_a.name, valve_b_name)
            for valve_a in valves
            for valve_b_name in valve_a.tunnels_to
        )

        self.saved_travel_times: dict[tuple[str, str], int] = {}

    def get_flow_rate(self, valve: str) -> int:
        return self.valve_flow_rates[valve]

    def iter_working_valves(self) -> Iterable[str]:
        return (
            valve for (valve, flow_rate) in self.valve_flow_rates.items()
            if flow_rate > 0
        )

    def iter_neighbor_valves(self, valve: str) -> Iterable[str]:
        return (
            valve_b for (valve_a, valve_b) in self.tunnels if valve_a == valve
        )

    def get_travel_time(self, valve_a: str, valve_b: str) -> int:
        try:
            return self.saved_travel_times[valve_a, valve_b]
        except KeyError:
            pass

        frontier: set[str] = {valve_a}
        travel_time: dict[str, int] = {valve_a: 0}

        while len(frontier) > 0:
            current_valve = min(
                frontier, key=lambda valve: travel_time.get(valve, HUGE)
            )
            frontier.remove(current_valve)
            for neighbor_valve in self.iter_neighbor_valves(current_valve):
                new_travel_time = travel_time[current_valve] + 1  # minute
                if new_travel_time < travel_time.get(neighbor_valve, HUGE):
                    frontier.add(neighbor_valve)
                    travel_time[neighbor_valve] = new_travel_time

        for valve, time in travel_time.items():
            self.saved_travel_times[valve_a, valve] = time
            self.saved_travel_times[valve, valve_a] = time

        return self.saved_travel_times[valve_a, valve_b]


@dataclass(eq=False, frozen=True, match_args=False, slots=True)
class VolcanoChange:
    minutes_spent: int
    old_location: str
    new_location: str
    opened_valve: str
    pressure_change: int


@dataclass(eq=False, match_args=False, slots=True)
class VolcanoState:
    minutes_remaining: int
    location: str = 'AA'
    open_valves: set[str] = field(default_factory=set)
    pressure_released: int = 0

    def apply_change(self, change: VolcanoChange) -> None:
        self.minutes_remaining -= change.minutes_spent
        self.location = change.new_location
        self.open_valves.add(change.opened_valve)
        self.pressure_released += change.pressure_change

    def reverse_change(self, change: VolcanoChange) -> None:
        self.minutes_remaining += change.minutes_spent
        self.location = change.old_location
        self.open_valves.remove(change.opened_valve)
        self.pressure_released -= change.pressure_change


def change_from_opening_valve(
    volcano_map: VolcanoMap, state: VolcanoState, valve: str,
) -> VolcanoChange:
    cost_in_minutes = volcano_map.get_travel_time(state.location, valve)
    cost_in_minutes += 1  # One minute to *open* valve

    minutes_open = max(state.minutes_remaining - cost_in_minutes, 0)
    pressure_released = volcano_map.get_flow_rate(valve) * minutes_open

    return VolcanoChange(
        minutes_spent=cost_in_minutes,
        old_location=state.location,
        new_location=valve,
        opened_valve=valve,
        pressure_change=pressure_released,
    )


STOP: Final[str] = 'STOP'


def change_from_stopping(state: VolcanoState) -> VolcanoChange:
    return VolcanoChange(
        minutes_spent=state.minutes_remaining,
        old_location=state.location,
        new_location=STOP,
        opened_valve=STOP,
        pressure_change=0,
    )


def compute_outcomes(
    best_outcomes: dict[frozenset[str], int],
    volcano_map: VolcanoMap,
    state: VolcanoState,
) -> None:
    working_valves = frozenset(volcano_map.iter_working_valves())
    openable_valves = frozenset(working_valves - state.open_valves)

    if state.minutes_remaining == 0 or len(openable_valves) == 0:
        valve_set = frozenset(state.open_valves)
        best_outcomes[valve_set] = max(
            state.pressure_released, best_outcomes.get(valve_set, 0)
        )
        return

    for valve in openable_valves:
        change = change_from_opening_valve(volcano_map, state, valve)
        state.apply_change(change)
        if state.minutes_remaining >= 0:
            compute_outcomes(best_outcomes, volcano_map, state)
        state.reverse_change(change)

    change = change_from_stopping(state)
    state.apply_change(change)
    compute_outcomes(best_outcomes, volcano_map, state)
    state.reverse_change(change)


def find_best_outcomes(
    volcano_map: VolcanoMap, total_minutes: int,
) -> dict[frozenset[str], int]:
    best_outcomes: dict[frozenset[str], int] = {}
    initial_state = VolcanoState(total_minutes)
    compute_outcomes(best_outcomes, volcano_map, initial_state)
    return best_outcomes


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        valves = parse_valves(f.read())
    volcano_map = VolcanoMap(valves)
    best_outcomes = find_best_outcomes(volcano_map, 30)
    most_pressure = max(best_outcomes.values())
    print('part 1:', most_pressure)


STOP_SET: Final[frozenset[str]] = frozenset({STOP})
EMPTY_SET: Final[frozenset[str]] = frozenset()


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        valves = parse_valves(f.read())
    volcano_map = VolcanoMap(valves)
    best_outcomes = find_best_outcomes(volcano_map, 26)
    most_pressure = 0
    for my_valves, my_pressure in best_outcomes.items():
        for elephant_valves, elephant_pressure in best_outcomes.items():
            repeated_valves = my_valves.intersection(elephant_valves)
            disjoint_valve_sets = repeated_valves in (EMPTY_SET, STOP_SET)
            if not disjoint_valve_sets:
                continue
            most_pressure = max(my_pressure + elephant_pressure, most_pressure)
    print('part 2:', most_pressure)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
