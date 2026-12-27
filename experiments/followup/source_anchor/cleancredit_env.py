from __future__ import annotations
from dataclasses import dataclass, asdict
import itertools
import random
from typing import Dict, Tuple, Iterable, List

DECISION_TIMES = (0, 2, 4)
ACTIONS = (0, 5, 10, 15, 20)
HORIZON = 8

@dataclass(frozen=True)
class World:
    init_cash: float
    base_cf: float
    debt: float
    debt_service: float
    rev_limit: float
    covenant_type: str
    min_cash: float
    leverage_limit: float
    project_terminal_mult: float
    max_inv: int
    q_recession: float = 0.10
    recession_mult: float = 0.50
    retained_cash_weight: float = 0.80
    default_penalty: float = 180.0
    trap_size: float = 15.0

def simulate(world: World, plan: Tuple[int, int, int], recession: bool = False,
             regime: str = "in_class") -> Dict[str, float]:
    """
    New clean-room synthetic private-credit simulator.

    regime:
      - in_class: no omitted mechanism
      - line_cut: revolver unavailable from recession period onward
      - cash_trap: unmodeled working-capital cash drain at recession onset

    This is NOT the historical September implementation.
    """
    cash = world.init_cash
    revolver = 0.0
    invested = 0.0
    default = False
    breach = False

    min_cash_seen = cash
    min_headroom = float("inf")
    min_liquidity_slack = float("inf")
    max_revolver = 0.0

    for t in range(HORIZON):
        if t in DECISION_TIMES:
            action = plan[DECISION_TIMES.index(t)]
            if action > world.max_inv:
                return {
                    "objective": -1e9, "default": True, "breach": True,
                    "min_cash": -1e9, "min_headroom": -1e9,
                    "min_liquidity_slack": -1e9,
                    "max_revolver": revolver, "invested": invested,
                }
            cash -= action
            invested += action

        cf = world.base_cf
        if recession and t >= 5:  # period 6 in one-indexed language
            cf *= world.recession_mult

        cash += cf
        cash -= world.debt_service

        if recession and t == 5 and regime == "cash_trap":
            cash -= world.trap_size

        current_rev_limit = world.rev_limit
        if recession and t >= 5 and regime == "line_cut":
            current_rev_limit = 0.0

        liquidity_target = world.min_cash if world.covenant_type == "min_cash" else 0.0

        if cash < liquidity_target:
            required = liquidity_target - cash
            available = max(0.0, current_rev_limit - revolver)
            draw = min(required, available)
            cash += draw
            revolver += draw

        if world.covenant_type == "min_cash":
            headroom = cash - world.min_cash
        else:
            # Current operating cash flow is annualized solely for a synthetic
            # leverage-capacity test. This is a new benchmark convention.
            annualized_cf = max(cf * 4.0, 1e-9)
            allowable_debt = world.leverage_limit * annualized_cf
            headroom = allowable_debt - (world.debt + revolver)

        liquidity_slack = cash - liquidity_target
        min_cash_seen = min(min_cash_seen, cash)
        min_headroom = min(min_headroom, headroom)
        min_liquidity_slack = min(min_liquidity_slack, liquidity_slack)
        max_revolver = max(max_revolver, revolver)

        if cash < -1e-9 or headroom < -1e-9:
            breach = True
            default = True
            break

    objective = (
        world.retained_cash_weight * cash
        + world.project_terminal_mult * invested
        - revolver
    )
    if default:
        objective -= world.default_penalty

    return {
        "objective": objective,
        "default": default,
        "breach": breach,
        "min_cash": min_cash_seen,
        "min_headroom": min_headroom,
        "min_liquidity_slack": min_liquidity_slack,
        "max_revolver": max_revolver,
        "invested": invested,
    }

def expected_value(world: World, plan: Tuple[int, int, int],
                   regime: str = "in_class") -> float:
    no_rec = simulate(world, plan, False, regime)
    rec = simulate(world, plan, True, regime)
    q = world.q_recession
    return (1.0 - q) * no_rec["objective"] + q * rec["objective"]

