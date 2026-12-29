# What-If simulator: check on the real model

**Date of check:** 23 December 2026
**Code version:** commit `1484569` (`POST /api/what-if`)
**Model:** trained ConvLSTM2D, `backend/saved_models/convlstm_climate_karnataka.keras`

## Purpose

To confirm that the What-If simulator gives sensible results with the trained model and
real IMD data. The automated tests use synthetic data and a stand-in model, so they check
the code but not the model's behaviour.

## Method

1. Take the 30 recorded days before the start date (for 1 July 2024: 1 to 30 June 2024).
2. Run the model on those days. This is the **original** forecast.
3. Change a copy of the same 30 days, on Karnataka land cells only, and run the model
   again. This is the **changed** forecast.
4. Difference = changed forecast minus original forecast.

Three settings were checked for each start date: both sliders at 0, rainfall -20%, and
temperature +2 °C (added to both Tmax and Tmin).

**How the averages were calculated.** Each figure is the plain average over all 432
Karnataka land cells and all 14 forecast days (432 × 14 = 6,048 values). Forecasts are
rounded to 2 decimal places before subtracting. The percentage is the average rainfall
difference divided by the average original rainfall forecast for the same start date.

**How capping was counted.** Each variable has 12,960 input values (30 days × 432 cells).
A value is counted as capped if the slider would have pushed it outside the range seen on
land in the 2010-2020 training years: rainfall 0 to 98.38 mm/day, Tmax 20.64 to 44.61 °C,
Tmin 8.28 to 29.57 °C.

## Results: start date 1 July 2024

| Setting | Rainfall (mm/day) | Tmax (°C) | Tmin (°C) | Capped: rainfall / Tmax / Tmin |
|---|---|---|---|---|
| Both sliders 0 | 0.000 | 0.000 | 0.000 | 0 / 0 / 0 |
| Rainfall -20% | -0.549 | -0.035 | -0.005 | 0 / 0 / 0 |
| Temperature +2 °C | +0.157 | +1.984 | +1.929 | 0 / 0 / 49 |

The 49 capped Tmin values are 0.38% of the Tmin inputs.

## Results: 1 July in three years

All three years are in the test period (2023-2025), which the model never saw in training.

| Start date | Original rainfall forecast (mm/day) | Rainfall -20%: change in rainfall | Temperature +2 °C: change in rainfall | Temperature +2 °C: change in Tmax | Temperature +2 °C: change in Tmin | Capped with +2 °C |
|---|---|---|---|---|---|---|
| 1 July 2023 | 8.077 | -0.262 mm/day (-3.2%) | +0.186 mm/day (+2.3%) | +1.986 °C | +1.912 °C | 0 |
| 1 July 2024 | 9.166 | -0.549 mm/day (-6.0%) | +0.157 mm/day (+1.7%) | +1.984 °C | +1.929 °C | 49 Tmin |
| 1 July 2025 | 8.535 | -0.370 mm/day (-4.3%) | +0.193 mm/day (+2.3%) | +1.982 °C | +1.917 °C | 0 |

With both sliders at 0, every difference and every capped count was 0 in all three years.
With rainfall -20%, no values were capped in any year.

## What the results show

- **Zero change gives zero difference**, so any difference on screen comes from the sliders.
- **20% less rain in the input lowers the rainfall forecast by about 3 to 6%**, not 20%.
  The forecast also depends on the time of year, temperature and rainfall outside
  Karnataka, which were not changed.
- **+2 °C in the input stays close to +2 °C in the forecast.** The model predicts the change
  from the last day it saw, so warming that day carries through all 14 days.
- **+2 °C also raises the rainfall forecast slightly.** This is a pattern the model learned.
  It is not evidence that warming causes more rain.

## Limits of this check

- Only three start dates, all 1 July. Other seasons may respond differently.
- It shows how the model's forecast responds to changed inputs. It is not a climate change
  prediction, and there are no recorded observations to score a changed forecast against.
