"""Seeded synthetic data generator for a fictional luxury watch & jewellery retailer.

Writes raw CSVs (with deliberately injected dirty records) to data_generation/output/.
Every assumption is documented in docs/data_generation.md.

Run: python data_generation/generate.py
"""
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
START, END = date(2023, 12, 1), date(2026, 11, 30)
N_CUSTOMERS = 15_000
TARGET_LINES = 55_000  # expected demand lines before stock-outs remove some
OUT = Path(__file__).parent / "output"

rng = np.random.default_rng(SEED)

# code, name, tier, kind, n_skus, msrp range (CAD), cost/msrp ratio range, collections
BRANDS = [
    ("AUR", "Aurelius", "Haute", "watch", 25, (15000, 60000), (0.50, 0.58), ["Sovereign", "Equinox", "Tourbillon Noir"]),
    ("VAL", "Valcourt", "Luxury", "watch", 50, (3000, 15000), (0.42, 0.50), ["Meridian", "Regatta", "Chrono Sport"]),
    ("NOR", "Nordlys", "Entry luxury", "watch", 60, (400, 2500), (0.38, 0.45), ["Fjord", "Aurora", "Tundra"]),
    ("OPA", "Opaline", "Haute", "jewel", 30, (10000, 80000), (0.45, 0.55), ["Grand Atelier", "Celeste", "Riviera"]),
    ("MEL", "Maison Elise", "Luxury", "jewel", 60, (1500, 20000), (0.32, 0.40), ["Camelia", "Etoile", "Ruban"]),
    ("LUM", "Lumen & Co", "Entry luxury", "jewel", 75, (200, 2000), (0.25, 0.33), ["Petite", "Halo", "Everyday"]),
]
JEWEL_CATS = ["Ring", "Necklace", "Bracelet", "Earrings"]
LEAD_DAYS = {"Haute": (60, 120), "Luxury": (30, 60), "Entry luxury": (14, 35)}

STORES = pd.DataFrame(
    [
        ("S01", "Toronto Flagship", "Boutique", "Toronto", "ON", date(2012, 5, 1)),
        ("S02", "Vancouver Boutique", "Boutique", "Vancouver", "BC", date(2015, 9, 1)),
        ("S03", "Montreal Boutique", "Boutique", "Montreal", "QC", date(2018, 3, 1)),
        ("S04", "Online Store", "Online", "Toronto", "ON", date(2019, 11, 1)),
    ],
    columns=["store_id", "store_name", "channel", "city", "province", "opened_date"],
)
STORE_WEIGHT = np.array([0.32, 0.25, 0.18, 0.25])

# city, province, share of customers, home store
CITIES = [
    ("Toronto", "ON", 0.30, "S01"), ("Vancouver", "BC", 0.20, "S02"), ("Montreal", "QC", 0.15, "S03"),
    ("Calgary", "AB", 0.08, "S04"), ("Ottawa", "ON", 0.08, "S04"), ("Edmonton", "AB", 0.05, "S04"),
    ("Halifax", "NS", 0.04, "S04"), ("Winnipeg", "MB", 0.04, "S04"), ("Quebec City", "QC", 0.03, "S04"),
    ("Victoria", "BC", 0.03, "S04"),
]
SEGMENT_WEIGHT = {"VIP": 15, "Regular": 4, "Occasional": 1}  # relative purchase frequency
CLIENTELING_P = {"VIP": 0.20, "Regular": 0.05, "Occasional": 0.01, "GUEST": 0.0}


def nth_weekday(y, m, weekday, n):
    """n-th given weekday (Mon=0) of a month."""
    d = date(y, m, 1)
    return d + timedelta((weekday - d.weekday()) % 7 + 7 * (n - 1))


def make_products():
    rows = []
    for code, name, tier, kind, n, (lo, hi), (clo, chi), colls in BRANDS:
        for i in range(1, n + 1):
            msrp = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
            msrp = round(msrp, -2) if msrp >= 1000 else round(msrp, -1)
            cat = "Watch" if kind == "watch" else JEWEL_CATS[rng.integers(4)]
            coll = colls[rng.integers(3)]
            if rng.random() < 0.15:  # new launch during the period
                launch = START + timedelta(int(rng.integers(30, 900)))
            else:
                launch = date(2018, 1, 1) + timedelta(int(rng.integers(0, 2000)))
            rows.append(dict(
                sku=f"{code}-{i:04d}", product_name=f"{name} {coll} {cat} Ref. {i:03d}", category=cat,
                collection=coll, brand_name=name, brand_tier=tier,
                unit_cost=round(msrp * rng.uniform(clo, chi), 2), msrp=msrp,
                lead_time_days=int(rng.integers(*LEAD_DAYS[tier], endpoint=True)), launch_date=launch,
            ))
    return pd.DataFrame(rows)


