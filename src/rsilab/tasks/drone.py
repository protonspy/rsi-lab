"""Civil drone design tasks: sizing, structures, control and flight planning.

The statement gives the full physical model, so the judge and the candidate share one truth. These
are textbook models. A good score is a good answer to the model, not a drone that is safe to fly.
"""

import math
import random

from rsilab.tasks.base import Registry

tasks = Registry("drone")
Rng = random.Random
G = 9.81


def number(x) -> bool:
    return type(x) in (int, float) and math.isfinite(x)


# --- choosing parts --------------------------------------------------------------------------------

HOVER = (
    "Physics: the total mass m (kg) is payload + frame + rotors*(motor mass + prop mass) + battery "
    "mass, where frame = 0.15 + 0.9*D*rotors/4 and D is the prop diameter (m). Hover thrust per "
    "rotor is T = m*9.81/rotors (N). A rotor making thrust T uses electrical power "
    "P(T) = T**1.5 / (0.6*sqrt(2*rho*pi*(D/2)**2)) (W)."
)


def _hover_power(thrust: float, diameter: float, rho: float) -> float:
    return thrust**1.5 / (0.6 * math.sqrt(2 * rho * math.pi * (diameter / 2) ** 2))


def _parts(goal_name: str, text: str, goal: str) -> None:
    def make(rng):
        motors = []
        for _ in range(rng.randint(12, 25)):
            power = rng.uniform(80, 900)
            motors.append(
                (round(0.012 + power * rng.uniform(1.4e-4, 2.6e-4), 4), round(power, 1),
                 round(12 + power * rng.uniform(0.05, 0.15), 2))
            )  # fmt: skip
        props = [
            (round(d, 3), round(0.004 + 0.11 * d**2 * rng.uniform(0.7, 1.4), 4), round(3 + 60 * d * rng.random(), 2))
            for d in (rng.uniform(0.12, 0.6) for _ in range(rng.randint(8, 18)))
        ]  # fmt: skip
        packs = []
        for _ in range(rng.randint(12, 25)):
            energy = rng.uniform(20, 500)
            packs.append(
                (round(energy, 1), round(energy / rng.uniform(130, 210), 4),
                 round(energy * rng.uniform(8, 30), 1), round(10 + energy * rng.uniform(0.3, 0.8), 2))
            )  # fmt: skip
        spec = (round(rng.uniform(0.1, 1.5), 3), rng.choice((4, 6, 8)), round(rng.uniform(0.9, 1.225), 3), rng.choice((1.6, 1.8, 2.0)))  # fmt: skip
        args = (motors, props, packs, *spec)
        return args if any(True for _ in options(args)) else make(rng)

    def value(args, choice):
        motors, props, packs, payload, rotors, rho, margin = args
        i, j, k = choice
        if not all(type(x) is int and x >= 0 for x in choice):
            return None
        (motor_mass, motor_power, motor_cost), (d, prop_mass, prop_cost) = motors[i], props[j]
        energy, pack_mass, pack_power, pack_cost = packs[k]
        mass = payload + 0.15 + 0.9 * d * rotors / 4 + rotors * (motor_mass + prop_mass) + pack_mass
        hover = _hover_power(mass * G / rotors, d, rho)
        burst = _hover_power(margin * mass * G / rotors, d, rho)
        if burst > motor_power or burst * rotors > pack_power:
            return None
        minutes = 60 * 0.8 * energy / (hover * rotors + 8)
        if goal_name == "endurance":
            return minutes
        if minutes < 12:
            return None
        return mass if goal_name == "mass" else rotors * (motor_cost + prop_cost) + pack_cost

    def options(args):
        for i in range(len(args[0])):
            for j in range(len(args[1])):
                for k in range(len(args[2])):
                    result = value(args, (i, j, k))
                    if result is not None:
                        yield (i, j, k)

    tasks.add(
        f"parts_{goal_name}", "choose(motors, props, packs, payload, rotors, rho, margin)",
        "Pick the parts of a multirotor. `motors` lists (mass kg, max power W, cost), `props` lists "
        "(diameter m, mass kg, cost) and `packs` lists batteries (energy Wh, mass kg, max power W, "
        f"cost). All rotors use the same motor and prop. {HOVER} The burst power is P(margin*T); it may "
        "exceed neither the motor's max power nor, times `rotors`, the battery's max power. Flight time "
        f"in minutes is 60*0.8*energy/(rotors*P(T) + 8). {text} Return a tuple (motor index, prop "
        "index, battery index).",
        make, value, lambda args: next(options(args)), goal=goal, rivals=options,
    )  # fmt: skip


