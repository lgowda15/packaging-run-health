# Break-it summary

| Scenario | Outcome | Flagged by | As expected | Run |
|---|---|---|---|---|
| baseline | PUBLISHED | - | yes | 20261126-092500_baseline |
| missing_values | STOPPED | nulls | yes | 20261126-092510_missing_values |
| mm_not_cm | STOPPED | implausible_dims, unit_jump | yes | 20261126-092510_mm_not_cm |
| oversized_sku | STOPPED | sku_fits_no_box | yes | 20261126-092510_oversized_sku |
| festive_spike | PUBLISHED_WITH_WARNINGS | box_mix_shift, cost_per_order_shift | yes | 20261126-092510_festive_spike |
| one_second_limit | HELD | optimality_gap, box_mix_shift, cost_per_order_shift | yes | 20261126-092535_one_second_limit |
