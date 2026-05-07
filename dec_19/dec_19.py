from dataclasses import dataclass
import re
import sys
from typing import Final, Self

import pulp as pl


GEODES: Final[str] = 'geodes'
OBSIDIAN: Final[str] = 'obsidian'
CLAY: Final[str] = 'clay'
ORE: Final[str] = 'ore'

RESOURCE_NAMES: Final[frozenset[str]] = frozenset({
    GEODES, OBSIDIAN, CLAY, ORE,
})


@dataclass(frozen=True, match_args=False, kw_only=True, slots=True)
class Resources:
    geodes: int = 0
    obsidian: int = 0
    clay: int = 0
    ore: int = 0

    @classmethod
    def parse(cls, resources_string: str) -> Self:
        mapping: dict[str, int] = {}
        for resource_string in resources_string.split(' and '):
            number_string, name = resource_string.strip().split()
            assert name in RESOURCE_NAMES and name not in mapping
            mapping[name] = int(number_string)

        return cls(
            geodes=mapping.get(GEODES, 0),
            obsidian=mapping.get(OBSIDIAN, 0),
            clay=mapping.get(CLAY, 0),
            ore=mapping.get(ORE, 0),
        )

    def get(self, resource_name: str) -> int:
        if resource_name == GEODES:
            return self.geodes
        if resource_name == OBSIDIAN:
            return self.obsidian
        if resource_name == CLAY:
            return self.clay
        if resource_name == ORE:
            return self.ore
        raise ValueError(f'invalid resource name: {resource_name!r}')


@dataclass(frozen=True, match_args=False, kw_only=True, slots=True)
class Blueprint:
    id_number: int
    ore_bot_cost: Resources
    clay_bot_cost: Resources
    obsidian_bot_cost: Resources
    geode_bot_cost: Resources

    def get(self, bot_resource_name: str) -> Resources:
        if bot_resource_name == ORE:
            return self.ore_bot_cost
        if bot_resource_name == CLAY:
            return self.clay_bot_cost
        if bot_resource_name == OBSIDIAN:
            return self.obsidian_bot_cost
        if bot_resource_name == GEODES:
            return self.geode_bot_cost
        raise ValueError(f'invalid bot resource name: {bot_resource_name!r}')


BLUEPRINT_REGEX: Final[re.Pattern[str]] = re.compile(
    (
        r'Blueprint ([0-9]+):\s+'
        + r'Each ore robot costs ([0-9a-z ]+)\.\s+'
        + r'Each clay robot costs ([0-9a-z ]+)\.\s+'
        + r'Each obsidian robot costs ([0-9a-z ]+)\.\s+'
        + r'Each geode robot costs ([0-9a-z ]+)\.'
    ),
    re.MULTILINE | re.ASCII,
)


def parse_blueprints(blueprints_string: str) -> list[Blueprint]:
    blueprints: list[Blueprint] = []

    for match in BLUEPRINT_REGEX.finditer(blueprints_string):

        id_number = int(str(match.group(1)))
        ore_bot_cost = Resources.parse(str(match.group(2)))
        clay_bot_cost = Resources.parse(str(match.group(3)))
        obsidian_bot_cost = Resources.parse(str(match.group(4)))
        geode_bot_cost = Resources.parse(str(match.group(5)))

        blueprint = Blueprint(
            id_number=id_number,
            ore_bot_cost=ore_bot_cost,
            clay_bot_cost=clay_bot_cost,
            obsidian_bot_cost=obsidian_bot_cost,
            geode_bot_cost=geode_bot_cost,
        )
        blueprints.append(blueprint)

    return blueprints


def minute_int_to_str(minute_int: int) -> str:
    return f'minute_{minute_int:02d}'


def minute_str_to_int(minute_str: str) -> int:
    return int(minute_str.removeprefix('minute_'))


def previous_minute_str(minute_str: str) -> str:
    minute_int = minute_str_to_int(minute_str)
    return minute_int_to_str(minute_int - 1)