_parts("endurance", "Maximize the flight time.", "max")
_parts("mass", "The flight time must be at least 12 minutes. Minimize the total mass.", "min")
_parts(
    "cost",
    "The flight time must be at least 12 minutes. Minimize the cost: rotors*(motor + prop) + battery.",
    "min",
)


def _battery_value(args, answer):
    dry, density, limit, rho = args
    pack, d = answer
    if not (number(pack) and number(d) and pack > 0 and 0.1 <= d <= limit):
        return None
    mass = dry + pack + 0.9 * d + 4 * 0.11 * d**2
    return 60 * 0.8 * density * pack / (4 * _hover_power(mass * G / 4, d, rho) + 8)


tasks.add(
    "battery_and_prop", "size(dry, density, limit, rho)",
    "Size the battery mass b (kg, above 0) and prop diameter D (m, from 0.1 to `limit`) of a "
    "quadrotor. Total mass is m = dry + b + 0.9*D + 0.44*D**2. Each of the 4 rotors makes thrust "
    "T = m*9.81/4 and uses P = T**1.5 / (0.6*sqrt(2*rho*pi*(D/2)**2)) watts. Flight time in minutes is "
    "60*0.8*density*b/(4*P + 8), where `density` is in Wh/kg. Return (b, D). Maximize the flight time.",
    lambda r: (r.uniform(0.3, 3), r.uniform(120, 260), r.uniform(0.2, 0.7), r.uniform(0.8, 1.225)),
    _battery_value, lambda args: (args[0] * 0.4, args[2] * 0.6), goal="max",
    rivals=lambda args: [(args[0] * k / 4, args[2]) for k in range(1, 17)],
)  # fmt: skip


def _cells_value(args, answer):
    cells, low, high, energy, current = args
    kind, series, parallel = answer
    if not all(type(x) is int for x in answer) or kind < 0 or series < 1 or parallel < 1:
        return None
    volts, amp_hours, amps, mass = cells[kind]
    if not low <= series * volts <= high or parallel * amps < current:
        return None
    if series * parallel * volts * amp_hours < energy:
        return None
    return series * parallel * mass


def _cells_make(r):
    cells = [
        (round(r.uniform(3.2, 3.8), 2), round(r.uniform(1.5, 5.5), 2), round(r.uniform(8, 45), 1), round(r.uniform(0.035, 0.075), 4))
        for _ in range(r.randint(6, 14))
    ]  # fmt: skip
    low = r.uniform(10, 40)
    return (
        cells,
        round(low, 1),
        round(low + r.uniform(5, 12), 1),
        round(r.uniform(50, 900), 1),
        round(r.uniform(20, 160), 1),
    )


def _cells_base(args):
    cells, low, high, energy, current = args
    volts, amp_hours, amps, _ = cells[0]
    series = math.ceil(low / volts)
    parallel = max(math.ceil(current / amps), math.ceil(energy / (series * volts * amp_hours)))
    return 0, series, parallel


def _cells_rivals(args):
    cells, low, high, energy, current = args
    for kind, (volts, amp_hours, amps, _) in enumerate(cells):
        for series in range(math.ceil(low / volts), int(high / volts) + 1):
            need = max(current / amps, energy / (series * volts * amp_hours))
            yield kind, series, math.ceil(need)