def make_customers():
    n = N_CUSTOMERS
    seg = rng.choice(list(SEGMENT_WEIGHT), n, p=[0.05, 0.35, 0.60])
    ci = rng.choice(len(CITIES), n, p=[c[2] for c in CITIES])
    existing = rng.random(n) < 0.35  # customer base that pre-dates the data window
    offset = np.where(existing, -rng.integers(1, 2000, n), rng.integers(0, (END - START).days, n))
    return pd.DataFrame(dict(
        customer_id=[f"C{i:06d}" for i in range(1, n + 1)], segment=seg,
        city=[CITIES[i][0] for i in ci], province=[CITIES[i][1] for i in ci],
        signup_date=[START + timedelta(int(o)) for o in offset],
        home_store=[CITIES[i][3] for i in ci],  # internal only, not written
    ))


def make_holidays():
    rows = []
    for y in range(START.year, END.year + 1):
        us_thanks = nth_weekday(y, 11, 3, 4)
        for d, name in [
            (date(y, 1, 1), "New Year's Day"), (date(y, 2, 14), "Valentine's Day"),
            (nth_weekday(y, 5, 6, 2), "Mother's Day"), (nth_weekday(y, 6, 6, 3), "Father's Day"),
            (date(y, 7, 1), "Canada Day"), (nth_weekday(y, 10, 0, 2), "Thanksgiving"),
            (us_thanks + timedelta(1), "Black Friday"), (us_thanks + timedelta(4), "Cyber Monday"),
            (date(y, 12, 24), "Christmas Eve"), (date(y, 12, 25), "Christmas Day"),
            (date(y, 12, 26), "Boxing Day"), (date(y, 12, 31), "New Year's Eve"),
        ]:
            if START <= d <= END:
                rows.append((d, name))
    return pd.DataFrame(rows, columns=["holiday_date", "holiday_name"]).sort_values("holiday_date")


