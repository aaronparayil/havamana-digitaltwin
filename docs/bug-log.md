# Bug log

Bugs found in HavaMana, oldest fix first. Test names are in `backend/tests/`.
"No automated test" means there is no pytest test for that bug.
From BUG-17 on, the Commit column gives the commit title, because a commit cannot contain its own ID.
Their test outputs and screenshots are in [evidence](evidence/).
Entries BUG-01 to BUG-06 were written on 24 December 2026 from the September commits.

## Fixed

| ID | Problem | Steps to reproduce | Expected | Actual | Cause | Fix | Test name | Commit |
|---|---|---|---|---|---|---|---|---|
| BUG-01 | The trained model did not load on some computers | Start the backend with Keras 3.10, using the model file saved by Keras 3.15 | The trained model loads | Loading failed | Keras 3.10 does not accept a setting (`input_axes`) that 3.15 writes into the model file | If the full file fails to load, build the same network from our code and load only the weights | No automated test | `5dc4b2d` |
| BUG-02 | Made-up accuracy numbers could be shown as real results | Open the Model page when no saved test results are available | No numbers | Placeholder numbers, such as rainfall R² 0.68 | Example values were left in the API and the page | Removed them; only measured results are shown | No automated test | `5dc4b2d` |
| BUG-03 | A `.gitignore` rule did not work | Open `.gitignore` and look at the `backend/data_cache/*.nc` line | Plain text that Git can read | The line has a blank byte between every letter | It was saved as UTF-16 in a file that is otherwise UTF-8 | Rewrote the line as UTF-8 | No automated test | `5dc4b2d` |
| BUG-04 | Every API request was slow on Windows | Load any page and time the `/api/health` request | A few milliseconds | About 225 ms | `localhost` tried IPv6 first and waited before using IPv4 | Use `127.0.0.1` | No automated test | `815478d` |
| BUG-05 | The Model page briefly said the API was offline | Open the Model page while the API is running | A loading message | "Demo data / API offline" flashed first | The page treated "no answer yet" as "offline" | Show "Connecting to model…" until the first answer | No automated test | `815478d` |
| BUG-06 | The top bar ran off the screen on small laptops | Open the site in a window about 1100 px wide | Everything fits | Items were pushed off the right edge | The bar had no smaller layout for that width | Shrink Search and Tour to icons at narrow widths | No automated test | `16b6f7e` |
| BUG-07 | Rainfall change colours were the wrong way round | Look at a rainfall difference map where the forecast is drier | Drier is red, wetter is blue | Drier was blue | Rainfall used the temperature colours, where blue means lower | Swapped the two colour sets for rainfall only | No automated test | `c57853e` |
| BUG-08 | Chart dates were easy to misread | Look at the date axis of a forecast that starts on 1 July | "1 Jul" | "07/01", which can mean 7 January | Each page formatted dates itself | One shared date format in `src/formatDate.js` | No automated test | `e531732` |
| BUG-09 | The rainfall chart looked broken in dry weeks | Open a rainfall forecast where all 14 days are 0 | A clear message | An empty-looking chart | A line of zeros sits on the axis | Show "No rain forecast for these dates" | No automated test | `f375bed` |
| BUG-10 | The climatology period was labelled wrongly | Read the climatology label on the Comparisons page | 11 years (2010–2020) | 15 years | The label did not match the years used in the code | Corrected the labels and the README | No automated test | `787a5a9` |
| BUG-11 | What-If maps looked broken in dry months | Change only rainfall for a December date | An explanation of why the maps look the same | Three maps with no visible change and no reason given | A percentage of almost no rain is still almost none | Say why, and offer a variable that did change | No automated test | `782eb72` |
| BUG-12 | `/api/forecast/date` crashed on `nan` | `GET /api/forecast/date?date=nan` | 400 | 500 | pandas reads "nan" as an empty date, not as an error | Accept only real dates written as YYYY-MM-DD | `test_bad_dates_return_400[nan-forecast_date]` | `1760a74` |
| BUG-13 | `/api/forecast/date` crashed on a far-future date | `GET /api/forecast/date?date=9999-12-31` | 400 | 500 | There was no upper limit on the date | Limit start dates to one year after today | `test_bad_dates_return_400[9999-12-31-forecast_date]` | `1760a74` |
| BUG-14 | A date with a time lost its actual readings | `GET /api/forecast/date?date=2024-07-15T12:00` | 400 | 200, with a recorded date treated as a future one | Recorded dates are stored at midnight, so 12:00 did not match any | Accept only YYYY-MM-DD, with no time | `test_bad_dates_return_400[2010-07-15T12:00-forecast_date]` | `1760a74` |
| BUG-15 | `/api/predict` ignored the date it was given | `POST /api/predict` with `{"date": "2024-07-01"}` | A forecast from 1 July 2024 | A forecast from today | It called a function that reads the date from the URL, not from the request body | Both endpoints pass their date to one shared function | `test_predict_forecasts_from_the_date_it_was_given` | `d635a16` |
| BUG-16 | Some replay dates had no actual readings | Model page, Replay & verify, pick 19 December 2025 or later | Only dates that can be checked | A forecast with nothing to compare it with | Replay needs 14 recorded days after the start, and the data ends on 31 December 2025 | The date picker stops at 18 December 2025 | No automated test (checked in Chrome) | `f8a35e2` |
| BUG-17 | Future dates used the wrong 30 input days | What-If page, start date 24 December 2026, read the "Future date" note | 24 Nov to 23 Dec 2025 | 25 Nov to 24 Dec 2025 | The code looked up the start date itself and then added 1, so the input ended on the matching start day | Look up the day before the start and keep the + 1, as the outlooks in `/api/forecast/future` do. Fixed in What-If, `/api/forecast/date` and `/api/predict` | `test_future_date_uses_the_30_days_before_it`, `test_1_january_uses_the_latest_recorded_december`. Evidence: [test before](evidence/bug17-before-test.txt), [test after](evidence/bug17-after-test.txt), [page before](evidence/bug17-before-page.png), [page after](evidence/bug17-after-page.png) | "Use the 30 days before a future start date" |

## Open

| ID | Problem | Steps to reproduce | Expected | Actual | Cause | Fix | Test name | Commit |
|---|---|---|---|---|---|---|---|---|
| BUG-18 | `/api/forecast/future` accepts unknown scenarios | `GET /api/forecast/future?scenario=banana` | 400 | 200, with a normal forecast | | | | |
| BUG-19 | Old readings are labelled as current | Open the Overview page offline and look at the city table | "Saved reading" | "Observed now" | | | | |
