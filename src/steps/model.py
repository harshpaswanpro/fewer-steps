"""One warehouse, thirty days with a festive peak in the middle, and four ways to keep walking short.
web/model.js is the same model."""

PLANS = ["room", "once", "nightly", "group"]


class Rng:
    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFF

    def u(self):
        self.s = self.s + 0x6D2B79F5 & 0xFFFFFFFF
        t = (self.s ^ self.s >> 15) * (self.s | 1) & 0xFFFFFFFF
        t ^= t + ((t ^ t >> 7) * (t | 61) & 0xFFFFFFFF) & 0xFFFFFFFF
        return (t ^ t >> 14) / 4294967296


def slots(c):
    """Every shelf place: aisle, side, depth in metres and the walk there and back."""
    out = []
    for a in range(c["aisles"]):
        x = (a - (c["aisles"] - 1) / 2) * c["aisle_gap"]
        for side in (-1, 1):
            for b in range(c["bays"]):
                d = (b + 1) * c["bay"]
                out.append({"a": a, "side": side, "b": b, "x": x, "d": d, "cost": 2 * (abs(x) + d + c["table"])})
    return out


def shuffle(r, n):
    v = list(range(n))
    for i in range(n - 1, 0, -1):
        j = int(r.u() * (i + 1))
        v[i], v[j] = v[j], v[i]
    return v


def month(c, seed):
    """Orders for each day. How well a product sells depends on its rank and on its category that week."""
    r, n = Rng(seed * 7717 + 1), c["aisles"] * 2 * c["bays"]
    rank = shuffle(r, n)
    base = [1 / (rank[i] + 6) for i in range(n)]
    mix = lambda lo, hi: [lo + (hi - lo) * r.u() for _ in range(c["categories"])]
    ones, fest, after = [1.0] * c["categories"], mix(*c["festive_mix"]), mix(*c["after_mix"])
    days = []
    for day in range(-1, c["days"]):       # day -1 is the last day before the month
        peak = c["festive"][0] <= day < c["festive"][1]
        m = fest if peak else after if day >= c["festive"][1] else ones
        total, sums = 0, []
        for i in range(n):
            total += base[i] * m[i % c["categories"]]
            sums.append(total)
        orders = []
        for _ in range(round(c["orders"] * (c["festive_orders"] if peak else 1))):
            u, k = r.u(), 1
            while k < len(c["lines"]) and u >= c["lines"][k - 1]:
                u -= c["lines"][k - 1]
                k += 1
            o = []
            while len(o) < k:
                t, lo, hi = r.u() * total, 0, n - 1
                while lo < hi:
                    q = (lo + hi) // 2
                    if sums[q] <= t:
                        lo = q + 1
                    else:
                        hi = q
                if lo not in o:
                    o.append(lo)
            orders.append(o)
        days.append(orders)
    return days


def walk(c, S, where, items):
    """Go along the front, enter each aisle that is needed as deep as necessary, and come back."""
    deep, lo, hi = {}, 0, 0
    for i in items:
        s = S[where[i]]
        deep[s["a"]] = max(deep.get(s["a"], 0), s["d"])
        lo, hi = min(lo, s["x"]), max(hi, s["x"])
    return 2 * (c["table"] + hi - lo + sum(deep.values()))


def trips(c, S, where, orders, similar):
    k = c["per_trip"]
    if not similar:
        return [[i for o in orders[t:t + k] for i in o] for t in range(0, len(orders), k)]
    need = [[(S[where[i]]["a"], S[where[i]]["x"], S[where[i]]["d"]) for i in o] for o in orders]
    out, wait, nxt = [], list(range(min(c["pool"], len(orders)))), c["pool"]
    while wait:
        first = wait.pop(0)
        load, n = list(orders[first]), 1
        deep, lo, hi = {}, 0, 0
        for a, x, d in need[first]:
            deep[a] = max(deep.get(a, 0), d)
            lo, hi = min(lo, x), max(hi, x)
        while n < k and wait:
            best, pick = None, 0
            for q, o in enumerate(wait):      # extra metres if this order joins the trip
                l2, h2, extra, new = lo, hi, 0, {}
                for a, x, d in need[o]:
                    l2, h2 = min(l2, x), max(h2, x)
                    had = new.get(a, deep.get(a, 0))
                    if d > had:
                        extra += d - had
                        new[a] = d
                extra += (h2 - l2) - (hi - lo)
                if best is None or extra < best - 1e-9:
                    best, pick = extra, q
            o = wait.pop(pick)
            load += orders[o]
            for a, x, d in need[o]:
                deep[a] = max(deep.get(a, 0), d)
                lo, hi = min(lo, x), max(hi, x)
            n += 1
        out.append(load)
        while len(wait) < c["pool"] and nxt < len(orders):
            wait.append(nxt)
            nxt += 1
    return out


