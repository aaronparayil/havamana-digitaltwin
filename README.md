# HavaMana: Climate Digital Twin (Phase 1)

An AI-powered digital twin of Karnataka's climate. A ConvLSTM2D model takes the last 30 days
of rainfall, maximum and minimum temperature on a 32×32 grid (~22 km cells) and forecasts the
next 14 days. It uses 16 years of IMD gridded observations (2010–2025): 2010–2020 for training,
2021–2022 for validation and 2023–2025 for testing.

The app has five pages:

| Page | What it shows |
| --- | --- |
| **Overview** | Live wind, temperature and air quality for 20 Indian cities on an interactive 3D globe (Open-Meteo, not this model's output) |
| **Model** | The Karnataka digital twin: 14-day forecasts as a 2D grid or 3D terrain, plus **Replay & verify**, which re-runs the model on past dates and scores it against what IMD actually recorded |
| **What-If** | Change the rainfall or temperature in the model's 30 input days and compare the original forecast, the changed forecast and the difference. Rainfall can change by up to ±30% in steps of 1%, and temperature by up to ±3 °C. **Save run** keeps the result |
| **History** | Saved What-If runs. View one again with its maps, open it in What-If, or delete it |
| **Comparisons** | Benchmark on the held-out 2023–2025 test split (1,083 forecasts) against persistence, climatology and linear-trend baselines |

What-If shows how the model responds to changed inputs. It is not a climate change prediction.
See [docs/what-if-validation.md](docs/what-if-validation.md) for the check on the real model,
and [docs/database.md](docs/database.md) for how runs are saved.

## Run locally

Requirements: Node 22.12 or newer, and Python 3.11 with the packages in `backend/requirements.txt`.
Setting up a new computer? See [Run it on another laptop](#run-it-on-another-laptop).

```bash
npm install
pip install -r backend/requirements.txt   # once, ideally inside a virtualenv
npm run dev                                # starts the Flask API (port 5005) and Vite (port 5173)
```

Then open http://localhost:5173.

**On Windows, for a demo:** double-click `Start Demo.bat`. It starts the API and the site in
two minimised windows, waits until the model is loaded, warms it up, and opens Chrome
full-screen (about 10 s from cold), in a separate Chrome with its own profile, so your own tabs
are not touched. F11 leaves or enters full screen. `Stop Demo.bat` shuts both down. Before a demo day,
run `npm run snapshot` while online. It refreshes the saved readings the Overview globe
falls back to if the venue has no internet. `npm run dev` automatically uses a virtualenv at `.venv`
or `../.venv` if one exists; set `HAVAMANA_PYTHON` to point at a specific interpreter.
`Start Demo.bat` follows the same settings.

The status pill in the top bar reads **Model active** once the trained model has loaded.
If it says *Baselines only*, the API is running without the model. Check the backend
console for the reason.

The processed dataset (`backend/data_cache/karnataka_climate_fused_2010_2025.nc`, ~140 MB)
is not in git. Place it there, or regenerate it from the raw IMD `.grd` files in `data/grd/`.

Other commands:

```bash
npm run build                  # production build of the frontend
npm run lint
python backend/evaluate.py     # recompute benchmark metrics and figures

pip install -r backend/requirements-dev.txt   # once, adds pytest
python -m pytest backend/tests                # backend tests, no dataset needed
npm run test:ui                               # date and What-If helper tests for the pages
```

## Run it on another laptop

For Windows, in PowerShell. You need Git, [Node.js](https://nodejs.org) 22.12 or newer and
[Python 3.11](https://www.python.org/downloads/). Check them with `node -v` and `py -3.11 --version`.

1. Get the code. Until the work is merged into `main`, use the `abhaydev` branch:

   ```powershell
   git clone -b abhaydev https://github.com/aaronparayil/havamana-digitaltwin.git
   cd havamana-digitaltwin
   ```

2. Install the packages. The Python ones go into a `.venv` folder inside the project:

   ```powershell
   npm install
   py -3.11 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r backend/requirements.txt
   ```

3. Make the data folder, then copy `karnataka_climate_fused_2010_2025.nc` (about 144 MB) into it
   from a laptop that has it. It is too big for Git. The trained model is already in the repository.

   ```powershell
   mkdir backend/data_cache
   ```

4. Start it, then open http://localhost:5173. The top bar should say **Model active**.

   ```powershell
   npm run dev
   ```

`npm run dev` finds `.venv` by itself, so you do not need `HAVAMANA_PYTHON`. Set it only to use a
different Python, because it is used instead of `.venv`:

```powershell
$env:HAVAMANA_PYTHON="C:\path\to\python.exe"
```

Saved What-If runs stay on each laptop, in `backend/instance/havamana.db`.

## Who can open the site

- `npm run dev` and `Start Demo.bat`: only this laptop.
- `npm run dev:share`: any device on the same Wi-Fi. It prints the address to open. There is no
  login, so everyone on that Wi-Fi can also see and delete saved runs and read the project's
  files. Use it only on a network you trust. If Windows asks, allow Node.js through the firewall.

The API accepts connections only from this laptop, and the website forwards `/api` requests to it.
Optional settings:

| Setting | Default | What it does |
|---|---|---|
| `HAVAMANA_PYTHON` | `.venv`, then `python` | Python that runs the backend |
| `HAVAMANA_API_HOST` | `127.0.0.1` | Address the API listens on; `0.0.0.0` lets other devices connect to it directly |
| `HAVAMANA_CORS_ORIGINS` | none | More websites that may call the API, separated by commas |
| `VITE_API_URL` | none | Makes the website call an API at another address. That API must allow this site in `HAVAMANA_CORS_ORIGINS` |
| `DATABASE_URL` | `backend/instance/havamana.db` | Database for saved runs |

## Demo walkthrough (about 5 minutes)

1. **Overview.** Spin the globe and toggle Wind / Temperature / Precipitation. Click
   *India*, then *Karnataka*. The camera flies down to the model's domain, and a second
   click opens the model.
2. **Model → Replay & verify → "2024 pre-monsoon heatwave".** The model saw only the 30
   days before 4 May 2024. Over the first 3 days its Tmax error is **0.23 °C**, against
   2.45 °C for climatology, with a spatial pattern match of r = 0.99. Switch the layer to
   *Actual Recorded* to compare, then to *Forecast Error*.
3. **"July 2023 Western Ghats deluge".** Switch to **3D** and press play. The coastal rain
   band stands up as terrain. Rainfall error is 39% lower than climatology, with pattern
   match r = 0.94.
4. **Comparisons.** The honest scorecard. Temperature is the model's strength: best
   Tmin overall, and best of four models for Tmax on days 2–5 and Tmin on days 2–7.
   Rainfall is the open problem, and improving it is future work.
5. **What-If.** Press **Try a monsoon example** (1 July 2024, rainfall −20%). The average rainfall
   forecast drops by about 0.55 mm/day (6%). **Reset** returns to today's date with no changes.
6. **Save run**, then **History**. Run the example again, type a name and press **Save run**. On
   the History page, press **View**: the saved details appear at once, and the model makes the maps again.

Presenter tips:

- **Guided tour:** the **Tour** button in the top bar runs a 16-step spotlight walkthrough of
  the whole site (it changes pages and opens the heatwave replay by itself). First-time
  visitors are offered it automatically. Use → / ← / Esc. Edit the steps in
  `src/components/tourSteps.js`; targets are `data-tour="..."` attributes in the markup.

- First-time visitors to the Model page get a "How the digital twin works" panel (3-step
  explanation, how to read the map, glossary). "Got it" folds it to a one-line bar; ⓘ icons
  next to jargon explain terms in place across the Model and Comparisons pages.

- `http://localhost:5173/model-test?replay=2024-05-04` opens a replay directly.
- On the Model page, **Space** plays or pauses the 14 days, and **← / →** step one day.
- Click a city dot on the Karnataka map to chart it. Hover any cell for forecast, recorded and error values.
- Hover a city on the globe for its live readings.
- The API needs about 5 s to start (longer on the first run after a reboot). Pages opened
  before it is ready show a loader and retry by themselves every few seconds, so there is
  no need to refresh.

## Known limitations

- The IMD record ends 31 Dec 2025. *Forecast ahead* for later dates is seeded with the
  most recent recorded 30 days from the same time of year, not live observations.
- Rainfall: the model forecasts light rain on many days that stay dry and underestimates
  downpours, so its average rainfall error is higher than the baselines'.
- The model was saved with Keras 3.15. On older Keras (for example 3.10 on Python 3.9)
  the loader rebuilds the architecture and loads the weights only. This was verified to
  reproduce the published test metrics exactly.
- The training, validation and test sets overlap slightly at the year ends. Samples are split by
  their first forecast day, and each forecast covers 14 days. So the last 13 training samples run
  into January 2021 (validation), and the last 13 validation samples run into January 2023 (test).
  No training sample contains a test day, but validation was used to choose the best version of the
  model. The effect should be small, but it has not been measured, because that needs retraining.

## Future work

- **Better rainfall forecasts:** reduce the light rain the model predicts on dry days.
- **Live IMD feed:** start forecasts from current observations instead of the latest recorded year.
- **Sector impact layers:** what a forecast means for farming, reservoirs and urban heat.
- **INSAT satellite data:** combine ISRO satellite products with the IMD grids to improve
  rainfall where weather stations are sparse.
- **All-India scale:** extend the Karnataka pilot to other states.
- **Early-warning alerts:** flag heatwaves and heavy rain by district.

## Project layout

```
backend/
  api/app.py            Flask API: /api/health, /api/forecast/date, /api/forecast/future, /api/predict, /api/what-if, /api/runs, /api/metrics
  database.py           saved What-If runs (SQLite through SQLAlchemy)
  start_dates.py        which start dates are allowed
  what_if.py            What-If calculation: changes the input window and compares forecasts
  tests/                pytest suite on small synthetic data
  models/               ConvLSTM2D architecture + loader, baseline forecasters
  data_pipeline/        IMD readers, regridding, normalisation, sequence building
  evaluation/           metrics and figure generation
  saved_models/         trained weights + scaler parameters
  outputs/              evaluation metrics JSON and figures
src/
  pages/                Overview (Dashboard), Model, Comparisons, What-If (Scenarios), History
  components/           Globe3D, ForecastTerrain3D, ForecastComparison, RunDetails, TopBar, Search, DatePicker
  styles/               design tokens, validated data colour scales, chart theme
docs/
  database.md           how saved runs are stored
  what-if-validation.md What-If checked on the real model
  test-cases.md         manual test cases for every page
  bug-log.md            every bug found and how it was fixed
  evidence/             test output and screenshots from bug fixes
```