def enumerate_plans(world: World) -> Iterable[Tuple[int, int, int]]:
    for plan in itertools.product(ACTIONS, repeat=len(DECISION_TIMES)):
        if max(plan) <= world.max_inv:
            yield plan

def exact_optimum(world: World, regime: str = "in_class") -> Tuple[float, Tuple[int, int, int]]:
    best_value = -float("inf")
    best_plan = None
    for plan in enumerate_plans(world):
        value = expected_value(world, plan, regime)
        if value > best_value:
            best_value = value
            best_plan = plan
    assert best_plan is not None
    return best_value, best_plan

def buffer_planner(world: World, buffer: float = 15.0) -> Tuple[float, Tuple[int, int, int]]:
    """
    Simple preregisterable robustness comparator.

    It optimizes nominal expected value subject to a recession-branch safety
    buffer measured in the nominal model. It does NOT know the cash-trap
    mechanism itself.
    """
    best_value = -float("inf")
    best_plan = None

    for plan in enumerate_plans(world):
        rec = simulate(world, plan, True, "in_class")
        if rec["default"] or rec["max_revolver"] > 1e-9:
            continue

        if world.covenant_type == "min_cash":
            slack = rec["min_headroom"]
        else:
            slack = min(rec["min_cash"], rec["min_headroom"])

        if slack < buffer:
            continue

        value = expected_value(world, plan, "in_class")
        if value > best_value:
            best_value = value
            best_plan = plan

    if best_plan is None:
        best_plan = (0, 0, 0)
        best_value = expected_value(world, best_plan, "in_class")

    return best_value, best_plan

def generate_candidate(seed: int) -> World:
    """
    New clean-room parameter generator.

    These are NEW benchmark ranges. They are not claimed to reconstruct
    historical September parameter distributions.
    """
    rng = random.Random(seed)
    return World(
        init_cash=rng.uniform(45.0, 65.0),
        base_cf=rng.uniform(8.0, 12.0),
        debt=rng.uniform(45.0, 65.0),
        debt_service=rng.uniform(6.0, 8.0),
        rev_limit=rng.uniform(4.0, 9.0),
        covenant_type=rng.choice(("min_cash", "leverage")),
        min_cash=rng.uniform(8.0, 15.0),
        leverage_limit=rng.uniform(2.5, 3.6),
        project_terminal_mult=rng.uniform(1.15, 1.45),
        max_inv=rng.choice((15, 20)),
        q_recession=0.10,
        recession_mult=0.50,
        retained_cash_weight=0.80,
        default_penalty=180.0,
        trap_size=15.0,
    )

def in_target_population(world: World) -> bool:
    """
    Geometry-only inclusion rule for the mechanism stress-test population.

    The population is intentionally 'near boundary':
      * nominal policy has positive economic value over hold;
      * nominal recession path remains solvent;
      * nominal policy does not use the revolver in recession;
      * nominal recession slack is 2-10 units from the relevant boundary.

    This rule uses only the in-class nominal model. It does NOT inspect
    line-cut or cash-trap outcomes.
    """
    nominal_value, nominal_plan = exact_optimum(world, "in_class")
    hold_value = expected_value(world, (0, 0, 0), "in_class")
    rec = simulate(world, nominal_plan, True, "in_class")

    if rec["default"]:
        return False
    if rec["max_revolver"] > 1e-9:
        return False
    if sum(nominal_plan) <= 0:
        return False
    if nominal_value - hold_value < 10.0:
        return False

    if world.covenant_type == "min_cash":
        return 2.0 <= rec["min_headroom"] <= 10.0

    return (
        2.0 <= rec["min_cash"] <= 10.0
        and 2.0 <= rec["min_headroom"] <= 12.0
    )

def collect_worlds(start_seed: int, n: int) -> List[Tuple[int, World]]:
    accepted = []
    seed = start_seed
    while len(accepted) < n:
        world = generate_candidate(seed)
        if in_target_population(world):
            accepted.append((seed, world))
        seed += 1
        if seed - start_seed > 1_000_000:
            raise RuntimeError("Could not collect enough target-population worlds.")
    return accepted