tasks.add(
    "battery_cells", "pack(cells, low, high, energy, current)",
    "Design a battery pack. `cells` lists cell types (volts, amp hours, max amps, mass kg). Pick one "
    "type, the number in series s and the number in parallel p (integers, at least 1). The pack voltage "
    "s*volts must lie between `low` and `high`, p*max amps must be at least `current`, and the energy "
    "s*p*volts*amp_hours must be at least `energy` Wh. Return (type index, s, p). Minimize the total "
    "cell mass.",
    _cells_make, _cells_value, _cells_base, rivals=_cells_rivals,
)  # fmt: skip


# --- structures ------------------------------------------------------------------------------------


def _tube(square: bool) -> None:
    def value(args, answer):
        length, force, tip, stress, modulus, density, sag, low = args
        width, wall = answer
        if not (number(width) and number(wall) and 5e-4 <= wall < width / 2 and width <= 0.06):
            return None
        inner = width - 2 * wall
        if square:
            area, inertia = width**2 - inner**2, (width**4 - inner**4) / 12
        else:
            area = math.pi * (width**2 - inner**2) / 4
            inertia = math.pi * (width**4 - inner**4) / 64
        mass = density * area * length
        if force * length * (width / 2) / inertia > stress:
            return None
        if force * length**3 / (3 * modulus * inertia) > sag:
            return None
        stiffness = 3 * modulus * inertia / length**3
        if math.sqrt(stiffness / (tip + 0.243 * mass)) / (2 * math.pi) < low:
            return None
        return mass * 1000

    def make(r):
        while True:
            args = (
                round(r.uniform(0.12, 0.45), 3), round(r.uniform(8, 60), 1), round(r.uniform(0.04, 0.25), 3),
                r.choice((9e7, 1.5e8, 3e8)), r.choice((4e10, 7e10, 1.2e11)), r.choice((1550, 1600, 2700)),
                round(r.uniform(0.001, 0.005), 4), round(r.uniform(20, 70), 1),
            )  # fmt: skip
            if value(args, base(args)) is not None:
                return args

    def base(args):
        for width in (0.01, 0.015, 0.02, 0.03, 0.04, 0.06):
            if value(args, (width, width / 5)) is not None:
                return width, width / 5
        return 0.06, 0.012

    def rivals(args):
        for step in range(5, 61):
            for wall in (0.0005, 0.001, step / 5000):
                yield step / 1000, wall

    section = "square" if square else "round"
    formulas = (
        "area A = w**2 - v**2 and second moment I = (w**4 - v**4)/12"
        if square
        else "area A = pi*(w**2 - v**2)/4 and second moment I = pi*(w**4 - v**4)/64"
    )
    tasks.add(
        f"arm_{section}_tube", "size(length, force, tip, stress, modulus, density, sag, low)",
        f"Size the {section} tube of a drone arm, clamped at one end with `force` (N) at the other. Pick "
        "the outer width w (m, at most 0.06) and wall t (m, from 0.0005 and below w/2). With v = w - 2*t, "
        f"{formulas}. The arm mass is density*A*length. Limits, in SI units: bending stress "
        "force*length*(w/2)/I at most `stress`; tip deflection force*length**3/(3*modulus*I) at most "
        "`sag`; natural frequency sqrt(k/(tip + 0.243*arm mass))/(2*pi) at least `low` Hz, with "
        "k = 3*modulus*I/length**3 and `tip` the motor mass. Return (w, t). Minimize the arm mass.",
        make, value, base, rivals=rivals,
    )  # fmt: skip


_tube(False)
_tube(True)


# --- fixed wing and cruise -------------------------------------------------------------------------


