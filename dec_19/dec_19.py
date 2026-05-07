from dataclasses import dataclass
import re
import sys
from typing import Final, Self

from pyomo import environ as pyo
from pyomo import opt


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


def find_max_geodes(
    blueprint: Blueprint,
    total_minutes: int,
    starting_robots: Resources,
    starting_inventory: Resources,
) -> int:
    model = pyo.ConcreteModel()

    model.minutes = pyo.Set(  # type: ignore
        initialize=[minute_int_to_str(m + 1) for m in range(total_minutes)],
    )
    model.resources = pyo.Set(  # type: ignore
        initialize=RESOURCE_NAMES, ordered=False,
    )

    def blueprint_init(_model, bot_type, resource):
        nonlocal blueprint
        return blueprint.get(bot_type).get(resource)
    model.blueprint = pyo.Param(  # type: ignore
        model.resources * model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=blueprint_init,
    )

    def starting_robots_init(_model, resource):
        nonlocal starting_robots
        return starting_robots.get(resource)
    model.starting_robots = pyo.Param(  # type: ignore
        model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=starting_robots_init,
    )

    def starting_inventory_init(_model, resource):
        nonlocal starting_inventory
        return starting_inventory.get(resource)
    model.starting_inventory = pyo.Param(  # type: ignore
        model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=starting_inventory_init,
    )

    model.building_robot = pyo.Var(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        domain=pyo.Binary, initialize=0,
    )

    def bots_variables_init(model, _minute, resource):
        return model.starting_robots[resource]
    model.initial_robots = pyo.Var(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=bots_variables_init,
    )
    model.final_robots = pyo.Var(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=bots_variables_init,
    )

    model.initial_inventory = pyo.Var(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=0,
    )
    model.final_inventory = pyo.Var(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=0,
    )

    model.costs = pyo.Var(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=0,
    )
    model.income = pyo.Var(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        domain=pyo.NonNegativeIntegers, initialize=0,
    )

    def limit_building_rule(model, minute):
        num_building_robots = 0
        for resource in model.resources:
            num_building_robots += model.building_robot[minute, resource]
        return num_building_robots <= 1
    model.limit_building = pyo.Constraint(  # type: ignore
        model.minutes,  # type: ignore
        rule=limit_building_rule,
    )

    def robot_continuity_rule(model, minute, resource):
        minute_int = minute_str_to_int(minute)
        if minute_int == 1:
            return (
                model.initial_robots[minute, resource]
                == model.starting_robots[resource]
            )
        previous_minute = minute_int_to_str(minute_int - 1)
        return (
            model.initial_robots[minute, resource]
            == model.final_robots[previous_minute, resource]
        )
    model.robot_continuity = pyo.Constraint(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        rule=robot_continuity_rule,
    )

    def inventory_continuity_rule(model, minute, resource):
        minute_int = minute_str_to_int(minute)
        if minute_int == 1:
            return (
                model.initial_inventory[minute, resource]
                == model.starting_inventory[resource]
            )
        previous_minute = minute_int_to_str(minute_int - 1)
        return (
            model.initial_inventory[minute, resource]
            == model.final_inventory[previous_minute, resource]
        )
    model.inventory_continuity = pyo.Constraint(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        rule=inventory_continuity_rule,
    )

    def define_costs_rule(model, minute, resource):
        costs = 0
        for bot_type in model.resources:
            costs += (
                model.building_robot[minute, bot_type]
                * model.blueprint[bot_type, resource]
            )
        return model.costs[minute, resource] == costs
    model.define_costs = pyo.Constraint(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        rule=define_costs_rule,
    )

    def define_income_rule(model, minute, resource):
        return (
            model.income[minute, resource]
            == model.initial_robots[minute, resource]
        )
    model.define_income = pyo.Constraint(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        rule=define_income_rule,
    )

    def robot_change_rule(model, minute, resource):
        return (
            model.final_robots[minute, resource]
            == model.initial_robots[minute, resource]
            + model.building_robot[minute, resource]
        )
    model.robot_change = pyo.Constraint(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        rule=robot_change_rule,
    )

    def inventory_change_rule(model, minute, resource):
        return (
            model.final_inventory[minute, resource]
            == model.initial_inventory[minute, resource]
            + model.income[minute, resource]
            - model.costs[minute, resource]
        )
    model.inventory_change = pyo.Constraint(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        rule=inventory_change_rule,
    )

    def no_overspending_rule(model, minute, resource):
        balance = (
            model.initial_inventory[minute, resource]
            - model.costs[minute, resource]
        )
        return balance >= 0
    model.no_overspending = pyo.Constraint(  # type: ignore
        model.minutes * model.resources,  # type: ignore
        rule=no_overspending_rule,
    )

    def geodes_objective_rule(model):
        last_minute = minute_int_to_str(total_minutes)
        return model.final_inventory[last_minute, GEODES]
    model.geodes_objective = pyo.Objective(  # type: ignore
        rule=geodes_objective_rule, sense=pyo.maximize,
    )

    opt.SolverFactory("appsi_highs").solve(model)

    last_minute = minute_int_to_str(total_minutes)
    value = float(pyo.value(
        model.final_inventory[last_minute, GEODES]  # type: ignore
    ))
    return round(value)


INITIAL_MINUTES: Final[int] = 24
INITIAL_ROBOTS: Final[Resources] = Resources(ore=1)
INITIAL_INVENTORY: Final[Resources] = Resources()


def determine_quality_level(blueprint: Blueprint) -> int:
    max_geodes = find_max_geodes(
        blueprint, INITIAL_MINUTES, INITIAL_ROBOTS, INITIAL_INVENTORY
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
            blueprint, INITIAL_MINUTES_2, INITIAL_ROBOTS, INITIAL_INVENTORY
        )
        product_of_max_geodes *= max_geodes
    print('part 2:', product_of_max_geodes)


if __name__ == '__main__':
    _, arg_1 = sys.argv
    part_1(fname=arg_1)
    part_2(fname=arg_1)