def best_first(sales, S):
    where = [0] * len(S)
    items = sorted(range(len(S)), key=lambda i: (-sales[i], i))
    for i, s in zip(items, sorted(range(len(S)), key=lambda q: (S[q]["cost"], q))):
        where[i] = s
    return where


def update(c, S, where, sales):
    """One night: bring best sellers that sit far away to the front, in exchange for slow ones there."""
    front = sorted(range(len(S)), key=lambda q: (S[q]["cost"], q))[:c["hot"]]
    is_front = set(front)
    who = {s: i for i, s in enumerate(where)}
    hot = sorted(range(len(S)), key=lambda i: (-sales[i], i))[:c["hot"]]
    come = sorted((i for i in hot if where[i] not in is_front and sales[i] > 0), key=lambda i: (-sales[i] * S[where[i]]["cost"], i))
    hot = set(hot)
    leave = sorted((who[s] for s in front if who[s] not in hot), key=lambda i: (sales[i], i))
    moved, metres = [], 0
    for i, j in list(zip(come, leave))[:c["moves"]]:
        metres += S[where[i]]["cost"] + S[where[j]]["cost"]
        where[i], where[j] = where[j], where[i]
        moved += [i, j]
    return moved, metres


def run(c, seed, plan, log=None, last=None):
    S, days = slots(c), month(c, seed)
    day_before, days = days[0], days[1:][:last]
    n = len(S)
    where = shuffle(Rng(seed * 31 + 7), n)     # wherever there was room
    count = [[0] * n for _ in days]
    for d, orders in enumerate(days):
        for o in orders:
            for i in o:
                count[d][i] += 1
    before = [0] * n
    for o in day_before:
        for i in o:
            before[i] += 1
    if plan != "room":
        where = best_first(before, S)
    out = []
    for d, orders in enumerate(days):
        moved, extra = [], 0
        if plan == "nightly" and d:
            past = [sum(count[q][i] for q in range(max(0, d - c["look_back"]), d)) for i in range(n)]
            moved, extra = update(c, S, where, past)
        T = trips(c, S, where, orders, plan == "group")
        metres = sum(walk(c, S, where, t) for t in T)
        lines = sum(len(o) for o in orders)
        seconds = (metres + extra) / c["walk"] + lines * c["pick"] + len(T) * c["start"] + len(moved) / 2 * c["move_time"]
        out.append({"orders": len(orders), "metres": metres, "extra": extra, "seconds": seconds, "moved": len(moved) // 2})
        if log is not None:
            log.append({"where": where[:], "moved": moved, "trips": T, **out[-1]})
    return out


def summary(c, days):
    part = lambda a, b: days[a:b]
    f = lambda v: {"metres": sum(x["metres"] + x["extra"] for x in v) / sum(x["orders"] for x in v), "per_hour": 3600 * sum(x["orders"] for x in v) / sum(x["seconds"] for x in v), "people": sum(x["seconds"] for x in v) / len(v) / 3600 / 7.5}
    a, b = c["festive"]
    return {"all": f(days), "before": f(part(0, a)), "festive": f(part(a, b)), "after": f(part(b, len(days)))}


def compare(c, seeds=4):
    out = {}
    for p in PLANS:
        r = [summary(c, run(c, s, p)) for s in range(1, seeds + 1)]
        out[p] = {k: {m: sum(x[k][m] for x in r) / seeds for m in r[0][k]} for k in r[0]}
    return out
