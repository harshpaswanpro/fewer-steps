# Fewer steps

> **How do you cut walking in a busy warehouse?** Moving best sellers every night gave nothing. Collecting similar orders together gave 18% more.

In a warehouse, people spend much of the day walking. In a festive week, orders jump and different products sell. This project simulates 30 days with such a peak and compares four ways to keep the walking short. You can also plan a trip yourself and try to beat the computer.

**[Open the warehouse](https://harshpaswanpro.github.io/fewer-steps/)**

![The warehouse at walking height: orange and blue racks full of cartons, aisle numbers above and a cart with coloured boxes.](assets/hall.jpg)

Twelve orders are waiting and your cart takes six. Choose them on the scanner, push the cart through the aisles, and compare your metres with the oldest six and with the computer.

![The hall from above: coloured lights over the chosen products and the walking line on the floor.](assets/choose.jpg)

## What it found

288 products, 1,200 orders a day (1,680 on a festive day), six orders in each trip. Average of four simulated months:

| Plan | Metres walked per order | Orders per person, per hour |
|---|---|---|
| Products wherever there was room | 37 | 62 |
| Best sellers in front, set once | 26 | 74 |
| Best sellers in front, moved every night | 26 | 73 |
| Set once, similar orders together | 17 | 87 |

- **Moving best sellers every night did not pay.** I expected it to win. A few days of sales are full of chance, and the moves cost walking and handling too.
- **There is little left to win on the shelves.** Even a perfect shelf plan, made with full hindsight, saves only 11% to 13% of the walking on the festive days I checked.
- **Choosing which orders go together gave 18% more orders per person, per hour**, without moving a single product.
- **It needs orders to choose from.** With 12 orders waiting instead of 60, the gain falls from 18% to about 6.5%. With 12 orders waiting and 12 in a trip, it is zero.

![Orders per person per hour, by orders in one trip](assets/trips.png)

The result stayed the same when I made sales swing far more, and when seven days of sales were used instead of three.

## How it works

- `src/steps/model.py` makes orders from a sales ranking that shifts by category in the festive days and does not fully shift back.
- A person goes along the front, enters each aisle only as deep as needed and comes back. Time covers walking, picking, starting a trip and moving products.
- Similar orders: a trip starts with the oldest order, then adds the waiting order that needs the fewest extra metres, again and again.
- `web/` runs the same model for one festive day in the browser, in a 3D warehouse made in code with three.js (`hall.js`). A test checks that it matches Python.

```
pip install -e ".[dev]"
python -m steps        # about a minute; writes reports/, assets/trips.png and web/data.json
pytest -q
npm install && npm run build
```

## Limits

The warehouse, the products, the orders and all the times are simulated (`config.yml`). I had no company data, so the numbers compare plans and do not describe any real warehouse.

The model leaves out crowded aisles, heavy or fragile products, urgent orders, and the time to sort a mixed cart at the table. Sorting would take away part of the gain.

A practice project by Harsh Paswan. Not connected to any company.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
