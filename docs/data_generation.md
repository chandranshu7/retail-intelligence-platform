# Synthetic Data Generation

Script: `data_generation/generate.py`. Output: `data_generation/output/*.csv` (gitignored).
Run it with `make data`. Every number below is an **input parameter**, not a result.

## Determinism
- One `numpy.random.default_rng(42)` is used for everything. The script never iterates over a set or a hash-ordered structure.
- Checked by running twice and comparing SHA-256 checksums of all CSVs.

## Scope
- **Period:** 2023-12-01 to 2026-11-30 (36 months). All money is CAD, pre-tax.
- **Scale:** 300 SKUs, 15,000 customers, 4 stores. Expected demand is scaled to about 55,000 order lines before stock-outs remove some.

## Products (6 fictional brands)
Brand names are invented. Any resemblance to real companies is coincidental.

| Brand | Tier | Kind | SKUs | MSRP range (CAD) | Cost / MSRP | Lead time (days) |
|---|---|---|---|---|---|---|
| Aurelius | Haute | Watch | 25 | 15,000–60,000 | 0.50–0.58 | 60–120 |
| Valcourt | Luxury | Watch | 50 | 3,000–15,000 | 0.42–0.50 | 30–60 |
| Nordlys | Entry luxury | Watch | 60 | 400–2,500 | 0.38–0.45 | 14–35 |
| Opaline | Haute | Jewellery | 30 | 10,000–80,000 | 0.45–0.55 | 60–120 |
| Maison Elise | Luxury | Jewellery | 60 | 1,500–20,000 | 0.32–0.40 | 30–60 |
| Lumen & Co | Entry luxury | Jewellery | 75 | 200–2,000 | 0.25–0.33 | 14–35 |

- MSRP is drawn log-uniformly within the range, rounded to $100 (or $10 below $1,000).
- Each SKU belongs to one of 3 collections per brand. Jewellery category is Ring, Necklace, Bracelet or Earrings, chosen uniformly.
- **Launch date:** 15% of SKUs launch during the period. The rest launched between 2018 and mid-2023.
- **Prices:** list price and cost are fixed for the whole period. There are no price increases.

## Demand model
Expected lines per (day, SKU, store) are the product of the factors below:
- **SKU appeal:** popularity is lognormal(0, 1) × MSRP^-0.7, so cheaper items sell more units.
- **SKU trend:** 75% flat, 15% declining linearly to 30% of starting demand (future underperformers), 10% rising to 180%.
- **Month:** Jan 0.80, Feb 1.0, Mar 0.85, Apr 0.90, May 1.0, Jun 0.95, Jul 0.85, Aug 0.85, Sep 0.90, Oct 0.95, Nov 1.15, Dec 1.6.
- **Day of week:** Mon 0.80 rising to Sat 1.35; Sun 1.10.
- **Growth:** 6% per year.
- **Event spikes:**
  - Black Friday to Cyber Monday ×2.0.
  - Dec 10–24 ×1.4.
  - Boxing Day ×1.5.
  - Valentine's week (Feb 7–14): jewellery ×1.6.
  - Mother's Day week: jewellery ×1.5.
  - Father's Day week: watches ×1.4.
- **Closures:** boutiques are closed on Dec 25 and Jan 1. Online runs at 30% on those days.
- **Store share:** Toronto Flagship 32%, Vancouver 25%, Montreal 18%, Online 25%.
- **Line counts:** Poisson draws from the expected values.
- **Quantity:** 1, except Entry-luxury lines, which are 2 units with 8% probability.

## Discount campaigns
Volume lift = `1 + elasticity × discount_pct`, applied only to eligible SKUs during the campaign.

| Campaign | Dates | Discount | Eligible SKUs | Elasticity |
|---|---|---|---|---|
| Valentine's | Feb 1–14 | 10% | Non-haute jewellery | 3.0 |
| Mother's Day | 10 days up to Mother's Day | 10% | Non-haute jewellery | 2.5 |
| Summer Clearance | Jul 1–31 | 30% | Non-haute SKUs in bottom 40% popularity | 1.0 |
| Black Friday | Black Friday to Cyber Monday | 20% | All non-haute | 4.0 |
| Boxing Week | Dec 26–31 | 25% | Entry luxury | 2.0 |

