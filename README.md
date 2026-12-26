# Packaging run-health

A box-size optimisation model, plus the checks that keep it safe to run every
day: validate inputs, diagnose infeasibility before solving, check the answer
after solving, compare with the last good run, and write a report someone can
act on or escalate.

> **All data here is synthetic.** SKUs, demand, box sizes, courier and board rates
> are generated or assumed (see `runhealth/config.py`). No real company's data
> or numbers are used. The aim is the workflow, not the INR figures.

## Quick start

```bash
pip install -r requirements.txt     # PuLP 2.9 ships the CBC solver
python run_all.py                   # baseline + 5 breaks, ~1 minute
python sweep_k.py                   # cost for k = 1..10, ~1 minute
python -m pytest -q                 # fast checks, < 1 second
```

One scenario at a time: `python run.py --scenario mm_not_cm`. Each run writes
`runs/<run_id>/` with `report.md`, `run.json`, `run.log`, the exact inputs, and
`assignments.csv` if it solved. `runs/run_log.csv` gets one line per run.

## The model: which box sizes to stock

Pick at most **k** box sizes from 50 candidates. Each SKU ships in its cheapest
stocked box that it fits.

- **Fit:** sort the SKU's and the box's sides longest to shortest. The SKU fits
  if each side + 2 cm clearance is no longer than the box's matching side.
  (Sorting is how rotation is allowed.)
- **Cost per unit:** courier rate x billable kg + box material, where
  billable kg = max(actual kg, L x W x H / 5000). Material = surface area x board rate.
- **Variables:** y_j = 1 if box j is stocked; x_ij = share of SKU i's units in box j.

```
min   Σ_i Σ_j demand_i · cost_ij · x_ij
s.t.  Σ_j x_ij = 1           every SKU gets a box
      x_ij ≤ y_j             only stocked boxes
      Σ_j y_j ≤ k            at most k sizes
      x_ij exists only where SKU i fits box j
```

This is a **p-median problem**. Once y is fixed, every SKU's best choice is its
cheapest open box, so x can stay continuous and only the 50 y's are binary.

The gap is measured against the model's own **LP relaxation** (y allowed between
0 and 1), solved separately in `model.lp_bound`. No integer answer can cost less,
so `(objective - bound) / objective` is an upper limit on how far from optimal
an answer can be. It doesn't rely on what the solver reports.

## One run

```
Generate inputs → Input checks → Feasibility diagnosis → Solve → Output checks → Report
                  (stop)         (stop)                          (hold)
```

| Stage | Checks | If one fails |
|---|---|---|
| Input | schema, nulls, duplicate ids, ranges, unit jump vs reference run | STOPPED, every bad row listed |
| Diagnosis | each SKU fits some box (names the closest box and the short side); k ≥ the fewest sizes that fit everything | STOPPED |
| Output | solver status, gap to LP bound, every SKU assigned to a stocked box it fits, cost recomputed from inputs, cheapest-box | HELD |
| Drift | box mix and cost per order vs the reference run | PUBLISHED_WITH_WARNINGS |

Each finding carries the next step from [RUNBOOK.md](RUNBOOK.md). HELD and
STOPPED reports end with a hand-off block for escalating to a scientist.

## Results

All from the runs in `runs/`. 600 SKUs, 50 candidate boxes, 8.35 lakh units a year.

**Baseline (k = 6):** optimal in about 9 s, 0.30% above the LP bound.
INR 20.9 crore a year, INR 250 per order.

| Box | L x W x H (cm) | Share of orders |
|---|---|---|
| B18 | 29 x 22 x 7 | 40.1% |
| B27 | 40 x 31 x 11 | 20.7% |
| B33 | 45 x 31 x 20 | 16.5% |
| B38 | 48 x 39 x 26 | 13.9% |
| B42 | 53 x 48 x 32 | 7.2% |
| B48 | 78 x 49 x 44 | 1.6% |

### Break it on purpose

| Break | Caught by | What happened |
|---|---|---|
| None (baseline) | all checks | Optimal; published and promoted to reference |
| 5 blank values | `nulls` | Stopped; all 5 SKUs and fields named |
| mm instead of cm | `unit_jump`, `implausible_dims` | Stopped; median longest side 275.5 vs 27.6 (10.0x) |
| 128 cm floor lamp | `sku_fits_no_box` | Passed input checks (valid data); stopped at diagnosis: "closest box B49 is 87 x 70 x 30 cm: 43 cm short on the longest side" |
| Festive demand x5 on kitchen, electronics, decor | `box_mix_shift`, `cost_per_order_shift` | Ran; a different set of 6 boxes, mix moved 92%, cost per order +55%. Published with warnings |
| 1-second time limit | `optimality_gap` | Stopped unproven at 34.2% above the LP bound; report held |

The 1-second result depends on the machine. On one run CBC already had the
optimum after 1 s; the check then saw a 0.30% gap and published with a warning,
which is the right call. `run_all.py` accepts either outcome as long as the
gap check fires.

### How many box sizes?

![Cost vs k](runs/cost_vs_k.png)

Going from 1 size to 2 cuts yearly cost from INR 136 crore to 46 crore; from
9 to 10 saves only INR 49 lakh. The saving from adding size k is the most it's
worth paying a year to carry that size, so the answer depends on the carrying
cost (storage, minimum orders, packing-station space, picking mistakes):

| Carrying cost per size per year | Best k |
|---|---|
| INR 10 lakh | 10 or more |
| INR 1 crore | 7 |
| INR 2.5 crore | 5 |

Full numbers: `runs/k_sweep.csv`.

## Assumptions and limits

- Rates in `config.py` are plausible guesses: INR 45 per billable kg,
  INR 60 per m² of board, volumetric divisor 5000.
- One unit per order; no multi-item orders.
- Boxes are rigid cuboids; no void fill, padding or poly mailers.
- Demand is yearly, not by day, so the box count ignores peak-day capacity.
- The drift check compares box ids. A new catalogue means re-promoting a reference.
- Courier rates are linear in kg. Real rate cards are slabs (per 0.5 kg) and zones.

## Layout

```
runhealth/
  config.py          every number and threshold
  generate.py        synthetic SKUs, demand, box catalogue
  costs.py           fit rule and cost per unit
  model.py           the MILP and the LP bound
  checks_input.py    input checks
  diagnose.py        feasibility diagnosis
  checks_output.py   output and drift checks
  findings.py        what a check returns; outcome rules
  report.py          report.md, run.json, run_log.csv
  pipeline.py        one run, start to finish; reference run
  breaks.py          the 5 breaks + baseline
run.py               one scenario from the command line
run_all.py           baseline + all breaks, with the summary table
sweep_k.py           cost vs k, chart
tests/               fast tests for every check
RUNBOOK.md           what to do when each check fires
```

Built with PuLP 2.9 and CBC. PuLP 3 and later changed the API and no longer
bundle CBC, which is why the version is pinned.