def make_campaigns():
    """Campaign table plus internal eligibility rule and demand elasticity (lift = 1 + elasticity * pct)."""
    rows = [
        dict(campaign_id="NONE", campaign_name="No campaign", campaign_type="None", discount_pct=0.0,
             start_date=None, end_date=None, rule=None, elasticity=0.0),
        dict(campaign_id="CLIENTELING", campaign_name="Clienteling (ad-hoc staff discount)",
             campaign_type="Clienteling", discount_pct=None, start_date=None, end_date=None, rule=None, elasticity=0.0),
    ]
    for y in range(START.year, END.year + 1):
        md, bf = nth_weekday(y, 5, 6, 2), nth_weekday(y, 11, 3, 4) + timedelta(1)
        for cid, name, ctype, pct, s, e, rule, el in [
            (f"VAL-{y}", f"Valentine's {y}", "Seasonal", 0.10, date(y, 2, 1), date(y, 2, 14), "jewel_nonhaute", 3.0),
            (f"MOM-{y}", f"Mother's Day {y}", "Seasonal", 0.10, md - timedelta(10), md, "jewel_nonhaute", 2.5),
            (f"SUM-{y}", f"Summer Clearance {y}", "Clearance", 0.30, date(y, 7, 1), date(y, 7, 31), "slow_movers", 1.0),
            (f"BF-{y}", f"Black Friday {y}", "Seasonal", 0.20, bf, bf + timedelta(3), "nonhaute", 4.0),
            (f"BOX-{y}", f"Boxing Week {y}", "Clearance", 0.25, date(y, 12, 26), date(y, 12, 31), "entry", 2.0),
        ]:
            if s >= START and e <= END:
                rows.append(dict(campaign_id=cid, campaign_name=name, campaign_type=ctype, discount_pct=pct,
                                 start_date=s, end_date=e, rule=rule, elasticity=el))
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    products, customers = make_products(), make_customers()
    holidays, campaigns = make_holidays(), make_campaigns()
    n_sku, D = len(products), (END - START).days + 1
    days = [START + timedelta(i) for i in range(D)]
    msrp, cost = products.msrp.to_numpy(), products.unit_cost.to_numpy()
    tier = products.brand_tier.to_numpy()
    is_jewel = (products.category != "Watch").to_numpy()

    # ---- SKU-level demand drivers
    popularity = rng.lognormal(0, 1, n_sku)
    base = popularity * msrp ** -0.7  # cheaper items sell more units
    trend_kind = rng.choice(["flat", "decline", "rise"], n_sku, p=[0.75, 0.15, 0.10])
    t = np.arange(D)[:, None] / (D - 1)
    trend = np.where(trend_kind == "decline", 1 - 0.7 * t, np.where(trend_kind == "rise", 1 + 0.8 * t, 1.0))
    launch_day = np.array([(d - START).days for d in products.launch_date])
    launched = np.arange(D)[:, None] >= launch_day[None, :]

    # ---- calendar seasonality
    month_f = np.array([0.80, 1.0, 0.85, 0.90, 1.0, 0.95, 0.85, 0.85, 0.90, 0.95, 1.15, 1.6])
    dow_f = np.array([0.80, 0.85, 0.90, 1.0, 1.15, 1.35, 1.10])
    day_f = np.array([month_f[d.month - 1] * dow_f[d.weekday()] for d in days]) * 1.06 ** (np.arange(D) / 365)
    jewel_boost, watch_boost, closure = np.ones(D), np.ones(D), np.ones((D, 4))
    for i, d in enumerate(days):
        y = d.year
        md, fd = nth_weekday(y, 5, 6, 2), nth_weekday(y, 6, 6, 3)
        bf = nth_weekday(y, 11, 3, 4) + timedelta(1)
        if date(y, 2, 7) <= d <= date(y, 2, 14):
            jewel_boost[i] = 1.6
        if md - timedelta(7) <= d <= md:
            jewel_boost[i] = 1.5
        if fd - timedelta(7) <= d <= fd:
            watch_boost[i] = 1.4
        if bf <= d <= bf + timedelta(3):
            day_f[i] *= 2.0
        if date(y, 12, 10) <= d <= date(y, 12, 24):
            day_f[i] *= 1.4
        if d == date(y, 12, 26):
            day_f[i] *= 1.5
        if (d.month, d.day) in [(12, 25), (1, 1)]:
            closure[i] = [0, 0, 0, 0.3]  # boutiques closed, online slow
    cat_f = np.where(is_jewel[None, :], jewel_boost[:, None], watch_boost[:, None])

    # ---- campaigns: which campaign applies to each (day, sku), and its volume lift
    slow = popularity <= np.quantile(popularity, 0.4)
    rules = {"jewel_nonhaute": is_jewel & (tier != "Haute"), "nonhaute": tier != "Haute",
             "entry": tier == "Entry luxury", "slow_movers": slow & (tier != "Haute")}
    camp_idx, lift = np.full((D, n_sku), -1), np.ones((D, n_sku))
    for c, r in campaigns.iterrows():
        if pd.isna(r.rule):
            continue
        s, e = (r.start_date - START).days, (r.end_date - START).days + 1
        mask = rules[r.rule]
        camp_idx[s:e, mask] = c
        lift[s:e, mask] = 1 + r.elasticity * r.discount_pct

    # ---- expected demand lines per (day, sku, store), scaled to TARGET_LINES
    lam = (day_f[:, None] * cat_f * trend * launched * lift * base)[:, :, None] * STORE_WEIGHT * closure[:, None, :]
    lam *= TARGET_LINES / lam.sum()
    counts = rng.poisson(lam)
    d_i, s_i, st_i = np.nonzero(counts)
    reps = counts[d_i, s_i, st_i]
    d_i, s_i, st_i = np.repeat(d_i, reps), np.repeat(s_i, reps), np.repeat(st_i, reps)
    qty = np.where((tier[s_i] == "Entry luxury") & (rng.random(len(s_i)) < 0.08), 2, 1)
    order = np.lexsort((rng.random(len(d_i)), d_i))  # by day, random within day
    d_i, s_i, st_i, qty = d_i[order], s_i[order], st_i[order], qty[order]

    # ---- returns decided up front so returned units go back on the shelf in the stock simulation.
    # Online returns more; clearance is final sale; returned 1-30 days after sale, within the window.
    c0 = camp_idx[d_i, s_i]
    is_clear = (c0 >= 0) & (campaigns.campaign_type == "Clearance").to_numpy()[np.maximum(c0, 0)]
    ret_day = d_i + rng.integers(1, 31, len(d_i))
    is_ret = (rng.random(len(d_i)) < np.where(st_i == 3, 0.12, 0.05)) & ~is_clear & (ret_day < D)
    q_ret = np.zeros(len(d_i), dtype=int)

    # ---- weekly inventory simulation; demand with no stock on hand is lost (stock-out)
    sundays = np.array([i for i, d in enumerate(days) if d.weekday() == 6])
    W = len(sundays)
    week_of_day = np.searchsorted(sundays, np.arange(D))  # days after the last Sunday -> W (partial week)
    launched_days = np.maximum(launched.sum(0), 1)
    ew = lam.sum(0) / launched_days[:, None] * 7  # expected weekly demand per sku-store
    lead_weeks = np.ceil(products.lead_time_days.to_numpy() / 7).astype(int)
    initial = np.ceil(ew * rng.uniform(6, 30, (n_sku, 1))).astype(int)
    initial[rng.random(n_sku) < 0.10] *= 3  # buyer over-ordered these SKUs
    initial = np.maximum(initial, 1)
    launch_week = np.where(launch_day > 0, week_of_day[np.clip(launch_day, 0, D - 1)], 0)
    on_hand = np.where((launch_day <= 0)[:, None], initial, 0)
    arrivals = np.zeros((W + 1 + lead_weeks.max() + 1, n_sku, 4), dtype=int)
    for s in np.flatnonzero(launch_day > 0):
        arrivals[launch_week[s], s] += initial[s]
    reorder_point = ew * (lead_weeks[:, None] + 2)
    reorder_qty = np.maximum(1, np.round(ew * 8)).astype(int)
    restock = np.zeros((W + 1, n_sku, 4), dtype=int)  # returned units, by week they come back

    keep = np.ones(len(d_i), dtype=bool)
    lost_units = 0
    line_week = week_of_day[d_i]
    bounds = np.searchsorted(line_week, np.arange(W + 2))
    snaps = []
    for w in range(W + 1):
        received = arrivals[w].copy()
        on_hand += received
        sold = np.zeros_like(on_hand)
        for i in range(bounds[w], bounds[w + 1]):
            s, st = s_i[i], st_i[i]
            if on_hand[s, st] == 0:
                keep[i] = False
                lost_units += qty[i]
                continue
            qty[i] = min(qty[i], on_hand[s, st])
            on_hand[s, st] -= qty[i]
            sold[s, st] += qty[i]
            if is_ret[i]:
                q_ret[i] = rng.integers(1, qty[i] + 1)
                restock[week_of_day[ret_day[i]], s, st] += q_ret[i]
        # ponytail: returns land at week end, so a unit returned mid-week is not resold until next week
        returned = restock[w]
        on_hand += returned
        if w == W:
            break  # trailing partial week: no snapshot
        live = np.flatnonzero(launch_week <= w)
        snaps.append(pd.DataFrame(dict(
            snapshot_date=days[sundays[w]], sku=np.repeat(products.sku.to_numpy()[live], 4),
            store_id=np.tile(STORES.store_id.to_numpy(), len(live)),
            units_on_hand=on_hand[live].ravel(), units_received=received[live].ravel(),
            units_returned=returned[live].ravel(), units_sold=sold[live].ravel(),
        )))
        on_order = arrivals[w + 1:].sum(0)
        need = (on_hand + on_order <= reorder_point) & (launch_week <= w)[:, None]
        for s, st in zip(*np.nonzero(need)):
            arrivals[w + lead_weeks[s], s, st] += reorder_qty[s, st]
    inventory = pd.concat(snaps, ignore_index=True)
    d_i, s_i, st_i, qty = d_i[keep], s_i[keep], st_i[keep], qty[keep]
    is_ret, ret_day, q_ret = is_ret[keep], ret_day[keep], q_ret[keep]

    # ---- group lines into orders (same day + store), ~12% of lines join the previous order
    o = np.lexsort((st_i, d_i))
    d_i, s_i, st_i, qty = d_i[o], s_i[o], st_i[o], qty[o]
    is_ret, ret_day, q_ret = is_ret[o], ret_day[o], q_ret[o]
    first = np.r_[True, (d_i[1:] != d_i[:-1]) | (st_i[1:] != st_i[:-1])]
    order_no = np.cumsum(first | (rng.random(len(d_i)) < 0.88)) - 1
    n_orders = order_no[-1] + 1
    o_day = d_i[np.r_[True, order_no[1:] != order_no[:-1]]]
    o_store = st_i[np.r_[True, order_no[1:] != order_no[:-1]]]
    o_maxprice = np.zeros(n_orders)
    np.maximum.at(o_maxprice, order_no, msrp[s_i])

    # ---- assign customers: guests, VIPs for big tickets, otherwise mostly the local customer base
    cust_day = np.array([(d - START).days for d in customers.signup_date])
    cust_w = customers.segment.map(SEGMENT_WEIGHT).to_numpy(float)

    def pool(mask):
        idx = np.flatnonzero(mask)
        idx = idx[np.argsort(cust_day[idx], kind="stable")]
        return cust_day[idx], idx, np.cumsum(cust_w[idx])

    pools = {st: pool(customers.home_store == st) for st in STORES.store_id}
    pools["VIP"], pools["ALL"] = pool(customers.segment == "VIP"), pool(np.ones(len(customers), bool))

    def draw(p, day):
        sd, idx, cw = p
        k = np.searchsorted(sd, day, side="right")  # only customers already signed up
        return -1 if k == 0 else idx[np.searchsorted(cw[:k], rng.random() * cw[k - 1], side="right")]

    o_cust = np.full(n_orders, -1)
    for k in range(n_orders):
        r = rng.random()
        if r < 0.08:
            continue  # guest checkout
        if o_maxprice[k] > 10000 and r < 0.60:
            c = draw(pools["VIP"], o_day[k])
        elif r < 0.85:
            c = draw(pools[STORES.store_id[o_store[k]]], o_day[k])
        else:
            c = -1
        o_cust[k] = c if c >= 0 else draw(pools["ALL"], o_day[k])
    cust_ids = customers.customer_id.to_numpy()
    segs = customers.segment.to_numpy()
    l_cust = o_cust[order_no]
    l_seg = np.where(l_cust >= 0, segs[np.maximum(l_cust, 0)], "GUEST")

    # ---- discounts: active campaign if eligible, else occasional clienteling discount
    c_idx = camp_idx[d_i, s_i]
    pct = np.where(c_idx >= 0, campaigns.discount_pct.fillna(0).to_numpy()[np.maximum(c_idx, 0)], 0.0)
    camp_id = np.where(c_idx >= 0, campaigns.campaign_id.to_numpy()[np.maximum(c_idx, 0)], "NONE").astype(object)
    clt = (c_idx < 0) & (rng.random(len(d_i)) < np.vectorize(CLIENTELING_P.get)(l_seg))
    pct = np.where(clt, np.round(rng.uniform(0.05, 0.15, len(d_i)), 2), pct)
    camp_id[clt] = "CLIENTELING"
    gross = qty * msrp[s_i]
    discount = np.round(gross * pct, 2)

    sales = pd.DataFrame(dict(
        sales_line_id=[f"SL-{i:07d}" for i in range(1, len(d_i) + 1)],
        order_id=[f"ORD-{k + 1:06d}" for k in order_no],
        order_date=[days[d] for d in d_i], sku=products.sku.to_numpy()[s_i],
        customer_id=np.where(l_cust >= 0, cust_ids[np.maximum(l_cust, 0)], "GUEST"),
        store_id=STORES.store_id.to_numpy()[st_i], campaign_id=camp_id, quantity=qty,
        unit_price=msrp[s_i], unit_cost=cost[s_i], discount_amount=discount,
    ))

    # ---- returns table (decided before the stock simulation); refund pro-rated by quantity
    ret = np.flatnonzero(is_ret)
    ret_day, q_ret = ret_day[ret], q_ret[ret]
    returns = pd.DataFrame(dict(
        return_id=[f"R-{i:06d}" for i in range(1, len(ret) + 1)], sales_line_id=sales.sales_line_id.to_numpy()[ret],
        return_date=[days[d] for d in ret_day], sku=sales.sku.to_numpy()[ret], store_id=sales.store_id.to_numpy()[ret],
        quantity_returned=q_ret, refund_amount=np.round((gross[ret] - discount[ret]) * q_ret / qty[ret], 2),
        return_reason=rng.choice(["Changed mind", "Gift return", "Sizing/fit", "Defect"], len(ret), p=[0.4, 0.25, 0.25, 0.1]),
    ))

    # ---- clean summary (computed before dirty records are injected)
    clean = sales.assign(net=sales.quantity * sales.unit_price - sales.discount_amount,
                         month=pd.to_datetime(sales.order_date).dt.strftime("%Y-%m"))
    monthly = clean.groupby("month").net.sum()

    # ---- inject dirty records (logged to dirty_records.csv)
    dirty = []

    def log(table, ids, issue):
        dirty.extend((table, i, issue) for i in ids)

    sales["order_date"] = sales.order_date.astype(str)
    # 120 duplicates, 60 null customer, 40 negative qty, 25 invalid date, 15 future date, 5 discount > gross
    pick = rng.choice(len(sales), 265, replace=False)
    dup, nullc, neg, bad, fut, disc = np.split(pick, [120, 180, 220, 245, 260])
    log("sales", sales.sales_line_id.iloc[dup], "duplicate_row")
    sales.loc[nullc, "customer_id"] = None
    log("sales", sales.sales_line_id.iloc[nullc], "null_customer_id")
    sales.loc[neg, "quantity"] = -sales.quantity.iloc[neg].to_numpy()
    log("sales", sales.sales_line_id.iloc[neg], "negative_quantity")
    sales.loc[bad, "order_date"] = rng.choice(["2024-02-30", "2025-13-01", "2026-04-31", "not a date"], len(bad))
    log("sales", sales.sales_line_id.iloc[bad], "invalid_date")
    sales.loc[fut, "order_date"] = [str(date(2027, 1, 1) + timedelta(int(x))) for x in rng.integers(0, 365, len(fut))]
    log("sales", sales.sales_line_id.iloc[fut], "future_date")
    sales.loc[disc, "discount_amount"] = np.round(sales.quantity.iloc[disc] * sales.unit_price.iloc[disc] * 1.5, 2)
    log("sales", sales.sales_line_id.iloc[disc], "discount_exceeds_gross")
    sales = pd.concat([sales, sales.iloc[dup]]).sort_values("sales_line_id", kind="stable")

    p = rng.choice(len(products), 7, replace=False)
    products.loc[p[:4], "category"] = ["  " + c.lower() + " " for c in products.category.iloc[p[:4]]]
    log("products", products.sku.iloc[p[:4]], "unnormalized_category")
    products.loc[p[4:], "collection"] = None
    log("products", products.sku.iloc[p[4:]], "null_collection")

    c = rng.choice(len(customers), 175, replace=False)
    customers.loc[c[25:], "city"] = None
    log("customers", customers.customer_id.iloc[c[25:]], "null_city")
    log("customers", customers.customer_id.iloc[c[:25]], "duplicate_row")
    customers = pd.concat([customers, customers.iloc[c[:25]]]).sort_values("customer_id", kind="stable")

    r = rng.choice(len(returns), 10, replace=False)
    sale_date = pd.to_datetime(sales.drop_duplicates("sales_line_id").set_index("sales_line_id")
                               .order_date.reindex(returns.sales_line_id.iloc[r]), errors="coerce")
    returns["return_date"] = returns.return_date.astype(str)
    returns.loc[r, "return_date"] = [str((d - pd.Timedelta(days=int(x))).date()) if pd.notna(d) else "2024-01-01"
                                     for d, x in zip(sale_date, rng.integers(1, 10, len(r)))]
    log("returns", returns.return_id.iloc[r], "return_before_sale")

    # ---- write
    files = {
        "products": products, "customers": customers.drop(columns="home_store"), "stores": STORES,
        "campaigns": campaigns.drop(columns=["rule", "elasticity"]), "holidays": holidays, "sales": sales,
        "returns": returns, "inventory_snapshots": inventory,
        "dirty_records": pd.DataFrame(dirty, columns=["table_name", "record_id", "issue"]),
    }
    for name, df in files.items():
        df.to_csv(OUT / f"{name}.csv", index=False)

    print("Row counts:")
    for name, df in files.items():
        print(f"  {name:<20} {len(df):>8,}")
    print(f"Sales date range (clean): {clean.order_date.min()} .. {clean.order_date.max()}")
    print(f"Demand units lost to stock-outs: {lost_units:,}")
    print(f"Stock-out share of inventory snapshots: {(inventory.units_on_hand == 0).mean():.1%}")
    print("Dirty records injected:")
    print(files["dirty_records"].groupby(["table_name", "issue"]).size().to_string())
    print("Net revenue by month (clean lines, CAD):")
    print(monthly.round(0).astype(int).map("{:,}".format).to_string())


if __name__ == "__main__":
    main()