- **Clienteling:** ad-hoc staff discounts of 5–15% on lines with no campaign. Probability depends on the customer's segment: VIP 20%, Regular 5%, Occasional 1%, guest 0%. By construction these discounts do **not** raise volume.
- **Campaign row:** `discount_pct` is null for `CLIENTELING`, since the percentage varies per line.
- **Not output:** elasticities and eligibility rules are internal to the generator, so a Phase 5 analysis has to discover the effects from the data.

## Inventory (weekly, week ending Sunday)
- **Opening stock:** expected weekly demand × uniform(6, 30) weeks, minimum 1 unit. 10% of SKUs are deliberately over-bought (×3), which creates overstock.
- **Launches:** SKUs launched in the period receive their opening stock in their launch week.
- **Sales:** demand on a SKU and store with zero stock on hand is **lost**. That's a stock-out, and the line is never recorded.
- **Replenishment:** reviewed each Sunday. If on-hand plus on-order is at or below expected weekly demand × (lead-time weeks + 2), the store orders 8 weeks of demand (minimum 1). The order arrives `ceil(lead_time / 7)` weeks later and is counted in that week's `units_received`.
- **Snapshots:** one per SKU and store, from the SKU's launch week onward. The first week (Dec 1–3, 2023) is partial. Nov 30, 2026 (a Monday) is simulated but has no snapshot.
- **Returned units go back into stock** at the same store. They are added at the end of the week the return happens, reported in `units_returned`, and can be resold from the following week.
- **Stock balance:** closing on-hand = previous closing + received + returned − sold, for every SKU, store and week.

## Customers and orders
- **Segments:** VIP 5%, Regular 35%, Occasional 60%, assigned at signup. Purchase frequency weights are 15 : 4 : 1.
- **Cities:** 10 Canadian cities. Toronto, Vancouver and Montreal customers have their city's boutique as home store; all other cities use Online.
- **Signup:** 35% of customers signed up before the period. The rest sign up uniformly during it, and a customer can't order before their signup date. Some customers never order, like newsletter-only signups.
- **Orders:** lines on the same day and store are grouped into orders. Each line has a 12% chance of joining the previous order.
- **Customer per order:**
  - 8% are guest checkouts (`GUEST`).
  - Orders containing an item over $10k go to a VIP 60% of the time.
  - Otherwise, 85% go to a customer whose home store matches, and the rest to any customer.

## Returns
- **Decided before the stock simulation** so returned units can be restocked. Only lines that actually sold can be returned.
- **Return rate:** 5% of boutique lines and 12% of online lines. Clearance lines are final sale, so they're never returned.
- **Timing:** returned 1–30 days after the sale. Returns that would land after 2026-11-30 are dropped.
- **Refund:** the line's net amount, pro-rated by quantity returned.
- **Reasons:** Changed mind 40%, Gift return 25%, Sizing/fit 25%, Defect 10%.

## Injected dirty records
These are logged one row per record in `dirty_records.csv` (`table_name, record_id, issue`), so Phase 4 can show which records its tests caught.

| Table | Issue | Count |
|---|---|---|
| sales | `duplicate_row` (exact copy) | 120 |
| sales | `null_customer_id` | 60 |
| sales | `negative_quantity` | 40 |
| sales | `invalid_date` (e.g. `2024-02-30`, `not a date`) | 25 |
| sales | `future_date` (2027) | 15 |
| sales | `discount_exceeds_gross` (150% of gross) | 5 |
| products | `unnormalized_category` (e.g. `"  ring "`) | 4 |
| products | `null_collection` | 3 |
| customers | `duplicate_row` | 25 |
| customers | `null_city` | 150 |
| returns | `return_before_sale` | 10 |

The monthly revenue summary printed by the script is computed **before** dirty records are injected.