def _wing(goal_name: str) -> None:
    def value(args, answer):
        payload, energy, rho, stall = args
        area, ratio, speed = answer
        if not all(number(x) for x in answer):
            return None
        if not (0.05 <= area <= 3 and 4 <= ratio <= 20 and 5 <= speed <= 40):
            return None
        mass = 1.6 * payload + 0.5 + 1.1 * area * (ratio / 8) ** 0.6 * 1.5
        weight = mass * G
        if math.sqrt(2 * weight / (rho * area * 1.3)) > stall:
            return None
        lift = 2 * weight / (rho * speed**2 * area)
        if lift > 1.1:
            return None
        drag = 0.5 * rho * speed**2 * area * (0.03 + lift**2 / (math.pi * 0.8 * ratio))
        power = drag * speed / 0.55 + 6
        hours = 0.8 * energy / power
        return hours * 60 if goal_name == "endurance" else hours * speed * 3.6

    def make(r):
        while True:
            args = (round(r.uniform(0.2, 3), 2), round(r.uniform(60, 600), 1), round(r.uniform(0.9, 1.225), 3), round(r.uniform(8, 14), 1))  # fmt: skip
            if value(args, base(args)) is not None:
                return args

    def base(args):
        for area in (0.3, 0.6, 1.0, 1.5, 2.2, 3.0):
            if value(args, (area, 6, 20.0)) is not None:
                return area, 6, 20.0
        return 3.0, 6, 20.0

    def rivals(args):
        for area in (0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0, 1.3, 1.7, 2.2, 3.0):
            for ratio in (6, 9, 13, 20):
                for speed in range(6, 30, 2):
                    yield area, ratio, speed

    aim = "the flight time" if goal_name == "endurance" else "the range (speed times flight time)"
    tasks.add(
        f"wing_{goal_name}", "size(payload, energy, rho, stall)",
        "Size a small fixed-wing survey aircraft: wing area S (m2, 0.05 to 3), aspect ratio A (4 to 20) "
        "and cruise speed V (m/s, 5 to 40). Mass m = 1.6*payload + 0.5 + 1.65*S*(A/8)**0.6 and weight "
        "W = 9.81*m. The stall speed sqrt(2*W/(rho*S*1.3)) may not exceed `stall`. The lift coefficient "
        "C = 2*W/(rho*V**2*S) may not exceed 1.1. Drag is 0.5*rho*V**2*S*(0.03 + C**2/(pi*0.8*A)), power "
        "is drag*V/0.55 + 6 watts, and flight time is 0.8*energy/power hours with `energy` in Wh. Return "
        f"(S, A, V). Maximize {aim}.",
        make, value, base, goal="max", rivals=rivals,
    )  # fmt: skip


_wing("endurance")
_wing("range")


def _cruise_power(args, speed: float) -> float:
    mass, disc, drag_area, rho = args[:4]
    weight = mass * G
    drag = 0.5 * rho * drag_area * speed**2
    thrust = math.hypot(weight, drag)
    still = math.sqrt(thrust / (2 * rho * disc))
    induced = still
    for _ in range(30):
        induced = 0.5 * induced + 0.5 * still**2 / math.hypot(speed, induced)
    return (thrust * induced + drag * speed) / 0.6 + 10


def _legs_energy(args, speeds):
    *body, legs, deadline, top = args
    if len(speeds) != len(legs) or not all(number(v) and 1 <= v <= top for v in speeds):
        return None
    times = [d / v for (d, _), v in zip(legs, speeds, strict=True)]
    if sum(times) > deadline * (1 + 1e-9):
        return None
    return sum(
        t * _cruise_power(body, max(0.0, v + wind))
        for (_, wind), v, t in zip(legs, speeds, times, strict=True)
    )


