# Runbook: box-size model

For whoever runs the model each day. Every check in the code has an entry here,
under the same name it has in the run report.

## The daily run

1. `python run.py` (or the scheduler does it).
2. Open the newest `runs/<run_id>/report.md`. The first line says the outcome.
3. Act on the outcome:

| Outcome | Meaning | What you do |
|---|---|---|
| PUBLISHED | Every check passed | Nothing. The report can go out. |
| PUBLISHED_WITH_WARNINGS | It solved and the answer is sound, but something moved | Read each WARN entry below before anyone acts on it. |
| HELD | It solved, but a check says the answer can't be trusted | Don't send it. Follow the ERROR entry. |
| STOPPED | It never reached the solver | Don't send anything. Follow the ERROR entry. |

4. `runs/run_log.csv` keeps one line per run. Look at it weekly for checks
   that fire often: something upstream needs fixing for good.

**The reference run.** Drift and unit checks compare today with the last run
someone signed off (`data/reference.json`). After a deliberate change (new box
catalogue, new season you accept as normal), rerun with `--promote`. Only a
PUBLISHED run can be promoted.

**Data problem or model problem?** Most failures are data. Fix those with the
data owner; a scientist doesn't need to hear about a missing weight. Escalate
when the data is right and the model still can't give a good answer, or when
the answer depends on a business decision the model doesn't make.

## Input checks (run stops)

### `schema`
- **Symptom:** a column is missing, or a number column has text in it ("12cm", "N/A").
- **Fix:** send the listed values to the feed owner. Don't hand-edit the file:
  the next feed will have the same problem.
- **Escalate:** no.

### `nulls`
- **Symptom:** rows with blank dimensions, weight or demand. The report names
  each SKU and which field is blank.
- **Fix:** get the values from the feed owner and rerun. Don't fill with averages:
  a guessed size picks a box.
- **Escalate:** no. If the same SKUs come back blank every day, ask whether they
  should be in scope at all.

### `duplicate_ids`
- **Symptom:** a SKU or box id appears twice.
- **Fix:** ask which row is current. Usually a feed that appended instead of replacing.
- **Escalate:** no.

### `non_positive`, `implausible_weight`, `negative_demand`
- **Symptom:** a size of 0 or less, weight of 0 or over 30 kg, demand below 0.
- **Fix:** feed owner. A demand below 0 is often returns netted into sales.
- **Escalate:** no.

### `implausible_dims`
- **Symptom:** a SKU side longer than 150 cm.
- **Fix:** check the unit of the whole feed before chasing single rows. Many rows
  at once almost always means mm or inches (and `unit_jump` fires too).
- **Escalate:** no.

### `unit_jump`
- **Symptom:** the median size (or weight) is 5x or more away from the reference
  run. About 10x on sizes means mm in a cm column.
- **Fix:** confirm the unit with the feed owner. Convert only once they confirm,
  and get the feed fixed so it doesn't recur.
- **Escalate:** no.

## Feasibility diagnosis (run stops)

### `sku_fits_no_box`
- **Symptom:** a SKU fits none of the candidate boxes. The report names the SKU,
  the closest box, and the side that is too long.
- **Fix:** first check the SKU's size with the catalogue team. A wrong size is a
  data fix.
- **Escalate:** yes, if the size is right. Whether to add a candidate box, or ship
  that SKU outside this model (oversize courier), is a scoping decision.

### `k_below_cover`
- **Symptom:** no single box fits every SKU, and k is smaller than the fewest
  sizes that do.
- **Fix:** raise k to the number in the report for today's run.
- **Escalate:** yes, if it keeps happening: k is a business setting.

### `k_too_small`
- **Symptom:** k is 0 or negative. A configuration error.
- **Fix:** fix the config. **Escalate:** no.

## Output checks (report held)

### `optimality_gap`
- **Symptom:** the solver hit its time limit before proving its answer is best,
  and the answer is more than 1% above the LP bound.
- **Fix:** check the time limit in the config. If someone shortened it, restore
  it and rerun. If the normal limit is in place and still runs out, look at
  what grew (more SKUs? more candidate boxes?).
- **Escalate:** yes, if it still won't close at the normal limit. The model may
  need reformulating or a different solver setting.
- **Note:** a WARN version of this check means it stopped early but is within 1%:
  fine to publish, say so in the report.

### `solver_status`
- **Symptom:** the solver says infeasible or found nothing, after diagnosis passed.
- **Fix:** none on your side. Diagnosis should have caught any data cause.
- **Escalate:** yes, with the run folder. This means the model and the diagnosis disagree.

### `unassigned`, `too_many_sizes`, `box_not_stocked`, `fit`, `cost_recompute`
- **Symptom:** the answer breaks a rule the model is meant to enforce: a SKU with no box,
  more than k sizes, a SKU in a box that isn't stocked or that it doesn't fit, or a
  total cost that doesn't match a recompute from the inputs.
- **Fix:** none on your side. These should never fire.
- **Escalate:** yes, immediately. This is a bug in the model code.

### `not_cheapest_box` (WARN)
- **Symptom:** given the boxes chosen, some SKUs aren't in their cheapest one.
  Happens when the solver stops early.
- **Fix:** usually clears with the normal time limit.

## Drift checks (published with warnings)

### `box_mix_shift`
- **Symptom:** the share of orders by box moved more than 15% from the reference run.
  The report lists which boxes went up and down.
- **Fix:** find out if demand really changed: a sale, a festive season, a new
  category. If yes, publish with the note, and tell procurement which boxes to
  stock up on. If nothing explains it, look for a demand-feed error before publishing.
- **Escalate:** no, unless the shift looks like a model problem (same inputs, different answer).

### `cost_per_order_shift`
- **Symptom:** cost per order moved more than 10% from the reference run.
- **Fix:** same as `box_mix_shift`. A bigger share of large items raises it.

## Escalating

Every HELD or STOPPED report ends with a hand-off block. Paste it, fill in the
question line, and attach the run folder (it holds the exact inputs). Say what
you've already ruled out, so nobody repeats it.
