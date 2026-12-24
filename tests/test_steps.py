import json
import subprocess
from pathlib import Path

import pytest
import yaml

from steps.model import PLANS, best_first, compare, month, run, slots, trips, walk

ROOT = Path(__file__).resolve().parents[1]
C = yaml.safe_load((ROOT / "config.yml").read_text())
SMALL = {**C, "orders": 300}


def test_every_order_is_collected_once():
    S, orders = slots(C), month(SMALL, 1)[1]
    where = list(range(len(S)))
    for similar in (False, True):
        got = trips(C, S, where, orders, similar)
        assert sorted(i for t in got for i in t) == sorted(i for o in orders for i in o)


def test_a_walk_goes_to_the_shelf_and_back():
    S = slots(C)
    for s in (0, 40, 200):
        assert walk(C, S, list(range(len(S))), [s]) == pytest.approx(S[s]["cost"])


def test_every_product_keeps_exactly_one_place():
    log = []
    run(SMALL, 2, "nightly", log)
    assert all(sorted(x["where"]) == list(range(288)) for x in log)


def test_grouping_similar_orders_saves_more_than_moving_products_every_night():
    r = compare(SMALL, 2)
    assert r["group"]["all"]["per_hour"] > 1.1 * r["once"]["all"]["per_hour"] > 1.1 * r["nightly"]["all"]["per_hour"]


def test_even_a_perfect_shelf_plan_saves_less_than_grouping():
    S, orders = slots(C), month(C, 1)[16]
    sales = [0] * len(S)
    for o in orders:
        for i in o:
            sales[i] += 1
    log = []
    run(C, 1, "once", log, 16)
    perfect = sum(walk(C, S, best_first(sales, S), t) for t in trips(C, S, best_first(sales, S), orders, False))
    grouped = sum(walk(C, S, log[15]["where"], t) for t in trips(C, S, log[15]["where"], orders, True))
    assert grouped < perfect < log[15]["metres"]


def test_web_page_gives_the_same_day():
    js = "import{day,PLANS}from'./web/model.js';const c=JSON.parse(process.argv[1]);console.log(JSON.stringify(PLANS.map(p=>{const r=day(c,1,p,14);return[r.metres.reduce((a,b)=>a+b,0),r.extra,r.where,r.orders.length]})))"
    got = json.loads(subprocess.run(["node", "--input-type=module", "-e", js, json.dumps(C)], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    for p, (metres, extra, where, n) in zip(PLANS, got):
        log = []
        x = run(C, 1, p, log, 15)[14]
        assert metres == pytest.approx(x["metres"]) and extra == pytest.approx(x["extra"]) and where == log[14]["where"] and n == x["orders"]