def _legs_make(r):
    legs = [
        (round(r.uniform(100, 900), 1), round(r.uniform(-6, 6), 1)) for _ in range(r.randint(3, 9))
    ]
    fastest = sum(d for d, _ in legs) / 18
    return (
        round(r.uniform(1, 6), 2), round(r.uniform(0.1, 0.8), 3), round(r.uniform(0.01, 0.06), 4),
        round(r.uniform(0.9, 1.225), 3), legs, round(fastest * r.uniform(1.15, 2.5), 1), 18.0,
    )  # fmt: skip


tasks.add(
    "leg_speeds", "speeds(mass, disc, drag_area, rho, legs, deadline, top)",
    "A multirotor flies a list of `legs`, each (distance m, headwind m/s; negative is a tailwind). Pick "
    "the ground speed v of each leg, from 1 to `top` m/s, so that the total time is at most `deadline` "
    "seconds. The air speed is u = max(0, v + headwind). Drag is F = 0.5*rho*drag_area*u**2, thrust is "
    "T = sqrt((9.81*mass)**2 + F**2), and the induced speed w solves w = T/(2*rho*disc)/sqrt(u**2 + w**2). "
    "Power is (T*w + F*u)/0.6 + 10 watts. Return the list of ground speeds. Minimize the total energy, "
    "the sum of power times leg time.",
    _legs_make, _legs_energy,
    lambda args: [max(1.0, sum(d for d, _ in args[4]) / args[5])] * len(args[4]),
    rivals=lambda args: [[v / 2] * len(args[4]) for v in range(2, 37)],
)  # fmt: skip


# --- control ---------------------------------------------------------------------------------------


def _control(rule: str) -> None:
    """A loop with motor lag; the judge flies it with the gust it was told about."""
    integral = rule != "attitude"

    def value(args, gains):
        inertia, lag, top, gust = args
        if len(gains) != (3 if integral else 2) or not all(
            number(k) and 0 <= k <= 500 for k in gains
        ):
            return None
        kp, kd, ki = (*gains, 0.0) if not integral else (gains[0], gains[2], gains[1])
        x = v = push = total = cost = 0.0
        step = 0.01
        for tick in range(600):
            error = 1.0 - x
            total = max(-5.0, min(5.0, total + error * step))
            wanted = max(-top, min(top, kp * error + ki * total - kd * v))
            push += (wanted - push) * step / lag
            v += (push + (gust if tick >= 300 else 0.0)) / inertia * step
            x += v * step
            if abs(x) > 50:
                return None
            cost += (abs(error) + 4 * max(0.0, x - 1.0)) * step
        return cost

    def make(r):
        while True:
            args = (round(r.uniform(0.5, 4), 2), round(r.uniform(0.03, 0.15), 3), round(r.uniform(8, 40), 1), round(r.uniform(-4, 4) if integral else 0.0, 2))  # fmt: skip
            if value(args, base(args)) is not None:
                return args

    def base(args):
        return (2.0, 0.2, 3.0) if integral else (2.0, 3.0)

    def rivals(args):
        if not integral:
            for i in range(16):
                for j in range(16):
                    yield 5 * 1.36**i, 2 * 1.4**j
            return
        for kp in (5, 15, 30, 60, 120, 250):
            for kd in (3, 8, 14, 25, 50, 120):
                for ki in (0, 5, 20, 80):
                    yield kp, ki, kd

    names = "(kp, ki, kd)" if integral else "(kp, kd)"
    term = " + ki*I" if integral else ""
    tasks.add(
        f"control_{rule}", "tune(inertia, lag, top, gust)",
        f"Tune the {rule} controller of a multirotor. Simulate 600 steps of h = 0.01 s from x = v = u = 0 "
        "(and I = 0) towards the target 1. Every step, in this order: e = 1 - x; I = clamp(I + e*h, -5, 5); "
        f"c = clamp(kp*e{term} - kd*v, -top, top); u += (c - u)*h/lag; v += (u + d)/inertia*h, where d is "
        "`gust` from step 300 on and 0 before; x += v*h; cost += (abs(e) + 4*max(0, x - 1))*h. The run "
        f"fails if abs(x) exceeds 50. Return the gains {names}, each from 0 to 500. Minimize the cost.",
        make, value, base, rivals=rivals,
    )  # fmt: skip


