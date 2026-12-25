# Saved runs: the database

The What-If page can save a run, and the History page lists, opens and deletes saved runs.
They are kept in a database, so they are still there after a restart.

- **Database:** SQLite, which is a single file: `backend/instance/havamana.db`. It is created
  the first time the backend starts, and it is not in Git, so each laptop has its own runs.
- **Code:** everything is in `backend/database.py`. It uses SQLAlchemy, a Python library that
  turns Python classes into tables and writes the SQL for us.

## The tables

```mermaid
erDiagram
    what_if_runs ||--|{ run_results : "has three"
    what_if_runs {
        int id PK
        varchar name "optional, up to 80 characters"
        datetime created_at "UTC"
        date start_date
        double rainfall_change_pct
        double temperature_change_c
        date input_start
        date input_end
    }
    run_results {
        int id PK
        int run_id FK
        varchar variable "rainfall, tmax or tmin"
        double mean_change
        int capped_count
    }
```

**`what_if_runs`** has one row for each saved run.

| Column | What it holds |
|---|---|
| `id` | The run's number, given by the database |
| `name` | The optional name. Spaces at the ends are removed, and an empty name is saved as no name |
| `created_at` | When it was saved, in UTC. The website shows it in Indian time |
| `start_date` | The first day of the forecast |
| `rainfall_change_pct`, `temperature_change_c` | The two slider values |
| `input_start`, `input_end` | The first and last of the 30 recorded days the model read |

**`run_results`** has three rows for each run: one each for rainfall, Tmax and Tmin.

| Column | What it holds |
|---|---|
| `id` | The row's number |
| `run_id` | Which run this result belongs to |
| `variable` | `rainfall`, `tmax` or `tmin` |
| `mean_change` | The average change over Karnataka and all 14 days, in mm/day or °C |
| `capped_count` | How many input values were held at the limit of the training data |

For example, one run with a rainfall change of -20% from 1 July 2024:

| id | name | start_date | rainfall_change_pct | temperature_change_c |
|---|---|---|---|---|
| 1 | Dry July 2024 example | 2024-07-01 | -20 | 0 |

| id | run_id | variable | mean_change | capped_count |
|---|---|---|---|---|
| 1 | **1** | rainfall | -0.549 | 0 |
| 2 | **1** | tmax | -0.035 | 0 |
| 3 | **1** | tmin | -0.005 | 0 |

## Why two tables?

One run has three results. With one table we would have to do one of these:

- repeat the name, date and slider values on three rows, which could end up disagreeing, or
- add separate columns such as `rainfall_mean_change` and `tmax_mean_change`, and change the
  table every time a variable is added.

With two tables, each fact is stored once. This is called a one-to-many relationship: one run,
many results.

## What the foreign key does

`run_results.run_id` is a **foreign key**: it must match the `id` of a run that exists.

- The database refuses a result that belongs to no run.
- Deleting a run also deletes its results (`ON DELETE CASCADE`), so none are left behind.

SQLite ignores foreign keys unless each connection asks for them, so `database.py` turns them
on with `PRAGMA foreign_keys=ON`. It does this only for SQLite.

Two more rules protect the data. A run cannot have the same variable twice, and a variable must
be `rainfall`, `tmax` or `tmin`. A database cannot easily check that there are exactly three
results, so the function `save_run` checks that before saving.

## Saving a run, step by step

1. On the What-If page, the user presses **Save run**. The button works only when the maps match
   the sliders and the date.
2. The browser sends `POST /api/runs` with only the name, start date and slider values.
3. The server checks them. Bad input gets a 400 error, and nothing is saved.
4. The server runs the model itself, with the same code as `/api/what-if`. It ignores any results
   the browser sends, because a browser can be made to send anything.
5. The run and its three results are saved in one **transaction**: all four rows, or none.
6. The server replies with the saved run, and the page shows "Saved".

## Viewing a run, step by step

1. The History page asks `GET /api/runs`. The server uses two queries, however many runs there
   are: one for the runs, and one for all their results.
2. The user presses **View**. The saved details appear at once, because the page already has them.
3. The maps are **not** in the database. The page sends the saved settings to `/api/what-if`,
   and the model makes the maps again.
4. If the model fails, the saved details stay on screen, and the error appears where the maps
   would be.

If the model were retrained later, the new maps could differ from the saved averages.

**Edit in What-If** opens the What-If page with the same settings. **Delete** asks first, then
sends `DELETE /api/runs/<id>`.

| Request | What it does | Codes |
|---|---|---|
| `POST /api/runs` | Saves a run | 201 saved, 400 bad input, 503 model or database not available |
| `GET /api/runs` | Lists all runs, newest first | 200, 503 |
| `GET /api/runs/<id>` | Returns one run | 200, 404 no such run, 503 |
| `DELETE /api/runs/<id>` | Deletes a run and its results | 204 deleted, 404, 503 |

If the database cannot be opened, only these requests fail. Forecasts still work.

## Is it safe from SQL injection?

SQLAlchemy sends values separately from the SQL command. A name such as
`'; DROP TABLE what_if_runs; --` is saved as ordinary text. A test checks this.

## Moving to MySQL or PostgreSQL

> **Not tried yet.** HavaMana has only been run on SQLite. An automated test checks that
> SQLAlchemy can write the table definitions for MySQL and PostgreSQL, but the app has never
> been connected to either one. Test it fully before relying on it.

SQLite suits one laptop. MySQL or PostgreSQL would suit many people saving at the same time from
one shared server. These are the steps we expect:

1. Install the server and create an empty database called `havamana`, with a user who may create
   tables. For MySQL, use version 8.0.16 or newer with the `utf8mb4` character set.
2. Install a driver, the library Python uses to talk to that database:

   ```powershell
   python -m pip install pymysql            # MySQL
   python -m pip install "psycopg[binary]"  # PostgreSQL
   ```

3. Set the address before starting the backend. Never put a real password in Git.

   ```powershell
   $env:DATABASE_URL="mysql+pymysql://user:password@localhost:3306/havamana?charset=utf8mb4"
   $env:DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/havamana"
   ```

   Use only one of these. Symbols such as `@` or `/` in the password must be URL-encoded.
4. Start the backend. It creates the two tables. The code does not need to change.
5. Run `test_database.py` and `test_runs_api.py` against the new database. Today they always use
   a temporary SQLite file, so the `db` fixture in `conftest.py` would need changing.

Saved runs are not moved automatically. Copy `what_if_runs` first and `run_results` second,
because each result needs its run to exist.

The backend creates missing tables but does not change existing ones. If a column is added
later, use a migration tool such as Alembic.

## Tests

`backend/tests/test_database.py` tests the tables, and `backend/tests/test_runs_api.py` tests the
API. Each test uses its own temporary database, never the real one.