def find_max_geodes(
    blueprint: Blueprint,
    total_minutes: int,
    starting_robots: Resources,
    starting_inventory: Resources,
) -> int:
    problem = pl.LpProblem(
        f'max_geodes__blueprint_{blueprint.id_number}', pl.LpMaximize,
    )

    minute_zero = minute_int_to_str(0)
    minutes = [minute_int_to_str(m + 1) for m in range(total_minutes)]
    resources = sorted(RESOURCE_NAMES)
    minutes_x_resources = [
        (minute, resource) for minute in minutes for resource in resources
    ]

    # Decision variables for what we build each minute
    building_robot: dict[tuple[str, str], pl.LpVariable] = {}
    for minute, bot_type in minutes_x_resources:
        building_robot[minute, bot_type] = pl.LpVariable(
            f'building_robot__{minute}__{bot_type}', cat=pl.LpBinary,
        )
        building_robot[minute, bot_type].setInitialValue(0)

    # Build at most one robot per minute
    for minute in minutes:
        num_building_robots = sum(
            building_robot[minute, bot_type] for bot_type in resources
        )
        problem += (num_building_robots <= 1, f'limit_building__{minute}',)

    # Robot counts at the *end* of each minute
    robots: dict[tuple[str, str], pl.LpAffineExpression] = {}
    for bot_type in resources:
        robots[minute_zero, bot_type] = (
            pl.LpAffineExpression() + starting_robots.get(bot_type)
        )
    for minute, bot_type in minutes_x_resources:
        previous_minute = previous_minute_str(minute)
        robots[minute, bot_type] = (
            robots[previous_minute, bot_type]
            + building_robot[minute, bot_type]
        )

    # Costs for resources spent building robots each minute
    costs: dict[tuple[str, str], pl.LpAffineExpression] = {}
    for minute, resource in minutes_x_resources:
        costs[minute, resource] = pl.LpAffineExpression()
        for bot_type in resources:
            costs[minute, resource] += (
                blueprint.get(bot_type).get(resource)
                * building_robot[minute, bot_type]
            )

    # Income from robots collecting resources each minute
    income: dict[tuple[str, str], pl.LpAffineExpression] = {}
    for minute, resource in minutes_x_resources:
        previous_minute = previous_minute_str(minute)
        bot_type = resource
        income[minute, resource] = 1 * robots[previous_minute, bot_type]

    # Inventory resources at the *end* of each minute
    inventory: dict[tuple[str, str], pl.LpAffineExpression] = {}
    for resource in RESOURCE_NAMES:
        inventory[minute_zero, resource] = (
            pl.LpAffineExpression() + starting_inventory.get(resource)
        )
    for minute in minutes:
        previous_minute = previous_minute_str(minute)
        for resource in RESOURCE_NAMES:
            inventory[minute, resource] = (
                inventory[previous_minute, resource]
                - costs[minute, resource] + income[minute, resource]
            )

    # Prevent overspending resources we technically haven't collected yet
    for minute, resource in minutes_x_resources:
        previous_minute = previous_minute_str(minute)
        balance = (
            inventory[previous_minute, resource] - costs[minute, resource]
        )
        problem += (balance >= 0, f'no_overspending__{minute}__{resource}')

    # Objective for maximizing final geode count
    last_minute = minute_int_to_str(total_minutes)
    geodes_objective = inventory[last_minute, GEODES]
    problem += (geodes_objective, 'geodes_objective')

    solver = pl.getSolver('HiGHS', msg=False, warmStart=True)
    problem.solve(solver)
    assert problem.status == pl.LpStatusOptimal

    value = pl.value(inventory[last_minute, GEODES])
    assert isinstance(value, float)
    return round(value)


INITIAL_MINUTES: Final[int] = 24
INITIAL_ROBOTS: Final[Resources] = Resources(ore=1)
INITIAL_INVENTORY: Final[Resources] = Resources()


def determine_quality_level(blueprint: Blueprint) -> int:
    max_geodes = find_max_geodes(
        blueprint, INITIAL_MINUTES, INITIAL_ROBOTS, INITIAL_INVENTORY,
    )
    return blueprint.id_number * max_geodes


def part_1(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        blueprints = parse_blueprints(f.read())
    sum_of_quality_levels = 0
    for blueprint in blueprints:
        quality_level = determine_quality_level(blueprint)
        sum_of_quality_levels += quality_level
    print('part 1:', sum_of_quality_levels)


INITIAL_MINUTES_2: Final[int] = 32
REMAINING_BLUEPRINTS: Final[int] = 3


def part_2(fname: str) -> None:
    with open(fname, 'r', encoding='ascii') as f:
        blueprints = parse_blueprints(f.read())
    blueprints = blueprints[:REMAINING_BLUEPRINTS]
    product_of_max_geodes = 1
    for blueprint in blueprints:
        max_geodes = find_max_geodes(
            blueprint, INITIAL_MINUTES_2, INITIAL_ROBOTS, INITIAL_INVENTORY,
        )
        product_of_max_geodes *= max_geodes
    print('part 2:', product_of_max_geodes)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