_control("altitude")
_control("attitude")


def _land_value(args, thrusts):
    mass, height, speed, top, step = args
    if len(thrusts) > 400 or not all(number(t) and 0 <= t <= top for t in thrusts):
        return None
    energy = 0.0
    for t in thrusts:
        speed += (t / mass - G) * step
        height += speed * step
        energy += t**1.5 * step
        if height < -0.05:
            return None
    return energy if abs(height) <= 0.05 and abs(speed) <= 0.3 else None


def _land_base(args):
    mass, height, speed, top, step = args
    thrusts = []
    while len(thrusts) < 400 and not (abs(height) <= 0.04 and abs(speed) <= 0.25):
        wanted = -min(2.0, max(0.1, 0.8 * height))
        t = min(top, max(0.0, mass * (G + (wanted - speed) / (4 * step))))
        speed += (t / mass - G) * step
        height += speed * step
        thrusts.append(t)
    return thrusts


def _land_make(r):
    while True:
        mass = round(r.uniform(0.8, 5), 2)
        args = (mass, round(r.uniform(4, 25), 1), round(r.uniform(-2, 0), 2), round(mass * G * r.uniform(1.5, 2.2), 1), 0.1)  # fmt: skip
        if _land_value(args, _land_base(args)) is not None:
            return args


tasks.add(
    "soft_landing", "land(mass, height, speed, top, step)",
    "Land a multirotor vertically. Return a list of at most 400 thrusts (N), each from 0 to `top`. For "
    "each thrust t, in order: speed += (t/mass - 9.81)*step; height += speed*step; energy += "
    "t**1.5*step. The height may never fall below -0.05. After the last thrust the height must be within "
    "0.05 of 0 and the speed within 0.3 of 0. Minimize the energy.",
    _land_make, _land_value, _land_base,
)  # fmt: skip


# --- flight planning -------------------------------------------------------------------------------


def _windy(where, wind, a: int, b: int) -> float:
    dx, dy = where[b][0] - where[a][0], where[b][1] - where[a][1]
    far = math.hypot(dx, dy)
    if far == 0:
        return 0.0
    along = (wind[0] * dx + wind[1] * dy) / far
    across = abs(wind[0] * dy - wind[1] * dx) / far
    return far / (math.sqrt(12.0**2 - across**2) + along)


WIND = (
    "`where` is a list of (x, y) points in metres and `wind` a vector (wx, wy) in m/s. With the unit "
    "direction (ux, uy) from a to b, along = wx*ux + wy*uy and across = abs(wx*uy - wy*ux), the flight "
    "time from a to b is distance/(sqrt(144 - across**2) + along)."
)


