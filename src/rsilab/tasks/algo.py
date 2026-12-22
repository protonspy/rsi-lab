"""Combinatorial optimization tasks graded by the quality of the answer.

Each task is a structural variant of a classic problem. The reference is a simple greedy method, so a
quality above 1 means the submitted algorithm beats greedy.
"""

import math
import random

from rsilab.tasks.base import Registry

tasks = Registry("algo")
Rng = random.Random


def is_order(answer, n: int) -> bool:
    return len(answer) == n and sorted(answer) == list(range(n))


def is_subset(answer, n: int) -> bool:
    return len(set(answer)) == len(answer) and all(type(i) is int and 0 <= i < n for i in answer)


def is_labels(answer, n: int, k: int) -> bool:
    return len(answer) == n and all(type(i) is int and 0 <= i < k for i in answer)


def size(rng: Rng, low: int, high: int) -> int:
    return rng.randint(low, high)


def numbers(rng: Rng, n: int, low: int, high: int) -> list[int]:
    style = rng.choice(("uniform", "skewed", "clustered"))
    if style == "uniform":
        return [rng.randint(low, high) for _ in range(n)]
    if style == "skewed":
        return [low + int((high - low) * rng.random() ** 3) for _ in range(n)]
    centers = [rng.uniform(low, high) for _ in range(4)]
    spread = (high - low) / 12
    return [min(high, max(low, round(rng.gauss(rng.choice(centers), spread)))) for _ in range(n)]


def points(rng: Rng, n: int) -> list[tuple[int, int]]:
    xs, ys = numbers(rng, n, 0, 1000), numbers(rng, n, 0, 1000)
    return list(zip(xs, ys, strict=True))


def graph(rng: Rng, n: int, degree: float) -> list[tuple[int, int]]:
    edges = {(min(a, b), max(a, b)) for a, b in ((i, rng.randrange(i)) for i in range(1, n))}
    while len(edges) < n * degree / 2:
        a, b = rng.sample(range(n), 2)
        edges.add((min(a, b), max(a, b)))
    return sorted(edges)


def neighbours(n: int, edges) -> list[set[int]]:
    near = [set() for _ in range(n)]
    for a, b, *_ in edges:
        near[a].add(b)
        near[b].add(a)
    return near


# --- tours -----------------------------------------------------------------------------------------


def _distance(metric: str, where):
    if metric == "matrix":
        return lambda a, b: where[a][b]
    if metric == "manhattan":
        return lambda a, b: abs(where[a][0] - where[b][0]) + abs(where[a][1] - where[b][1])
    return lambda a, b: math.dist(where[a], where[b])


def _tour(metric: str, closed: bool, worst: bool) -> None:
    def make(rng):
        n = size(rng, 25, 80)
        if metric == "matrix":
            return ([[0 if i == j else rng.randint(1, 100) for j in range(n)] for i in range(n)],)
        return (points(rng, n),)

    def judge(args, order):
        (where,), far = args, _distance(metric, args[0])
        if not is_order(order, len(where)):
            return None
        legs = [far(a, b) for a, b in zip(order, order[1:], strict=False)]
        if closed:
            legs.append(far(order[-1], order[0]))
        return max(legs) if worst else sum(legs)

    def base(args):
        far, left, order = _distance(metric, args[0]), set(range(1, len(args[0]))), [0]
        while left:
            order.append(min(left, key=lambda j: far(order[-1], j)))
            left.remove(order[-1])
        return order

    given = {
        "euclid": "`where` is a list of (x, y) points; distance is Euclidean",
        "manhattan": "`where` is a list of (x, y) points; distance is |dx| + |dy|",
        "matrix": "`where[i][j]` is the cost to go from i to j, which may differ from `where[j][i]`",
    }[metric]
    shape = "a closed tour (it returns to the start)" if closed else "an open path"
    goal = "the longest single leg" if worst else "the total length"
    tasks.add(
        f"tour_{metric}_{'closed' if closed else 'open'}_{'worst' if worst else 'total'}",
        "tour(where)",
        f"{given}. Visit every index exactly once in {shape}. Return the visiting order as a list of "
        f"indices. Minimize {goal}.",
        make, judge, base,
    )  # fmt: skip


for _metric in ("euclid", "manhattan", "matrix"):
    for _closed in (True, False):
        _tour(_metric, _closed, False)
_tour("euclid", True, True)
_tour("matrix", False, True)