def _inspection(teams: bool) -> None:
    def make(r):
        n = r.randint(20, 55)
        where = [(r.randint(0, 2000), r.randint(0, 2000)) for _ in range(n)]
        angle, force = r.uniform(0, 2 * math.pi), r.uniform(3, 9)
        wind = (round(force * math.cos(angle), 2), round(force * math.sin(angle), 2))
        return (where, wind, r.randint(2, 5)) if teams else (where, wind)

    def value(args, answer):
        where, wind = args[0], args[1]
        routes = answer if teams else [answer]
        if sorted(i for route in routes for i in route) != list(range(1, len(where))):
            return None
        if teams and len(routes) > args[2]:
            return None
        return max(
            sum(_windy(where, wind, a, b) for a, b in zip([0, *r], [*r, 0], strict=True))
            for r in routes
        )

    def base(args):
        where, wind = args[0], args[1]
        here, left, order = 0, set(range(1, len(where))), []
        while left:
            here = min(left, key=lambda j: _windy(where, wind, here, j))
            left.remove(here)
            order.append(here)
        if not teams:
            return order
        cut = -(-len(order) // args[2])
        return [order[i : i + cut] for i in range(0, len(order), cut)]

    if teams:
        tasks.add(
            "inspection_fleet", "plan(where, wind, drones)",
            f"{WIND} Up to `drones` drones start at index 0, together visit every other point once, and "
            "return to 0. Return a list of routes, each a list of indices without 0. Minimize the flight "
            "time of the drone that takes longest.",
            make, value, base,
        )  # fmt: skip
    else:
        tasks.add(
            "inspection_tour", "plan(where, wind)",
            f"{WIND} One drone starts at index 0, visits every other point once and returns to 0. Return "
            "the order of the other points as a list of indices. Minimize the total flight time.",
            make, value, base,
        )  # fmt: skip


_inspection(False)
_inspection(True)


def _relay_value(args, spots):
    ground, count, height, reach = args
    if len(spots) != count or not all(number(x) and number(y) for x, y in spots):
        return None
    flat = math.sqrt(reach**2 - height**2)
    return sum(any(math.dist(p, s) <= flat for s in spots) for p in ground)


def _relay_make(r):
    hubs = [(r.uniform(0, 5000), r.uniform(0, 5000)) for _ in range(6)]
    ground = [
        (round(r.gauss(h[0], 500)), round(r.gauss(h[1], 500)))
        for h in (r.choice(hubs) for _ in range(r.randint(50, 130)))
    ]
    return ground, r.randint(2, 6), r.randint(60, 120), r.randint(500, 1000)


def _relay_greedy(args):
    ground, count, height, reach = args
    flat, left, spots = math.sqrt(reach**2 - height**2), set(ground), []
    for _ in range(count):
        spots.append(max(ground, key=lambda s: sum(math.dist(p, s) <= flat for p in left)))
        left = {p for p in left if math.dist(p, spots[-1]) > flat}
    yield spots


tasks.add(
    "relay_positions", "place(ground, count, height, reach)",
    "Hover `count` communication relay drones at `height` metres over people on the ground at the (x, y) "
    "points in `ground`. A drone at (x, y) serves everyone whose straight-line distance to it, height "
    "included, is at most `reach`. Return a list of `count` tuples (x, y). Maximize how many ground "
    "points are served by at least one drone.",
    _relay_make, _relay_value, lambda args: [args[0][i] for i in range(args[1])], goal="max",
    rivals=_relay_greedy,
)  # fmt: skip


def _survey_value(args, answer):
    width, height, swath, speed, turn = args
    angle, gap = answer
    if not (number(angle) and number(gap) and 0 < gap <= swath):
        return None
    c, s = abs(math.cos(angle)), abs(math.sin(angle))
    across = width * s + height * c
    lines = max(1, math.ceil(across / gap - 1e-9))
    # Every pass is flown over the whole rotated extent of the field.
    return (lines * (width * c + height * s) + (lines - 1) * gap) / speed + (lines - 1) * turn


tasks.add(
    "survey_lines", "plan(width, height, swath, speed, turn)",
    "Plan a back-and-forth photo survey of a `width` x `height` metre field. Pick the heading angle a "
    "(radians) and the line spacing g (m, above 0 and at most `swath`). With c = abs(cos(a)) and "
    "s = abs(sin(a)), the number of lines is n = max(1, ceil((width*s + height*c)/g - 1e-9)). The time is "
    "(n*(width*c + height*s) + (n - 1)*g)/speed + (n - 1)*turn. Return (a, g). Minimize the time.",
    lambda r: (r.randint(100, 1500), r.randint(100, 1500), r.randint(15, 60), r.randint(5, 15), r.randint(3, 12)),
    _survey_value, lambda args: (0.3, args[2] * 0.8),
    rivals=lambda args: [(0.0, args[2]), (math.pi / 2, args[2])],
)  # fmt: skip