def _routes(balanced: bool) -> None:
    def make(rng):
        n = size(rng, 20, 60)
        if balanced:
            return points(rng, n), rng.randint(3, 6)
        demand = numbers(rng, n, 1, 20)
        demand[0] = 0
        return points(rng, n), demand, max(25, sum(demand) // rng.randint(4, 8))

    def judge(args, routes):
        where, limit = args[0], args[-1]
        if sorted(i for r in routes for i in r) != list(range(1, len(where))):
            return None
        if balanced and len(routes) > limit:
            return None
        if not balanced and any(sum(args[1][i] for i in r) > limit for r in routes):
            return None
        lengths = [
            sum(math.dist(where[a], where[b]) for a, b in zip([0, *r], [*r, 0], strict=True))
            for r in routes
        ]
        return max(lengths) if balanced else sum(lengths)

    def base(args):
        where, limit = args[0], args[-1]
        order = sorted(
            range(1, len(where)),
            key=lambda i: math.atan2(where[i][1] - where[0][1], where[i][0] - where[0][0]),
        )
        if balanced:
            step = -(-len(order) // limit)
            return [order[i : i + step] for i in range(0, len(order), step)]
        routes, load = [[]], 0
        for i in order:
            if load + args[1][i] > limit:
                routes.append([])
                load = 0
            routes[-1].append(i)
            load += args[1][i]
        return routes

    if balanced:
        text = (
            "`where` is a list of (x, y) points and index 0 is the depot. Split all other points "
            "among at most `teams` routes. Each route starts and ends at the depot. Return a list "
            "of routes, each a list of indices without the depot. Minimize the length of the longest "
            "route."
        )
        tasks.add("routes_minmax", "plan(where, teams)", text, make, judge, base)
    else:
        text = (
            "`where` is a list of (x, y) points and index 0 is the depot; `demand[i]` is the load "
            "of point i. Each route starts and ends at the depot and may carry at most `capacity`. "
            "Return a list of routes, each a list of indices without the depot, that together visit "
            "every other point once. Minimize the total Euclidean length."
        )
        tasks.add("routes_capacity", "plan(where, demand, capacity)", text, make, judge, base)


_routes(True)
_routes(False)


def _orienteering_judge(args, order):
    where, prize, budget = args
    if not order or order[0] != 0 or not is_subset(order, len(where)):
        return None
    length = sum(math.dist(where[a], where[b]) for a, b in zip(order, [*order[1:], 0], strict=True))
    return sum(prize[i] for i in order) if length <= budget + 1e-6 else None


def _orienteering_base(args):
    where, prize, budget = args
    order, used, left = [0], 0.0, set(range(1, len(where)))
    while left:
        here = where[order[-1]]
        fits = [
            j for j in left
            if used + math.dist(here, where[j]) + math.dist(where[j], where[0]) <= budget
        ]  # fmt: skip
        if not fits:
            break
        j = max(fits, key=lambda j: prize[j] / (1 + math.dist(here, where[j])))
        used += math.dist(here, where[j])
        order.append(j)
        left.remove(j)
    return order


tasks.add(
    "orienteering", "collect(where, prize, budget)",
    "`where` is a list of (x, y) points and `prize[i]` the value of visiting point i. Choose a closed "
    "tour that starts at index 0 and whose Euclidean length, including the return to 0, is at most "
    "`budget`. Return the visiting order as a list of distinct indices beginning with 0. Maximize "
    "the total prize.",
    lambda r: (points(r, n := size(r, 25, 70)), numbers(r, n, 1, 50), r.randint(1200, 3000)),
    _orienteering_judge, _orienteering_base, goal="max",
)  # fmt: skip


# --- packing ---------------------------------------------------------------------------------------


def _bins(rule: str) -> None:
    def make(rng):
        n = size(rng, 40, 120)
        items = numbers(rng, n, 5, 60)
        if rule == "count":
            return items, 100, rng.randint(3, 5)
        if rule == "conflicts":
            return items, 100, graph(rng, n, 3)
        if rule == "vector":
            return list(zip(items, numbers(rng, n, 5, 60), strict=True)), 100
        return items, 100

    def fits(args, group):
        items, capacity = args[0], args[1]
        if rule == "vector":
            return all(sum(items[i][k] for i in group) <= capacity for k in (0, 1))
        if sum(items[i] for i in group) > capacity:
            return False
        if rule == "count":
            return len(group) <= args[2]
        if rule == "conflicts":
            inside = set(group)
            return not any(a in inside and b in inside for a, b in args[2])
        return True

    def judge(args, answer):
        if not is_labels(answer, len(args[0]), len(args[0])):
            return None
        groups = {}
        for i, b in enumerate(answer):
            groups.setdefault(b, []).append(i)
        return len(groups) if all(fits(args, g) for g in groups.values()) else None

    def base(args):
        groups, answer = [], []
        for i in range(len(args[0])):
            spot = next((k for k, g in enumerate(groups) if fits(args, [*g, i])), len(groups))
            if spot == len(groups):
                groups.append([])
            groups[spot].append(i)
            answer.append(spot)
        return answer

    first = {
        "vector": "`items[i]` is a pair (weight, volume); both totals of a bin are limited by "
        "`capacity`",
    }.get(rule, "`items[i]` is the size of item i; the sizes in a bin add up to at most `capacity`")
    extra = {
        "count": " A bin may hold at most `most` items.",
        "conflicts": " `conflicts` lists pairs (a, b) that may not share a bin.",
    }.get(rule, "")
    names = {"count": ", most", "conflicts": ", conflicts"}.get(rule, "")
    tasks.add(
        f"bins_{rule}", f"pack(items, capacity{names})",
        f"{first}.{extra} Put every item in a bin. Return a list with the bin number (starting at 0) "
        "of each item. Minimize the number of bins used.",
        make, judge, base,
    )  # fmt: skip


for _rule in ("plain", "count", "conflicts", "vector"):
    _bins(_rule)


def _knapsack(rule: str) -> None:
    def make(rng):
        n = size(rng, 40, 120)
        weight = numbers(rng, n, 5, 100)
        value = [max(1, w + rng.randint(-20, 20)) for w in weight]
        capacity = int(sum(weight) * rng.uniform(0.2, 0.5))
        if rule == "two":
            other = numbers(rng, n, 5, 100)
            return value, weight, other, capacity, int(sum(other) * 0.35)
        if rule == "groups":
            return value, weight, [rng.randrange(n // 3) for _ in range(n)], capacity
        if rule == "conflicts":
            return value, weight, graph(rng, n, 4), capacity
        if rule == "pairs":
            bonus = [(a, b, rng.randint(5, 60)) for a, b in graph(rng, n, 5)]
            return value, weight, bonus, capacity
        return value, weight, capacity

    def fits(args, picked):
        inside = set(picked)
        limit = args[3] if rule in ("two", "groups", "conflicts", "pairs") else args[2]
        if sum(args[1][i] for i in picked) > limit:
            return False
        if rule == "two":
            return sum(args[2][i] for i in picked) <= args[4]
        if rule == "groups":
            return len({args[2][i] for i in picked}) == len(picked)
        if rule == "conflicts":
            return not any(a in inside and b in inside for a, b in args[2])
        return True

    def judge(args, picked):
        if not is_subset(picked, len(args[0])) or not fits(args, picked):
            return None
        total = sum(args[0][i] for i in picked)
        if rule == "pairs":
            inside = set(picked)
            total += sum(v for a, b, v in args[2] if a in inside and b in inside)
        return total

    def base(args):
        picked = []
        for i in sorted(range(len(args[0])), key=lambda i: -args[0][i] / args[1][i]):
            if fits(args, [*picked, i]):
                picked.append(i)
        return picked

    def with_bonus(args):
        if rule != "pairs":
            return
        value, weight, bonus, room = args
        worth, picked = list(map(float, value)), []
        extra = [[] for _ in value]
        for a, b, v in bonus:
            extra[a].append((b, v))
            extra[b].append((a, v))
        while True:
            fit = [i for i in range(len(value)) if i not in picked and weight[i] <= room]
            if not fit:
                break
            i = max(fit, key=lambda i: worth[i] / weight[i])
            picked.append(i)
            room -= weight[i]
            for j, v in extra[i]:
                worth[j] += v
        yield picked

    names, extra = {
        "plain": ("value, weight, capacity", ""),
        "two": (
            "value, weight, volume, capacity, room",
            " The total volume of the chosen items may be at most `room`.",
        ),
        "groups": (
            "value, weight, group, capacity",
            " `group[i]` is the group of item i; choose at most one item per group.",
        ),
        "conflicts": (
            "value, weight, conflicts, capacity",
            " `conflicts` lists pairs (a, b) that may not both be chosen.",
        ),
        "pairs": (
            "value, weight, bonus, capacity",
            " `bonus` lists (a, b, extra): choosing both a and b adds `extra` to the total value.",
        ),
    }[rule]
    tasks.add(
        f"knapsack_{rule}", f"choose({names})",
        "Choose items, each at most once, with total weight at most `capacity`." + extra
        + " Return the list of chosen indices. Maximize the total value.",
        make, judge, base, goal="max", rivals=with_bonus,
    )  # fmt: skip


for _rule in ("plain", "two", "groups", "conflicts", "pairs"):
    _knapsack(_rule)


# --- scheduling ------------------------------------------------------------------------------------


def _machines(rule: str) -> None:
    def make(rng):
        n, m = size(rng, 30, 100), rng.randint(3, 8)
        if rule == "unrelated":
            return ([numbers(rng, m, 5, 100) for _ in range(n)],)
        jobs = numbers(rng, n, 5, 100)
        if rule == "speeds":
            return jobs, [rng.randint(1, 5) for _ in range(m)]
        if rule == "families":
            return jobs, [rng.randrange(6) for _ in range(n)], 40, m
        return jobs, m

    def loads(args, answer):
        if rule == "unrelated":
            total = [0.0] * len(args[0][0])
            for i, k in enumerate(answer):
                total[k] += args[0][i][k]
        elif rule == "speeds":
            total = [0.0] * len(args[1])
            for i, k in enumerate(answer):
                total[k] += args[0][i] / args[1][k]
        else:
            total, seen = [0.0] * args[-1], set()
            for i, k in enumerate(answer):
                total[k] += args[0][i]
                if rule == "families" and (k, args[1][i]) not in seen:
                    seen.add((k, args[1][i]))
                    total[k] += args[2]
        return total

    def width(args):
        if rule == "unrelated":
            return len(args[0][0])
        return len(args[1]) if rule == "speeds" else args[-1]

    def judge(args, answer):
        if not is_labels(answer, len(args[0]), width(args)):
            return None
        total = loads(args, answer)
        return sum(x * x for x in total) if rule == "squares" else max(total)

    def base(args):
        answer = []
        for _ in args[0]:
            options = range(width(args))
            answer.append(min(options, key=lambda k: max(loads(args, [*answer, k]))))
        return answer

    def longest_first(args):
        def length(i):
            return min(args[0][i]) if rule == "unrelated" else args[0][i]

        total, answer = [0.0] * width(args), [0] * len(args[0])
        seen = set()
        for i in sorted(range(len(args[0])), key=length, reverse=True):
            options = []
            for k in range(width(args)):
                extra = args[0][i][k] if rule == "unrelated" else args[0][i]
                if rule == "speeds":
                    extra /= args[1][k]
                if rule == "families" and (k, args[1][i]) not in seen:
                    extra += args[2]
                options.append((total[k] + extra, k))
            total[min(options)[1]], answer[i] = min(options)
            if rule == "families":
                seen.add((answer[i], args[1][i]))
        yield answer

    names, given = {
        "identical": ("jobs, machines", "`jobs[i]` is the length of job i"),
        "squares": ("jobs, machines", "`jobs[i]` is the length of job i"),
        "speeds": ("jobs, speed", "Job i takes `jobs[i] / speed[k]` on machine k"),
        "unrelated": ("time", "`time[i][k]` is the time of job i on machine k"),
        "families": (
            "jobs, family, setup, machines",
            "`jobs[i]` is the length of job i and `family[i]` its family; every distinct family on a "
            "machine adds `setup` to that machine once",
        ),
    }[rule]
    goal = "sum of the squared machine loads" if rule == "squares" else "largest machine load"
    tasks.add(
        f"machines_{rule}", f"assign({names})",
        f"{given}. Assign every job to one machine, numbered from 0. Return a list with the machine of "
        f"each job. Minimize the {goal}.",
        make, judge, base, rivals=longest_first,
    )  # fmt: skip


for _rule in ("identical", "squares", "speeds", "unrelated", "families"):
    _machines(_rule)


def _sequence(rule: str) -> None:
    def make(rng):
        n = size(rng, 25, 70)
        jobs, weight = numbers(rng, n, 5, 50), numbers(rng, n, 1, 10)
        horizon = sum(jobs)
        if rule == "setup":
            return jobs, [[rng.randint(1, 60) for _ in range(n)] for _ in range(n)]
        if rule == "release":
            return jobs, weight, [rng.randint(0, horizon * 2 // 3) for _ in range(n)]
        return jobs, weight, [rng.randint(10, horizon) for _ in range(n)]

    def judge(args, order):
        jobs = args[0]
        if not is_order(order, len(jobs)):
            return None
        now, cost, before = 0, 0, None
        for i in order:
            if rule == "setup":
                now += (args[1][before][i] if before is not None else 0) + jobs[i]
                cost, before = now, i
                continue
            if rule == "release":
                now = max(now, args[2][i])
            now += jobs[i]
            late = now - args[2][i]
            if rule == "release":
                cost += args[1][i] * now
            elif rule == "tardiness":
                cost += args[1][i] * max(0, late)
            else:
                cost += args[1][i] * (late > 0)
        return cost + 1

    def base(args):
        n = len(args[0])
        return list(range(n)) if rule == "setup" else sorted(range(n), key=lambda i: args[2][i])

    def rivals(args):
        n, jobs = len(args[0]), args[0]
        if rule == "setup":
            order, left = [0], set(range(1, n))
            while left:
                order.append(min(left, key=lambda j: args[1][order[-1]][j]))
                left.remove(order[-1])
            yield order
            return
        weight, date = args[1], args[2]
        yield sorted(range(n), key=lambda i: jobs[i] / weight[i])
        if rule == "release":
            now, left, order = 0, set(range(n)), []
            while left:
                ready = [i for i in left if date[i] <= now] or [min(left, key=lambda i: date[i])]
                order.append(max(ready, key=lambda i: weight[i] / jobs[i]))
                left.remove(order[-1])
                now = max(now, date[order[-1]]) + jobs[order[-1]]
            yield order
            return
        kept, late = [], []
        for i in base(args):
            kept.append(i)
            if sum(jobs[j] for j in kept) > date[i]:
                late.append(min(kept, key=lambda j: weight[j] / jobs[j]))
                kept.remove(late[-1])
        yield kept + sorted(late, key=lambda i: jobs[i] / weight[i])

    names, text = {
        "setup": (
            "jobs, setup",
            "Running job j right after job i costs an extra `setup[i][j]`. Minimize the finish time of "
            "the last job.",
        ),
        "release": (
            "jobs, weight, release",
            "Job i cannot start before `release[i]`. Minimize the sum of `weight[i]` times the finish "
            "time of job i.",
        ),
        "tardiness": (
            "jobs, weight, due",
            "A job that finishes after `due[i]` is late by the difference. Minimize the sum of "
            "`weight[i]` times the lateness of job i.",
        ),
        "late_count": (
            "jobs, weight, due",
            "Minimize the total `weight[i]` of the jobs that finish after `due[i]`.",
        ),
    }[rule]
    tasks.add(
        f"sequence_{rule}", f"schedule({names})",
        "One machine runs one job at a time; `jobs[i]` is the length of job i. " + text
        + " Return the order of the jobs as a list of indices.",
        make, judge, base, rivals=rivals,
    )  # fmt: skip


for _rule in ("setup", "release", "tardiness", "late_count"):
    _sequence(_rule)


def _flowshop(rule: str) -> None:
    def make(rng):
        return ([numbers(rng, m, 1, 99) for m in [rng.randint(3, 8)] * size(rng, 15, 45)],)

    def judge(args, order):
        (time,) = args
        if not is_order(order, len(time)):
            return None
        done, total = [0] * len(time[0]), 0
        for i in order:
            for k, t in enumerate(time[i]):
                done[k] = max(done[k], done[k - 1] if k else 0) + t
            total += done[-1]
        return total if rule == "flow" else done[-1]

    def slopes(args):
        (time,) = args
        last = len(time[0]) - 1

        def slope(i):
            return sum((2 * k - last) * t for k, t in enumerate(time[i]))

        yield sorted(range(len(time)), key=lambda i: -slope(i))
        yield sorted(range(len(time)), key=lambda i: -sum(time[i]))

    goal = (
        "sum of the finish times of all jobs" if rule == "flow" else "finish time of the last job"
    )
    tasks.add(
        f"flowshop_{rule}", "schedule(time)",
        "`time[i][k]` is the time of job i on machine k. Every job goes through machines 0, 1, 2, ... "
        "in that order, each machine runs one job at a time, and all machines process the jobs in "
        f"the same order. Return that order as a list of job indices. Minimize the {goal}.",
        make, judge, lambda args: sorted(range(len(args[0])), key=lambda i: sum(args[0][i])),
        rivals=slopes,
    )  # fmt: skip


_flowshop("makespan")
_flowshop("flow")


# --- graphs ----------------------------------------------------------------------------------------


def _acyclic(n: int, edges) -> bool:
    parent = list(range(n))

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        a, b = root(a), root(b)
        if a == b:
            return False
        parent[a] = b
    return True


def _nodes(rule: str, weighted: bool) -> None:
    maximize = rule in ("independent", "clique")

    def make(rng):
        n = size(rng, 30, 90)
        edges = graph(rng, n, n * 0.5 if rule == "clique" else rng.uniform(3, 8))
        return (n, edges, numbers(rng, n, 1, 50)) if weighted else (n, edges)

    def valid(args, picked):
        n, edges = args[0], args[1]
        inside = set(picked)
        if rule == "cover":
            return all(a in inside or b in inside for a, b in edges)
        if rule == "independent":
            return not any(a in inside and b in inside for a, b in edges)
        if rule == "clique":
            return sum(a in inside and b in inside for a, b in edges) == math.comb(len(inside), 2)
        if rule == "dominating":
            near = neighbours(n, edges)
            return all(i in inside or near[i] & inside for i in range(n))
        return _acyclic(n, [e for e in edges if e[0] not in inside and e[1] not in inside])

    def judge(args, picked):
        if not is_subset(picked, args[0]) or not valid(args, picked):
            return None
        return sum(args[2][i] for i in picked) if weighted else len(picked)

    def base(args):
        n, near = args[0], neighbours(args[0], args[1])
        if maximize:
            order = sorted(range(n), key=lambda i: len(near[i]) * (-1 if rule == "clique" else 1))
            picked = []
            for i in order:
                if valid(args, [*picked, i]):
                    picked.append(i)
            return picked
        picked = list(range(n))
        for i in sorted(range(n), key=lambda i: len(near[i])):
            rest = [j for j in picked if j != i]
            if valid(args, rest):
                picked = rest
        return picked

    def greedy(args):
        n, near = args[0], neighbours(args[0], args[1])
        weight = args[2] if weighted else [1] * n
        picked, left = [], set(range(n))
        if rule == "independent":
            while left:
                picked.append(max(left, key=lambda i: weight[i] / (1 + len(near[i] & left))))
                left -= near[picked[-1]] | {picked[-1]}
        elif rule == "clique":
            while left:
                picked.append(max(left, key=lambda i: len(near[i] & left)))
                left &= near[picked[-1]]
        elif rule == "dominating":
            while left:
                spare = [i for i in range(n) if i not in picked]
                picked.append(max(spare, key=lambda i: len((near[i] | {i}) & left) / weight[i]))
                left -= near[picked[-1]] | {picked[-1]}
        elif rule == "cover":
            while any(near[i] & left for i in left):
                picked.append(max(left, key=lambda i: len(near[i] & left) / weight[i]))
                left.remove(picked[-1])
        yield picked or [0]

    text = {
        "cover": "Choose nodes so that every edge has at least one chosen end",
        "independent": "Choose nodes so that no edge has both ends chosen",
        "clique": "Choose nodes so that every two chosen nodes are joined by an edge",
        "dominating": "Choose nodes so that every node is chosen or has a chosen neighbour",
        "feedback": "Choose nodes to delete so that the remaining graph has no cycle",
    }[rule]
    goal = "total weight" if weighted else "number"
    tasks.add(
        f"nodes_{rule}{'_weighted' if weighted else ''}",
        "select(n, edges, weight)" if weighted else "select(n, edges)",
        "An undirected graph has nodes 0 to n-1 and `edges`, a list of pairs (a, b)."
        + (" `weight[i]` is the weight of node i." if weighted else "")
        + f" {text}. Return the list of chosen nodes. {'Maximize' if maximize else 'Minimize'} the "
        f"{goal} of chosen nodes.",
        make, judge, base, goal="max" if maximize else "min", rivals=greedy,
    )  # fmt: skip


for _rule in ("cover", "independent", "dominating", "feedback"):
    _nodes(_rule, False)
    _nodes(_rule, True)
_nodes("clique", False)


def _labels(rule: str) -> None:
    def make(rng):
        n = size(rng, 30, 90)
        edges = graph(rng, n, rng.uniform(4, 10))
        if rule in ("colors", "color_sum"):
            return n, edges
        weighted = [(a, b, rng.randint(1, 30)) for a, b in edges]
        return (n, weighted, rng.randint(3, 5)) if rule == "kcut" else (n, weighted)

    def judge(args, answer):
        n, edges = args[0], args[1]
        if not is_labels(answer, n, {"kcut": args[-1], "cut": 2, "halves": 2}.get(rule, n)):
            return None
        if rule in ("colors", "color_sum"):
            if any(answer[a] == answer[b] for a, b in edges):
                return None
            return len(set(answer)) if rule == "colors" else sum(answer) + n
        if rule == "halves" and abs(2 * sum(answer) - n) > 1:
            return None
        return sum(w for a, b, w in edges if answer[a] != answer[b])

    def base(args):
        n, edges = args[0], args[1]
        if rule == "halves":
            return [i % 2 for i in range(n)]
        answer = [-1] * n
        if rule in ("colors", "color_sum"):
            near = neighbours(n, edges)
            for i in range(n):
                taken = {answer[j] for j in near[i]}
                answer[i] = next(c for c in range(n) if c not in taken)
            return answer
        k = args[-1] if rule == "kcut" else 2
        for i in range(n):
            inside = [0] * k
            for a, b, w in edges:
                other = b if a == i else a if b == i else None
                if other is not None and answer[other] >= 0:
                    inside[answer[other]] += w
            answer[i] = inside.index(min(inside))
        return answer

    def rivals(args):
        n, edges = args[0], args[1]
        near = neighbours(n, edges)
        if rule in ("colors", "color_sum"):
            answer = [-1] * n
            for i in sorted(range(n), key=lambda i: len(near[i]), reverse=rule == "colors"):
                taken = {answer[j] for j in near[i]}
                answer[i] = next(c for c in range(n) if c not in taken)
            yield answer
        if rule == "halves":
            link = {}
            for a, b, w in edges:
                link[a, b] = link[b, a] = w
            answer = [int(2 * i >= n) for i in range(n)]
            yield list(answer)
            pull = [0] * n
            for _ in range(n):
                for i in range(n):
                    pull[i] = sum(
                        w if answer[j] != answer[i] else -w for j in near[i] for w in [link[i, j]]
                    )
                gain, a, b = max(
                    (pull[a] + pull[b] - 2 * link.get((a, b), 0), a, b)
                    for a in range(n) for b in range(n) if answer[a] < answer[b]
                )  # fmt: skip
                if gain <= 0:
                    break
                answer[a], answer[b] = 1, 0
            yield answer

    names, text, goal = {
        "colors": (
            "n, edges",
            "Give every node a colour (an integer from 0) so that the two ends of an edge differ. "
            "Minimize the number of distinct colours.",
            "min",
        ),
        "color_sum": (
            "n, edges",
            "Give every node a label (an integer from 0) so that the two ends of an edge differ. "
            "Minimize the sum of all labels.",
            "min",
        ),
        "cut": (
            "n, edges",
            "Label every node 0 or 1. Maximize the total weight of the edges whose ends have different "
            "labels.",
            "max",
        ),
        "kcut": (
            "n, edges, k",
            "Label every node with an integer from 0 to k-1. Maximize the total weight of the edges "
            "whose ends have different labels.",
            "max",
        ),
        "halves": (
            "n, edges",
            "Label every node 0 or 1 so that the two groups differ in size by at most one. Minimize the "
            "total weight of the edges whose ends have different labels.",
            "min",
        ),
    }[rule]
    kind = "pairs (a, b)" if rule in ("colors", "color_sum") else "triples (a, b, weight)"
    tasks.add(
        f"labels_{rule}", f"label({names})",
        f"An undirected graph has nodes 0 to n-1 and `edges`, a list of {kind}. {text} Return the list "
        "of labels.",
        make, judge, base, goal=goal, rivals=rivals,
    )  # fmt: skip


for _rule in ("colors", "color_sum", "cut", "kcut", "halves"):
    _labels(_rule)


# --- cover and location ----------------------------------------------------------------------------


def _cover(rule: str) -> None:
    def make(rng):
        n, m = size(rng, 30, 80), size(rng, 25, 60)
        sets = [sorted(rng.sample(range(n), rng.randint(2, max(3, n // 6)))) for _ in range(m)]
        for i in range(n):
            if not any(i in s for s in sets):
                sets[rng.randrange(m)].append(i)
        if rule == "limited":
            return n, sets, rng.randint(4, 8)
        return (n, sets, numbers(rng, m, 1, 40)) if rule == "weighted" else (n, sets)

    def judge(args, picked):
        n, sets = args[0], args[1]
        if not is_subset(picked, len(sets)):
            return None
        covered = {x for i in picked for x in sets[i]}
        if rule == "limited":
            return len(covered) if len(picked) <= args[2] else None
        if len(covered) < n:
            return None
        return sum(args[2][i] for i in picked) if rule == "weighted" else len(picked)

    def base(args):
        n, sets = args[0], args[1]
        picked, covered = [], set()
        for i in sorted(range(len(sets)), key=lambda i: -len(sets[i])):
            if (rule == "limited" and len(picked) == args[2]) or len(covered) == n:
                break
            if set(sets[i]) - covered:
                picked.append(i)
                covered |= set(sets[i])
        return picked

    def greedy(args):
        n, sets = args[0], [set(s) for s in args[1]]
        cost = args[2] if rule == "weighted" else [1] * len(sets)
        picked, left = [], set(range(n))
        while left and not (rule == "limited" and len(picked) == args[2]):
            picked.append(max(range(len(sets)), key=lambda i: len(sets[i] & left) / cost[i]))
            if not sets[picked[-1]] & left:
                picked.pop()
                break
            left -= sets[picked[-1]]
        yield picked

    names, text = {
        "plain": ("n, sets", "together contain every element. Minimize the number of chosen sets."),
        "weighted": (
            "n, sets, cost",
            "together contain every element. Minimize the total `cost[i]` of the chosen sets.",
        ),
        "limited": (
            "n, sets, k",
            "number at most `k`. Maximize how many distinct elements they contain together.",
        ),
    }[rule]
    tasks.add(
        f"cover_{rule}", f"select({names})",
        "`sets` is a list of lists of elements, which are integers from 0 to n-1. Choose sets that "
        f"{text} Return the list of chosen set indices.",
        make, judge, base, goal="max" if rule == "limited" else "min", rivals=greedy,
    )  # fmt: skip


for _rule in ("plain", "weighted", "limited"):
    _cover(_rule)


def _location(rule: str) -> None:
    def make(rng):
        n = size(rng, 40, 110)
        where = points(rng, n)
        return where, (numbers(rng, n, 100, 1500) if rule == "open_cost" else rng.randint(4, 9))

    def judge(args, picked):
        where, extra = args
        if not picked or not is_subset(picked, len(where)):
            return None
        if rule != "open_cost" and len(picked) != extra:
            return None
        if rule == "spread":
            return min(math.dist(where[a], where[b]) for a in picked for b in picked if a != b)
        near = [min(math.dist(p, where[c]) for c in picked) for p in where]
        if rule == "center":
            return max(near)
        return sum(near) + (sum(extra[i] for i in picked) if rule == "open_cost" else 0)

    def base(args):
        where, extra = args
        n = len(where)
        if rule == "open_cost":
            return sorted(range(n), key=lambda i: extra[i])[:5]
        ranked = sorted(range(n), key=lambda i: where[i])
        return [ranked[(2 * k + 1) * n // (2 * extra)] for k in range(extra)]

    def rivals(args):
        where, extra = args
        n = len(where)
        if rule in ("center", "spread"):
            for first in range(0, n, max(1, n // 6)):
                picked, near = [first], [math.dist(p, where[first]) for p in where]
                while len(picked) < extra:
                    picked.append(max(range(n), key=near.__getitem__))
                    near = [
                        min(d, math.dist(p, where[picked[-1]]))
                        for d, p in zip(near, where, strict=True)
                    ]
                yield picked
            return
        picked, near, cost = [], [1e9] * n, extra if rule == "open_cost" else [0] * n
        while rule == "open_cost" or len(picked) < extra:
            total, c = min(
                (cost[c] + sum(min(d, math.dist(p, where[c])) for d, p in zip(near, where, strict=True)), c)
                for c in range(n) if c not in picked
            )  # fmt: skip
            if rule == "open_cost" and total >= sum(near):
                break
            picked.append(c)
            near = [min(d, math.dist(p, where[c])) for d, p in zip(near, where, strict=True)]
        yield picked

    names, text, goal = {
        "median": (
            "where, k",
            "Choose exactly `k` of them as centres. Minimize the sum over all points of the distance "
            "to the nearest centre.",
            "min",
        ),
        "center": (
            "where, k",
            "Choose exactly `k` of them as centres. Minimize the largest distance from any point to its "
            "nearest centre.",
            "min",
        ),
        "spread": (
            "where, k",
            "Choose exactly `k` of them. Maximize the smallest distance between two chosen points.",
            "max",
        ),
        "open_cost": (
            "where, cost",
            "Choose any non-empty subset as centres; opening centre i costs `cost[i]`. Minimize the sum "
            "of opening costs plus, over all points, the distance to the nearest centre.",
            "min",
        ),
    }[rule]
    tasks.add(
        f"location_{rule}", f"select({names})",
        f"`where` is a list of (x, y) points; distance is Euclidean. {text} Return the list of chosen "
        "indices.",
        make, judge, base, goal=goal, rivals=rivals,
    )  # fmt: skip


for _rule in ("median", "center", "spread", "open_cost"):
    _location(_rule)


# --- orderings and geometry ------------------------------------------------------------------------


def _arrange(rule: str) -> None:
    def make(rng):
        n = size(rng, 15, 40)
        if rule in ("linear", "bandwidth"):
            return n, graph(rng, n, rng.uniform(3, 6))
        flow = [[0 if i == j else rng.randint(0, 20) for j in range(n)] for i in range(n)]
        if rule == "ranking":
            return (flow,)
        where = points(rng, n)
        return flow, [[round(math.dist(a, b)) for b in where] for a in where]

    def judge(args, order):
        n = args[0] if rule in ("linear", "bandwidth") else len(args[0])
        if not is_order(order, n):
            return None
        if rule == "ranking":
            return sum(args[0][a][b] for k, a in enumerate(order) for b in order[k + 1 :])
        if rule == "assignment":
            flow, far = args
            return sum(flow[i][j] * far[order[i]][order[j]] for i in range(n) for j in range(n))
        spot = {node: k for k, node in enumerate(order)}
        gaps = [abs(spot[a] - spot[b]) for a, b in args[1]]
        return max(gaps) if rule == "bandwidth" else sum(gaps)

    def base(args):
        n = args[0] if rule in ("linear", "bandwidth") else len(args[0])
        if rule == "ranking":
            return sorted(range(n), key=lambda i: -sum(args[0][i]))
        return list(range(n))

    def rivals(args):
        if rule == "ranking":
            (prefer,) = args
            n = len(prefer)
            yield sorted(range(n), key=lambda i: sum(prefer[j][i] - prefer[i][j] for j in range(n)))
        elif rule == "assignment":
            flow, far = args
            n = len(flow)
            busy = sorted(range(n), key=lambda i: -sum(flow[i]) - sum(row[i] for row in flow))
            central = sorted(range(n), key=lambda p: sum(far[p]))
            place = [0] * n
            for i, p in zip(busy, central, strict=True):
                place[i] = p

            def share(i):
                return sum(
                    flow[i][k] * far[place[i]][place[k]] + flow[k][i] * far[place[k]][place[i]]
                    for k in range(n)
                )

            for i in range(n):
                for j in range(i):
                    before = share(i) + share(j)
                    place[i], place[j] = place[j], place[i]
                    if share(i) + share(j) >= before:
                        place[i], place[j] = place[j], place[i]
            yield place
        else:
            n, near = args[0], neighbours(*args)
            for first in sorted(range(n), key=lambda i: len(near[i]))[:5]:
                order = [first]
                for i in order:
                    order += sorted(near[i] - set(order), key=lambda j: len(near[j]))
                yield order

    names, text = {
        "linear": (
            "n, edges",
            "An undirected graph has nodes 0 to n-1 and `edges`, a list of pairs. Place the nodes on a "
            "line. Return the nodes from left to right. Minimize the sum over edges of the distance "
            "between the positions of their ends.",
        ),
        "bandwidth": (
            "n, edges",
            "An undirected graph has nodes 0 to n-1 and `edges`, a list of pairs. Place the nodes on a "
            "line. Return the nodes from left to right. Minimize the largest distance between the "
            "positions of the two ends of an edge.",
        ),
        "ranking": (
            "prefer",
            "`prefer[i][j]` is the reward for placing i before j. Return an order of all indices. "
            "Maximize the total reward over all pairs, each counted in the direction it is placed.",
        ),
        "assignment": (
            "flow, far",
            "`flow[i][j]` is the traffic between facilities i and j, and `far[p][q]` the distance between "
            "places p and q. Return a list `place` that gives each facility a different place. Minimize "
            "the sum over all i, j of flow[i][j] * far[place[i]][place[j]].",
        ),
    }[rule]
    tasks.add(
        f"arrange_{rule}", f"arrange({names})", text, make, judge, base,
        goal="max" if rule == "ranking" else "min", rivals=rivals,
    )  # fmt: skip


for _rule in ("linear", "bandwidth", "ranking", "assignment"):
    _arrange(_rule)


def _square_grid(n: int) -> tuple[int, list[tuple[float, float]]]:
    side = math.ceil(math.sqrt(n))
    spots = [((i % side + 0.5) / side, (i // side + 0.5) / side) for i in range(n)]
    return side, spots


def _circles_judge(args, circles):
    if len(circles) != args[0]:
        return None
    for i, (x, y, r) in enumerate(circles):
        if not (r > 0 and r <= x <= 1 - r and r <= y <= 1 - r):
            return None
        if any(math.dist((x, y), c[:2]) < r + c[2] - 1e-9 for c in circles[:i]):
            return None
    return sum(c[2] for c in circles)


def _circles_base(args):
    side, spots = _square_grid(args[0])
    return [(x, y, 0.5 / side - 1e-12) for x, y in spots]


tasks.add(
    "geometry_circles", "circles(n)",
    "Place `n` circles inside the unit square [0, 1] x [0, 1] without overlap. The radii may differ. "
    "Return a list of n tuples (x, y, r). Every circle must lie fully inside the square. Maximize the "
    "sum of the radii.",
    lambda r: (size(r, 7, 40),), _circles_judge, _circles_base, goal="max",
)  # fmt: skip


def _scatter_judge(args, spots):
    if len(spots) != args[0] or not all(0 <= x <= 1 and 0 <= y <= 1 for x, y in spots):
        return None
    return min(math.dist(a, b) for i, a in enumerate(spots) for b in spots[:i])


def _edge_grids(args):
    """Grids that touch the border, straight and with every other row shifted."""
    (n,) = args
    for columns in range(2, n):
        rows = -(-n // columns)
        if rows > 1:
            spots = [(i % columns, i // columns) for i in range(n)]
            yield [(x / (columns - 1), y / (rows - 1)) for x, y in spots]
            yield [((x + y % 2 / 2) / (columns - 0.5), y / (rows - 1)) for x, y in spots]


tasks.add(
    "geometry_scatter", "scatter(n)",
    "Place `n` points in the unit square [0, 1] x [0, 1]. Return a list of n tuples (x, y). Maximize "
    "the smallest distance between any two points.",
    lambda r: (size(r, 7, 40),), _scatter_judge, lambda args: _square_grid(args[0])[1], goal="max",
    rivals=_edge_grids,
)  # fmt: skip
