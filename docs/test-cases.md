# Manual test cases

These cover what a person sees and clicks. The automated tests check the calculations, API and database.

**How to fill it in:** do the steps, write what really happened under *Actual result*, then Pass or Fail, your
name and the date. Do not change an old result. If a test fails, add the bug to [bug-log.md](bug-log.md), and
test again on a new row after the fix.

Start with `npm run dev` unless the steps say something else. Rows that delete something use a run you made for
that test.

## Every page

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-01 | Any page | Start the app with `npm run dev`. Open http://localhost:5173 and wait about 20 seconds | The top bar says "Model active" | | | | |
| TC-02 | Any page | Click each menu item: Overview, Model, Comparisons, What-If, History | Each page opens, and its menu item is highlighted | | | | |
| TC-03 | Any page | Press Ctrl+K, type `saved`, and click the result | The History page opens | | | | |
| TC-04 | Any page | Press **Tour**, then **Next** until the end | 15 steps, moving between pages by themselves. The last button says "Finish" | | | | |
| TC-05 | Any page | Start the tour, then press Esc | The tour closes | | | | |
| TC-06 | Any page | Make the window about 390 px wide (F12, then the phone icon), and open the menu button | Nothing runs off the side, and all five pages are in the menu | | | | |

## Overview

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-07 | Overview | Open the page with the internet on | Four tiles show temperature, wind, air quality and PM2.5. The globe loads | | | | |
| TC-08 | Overview | Drag the globe, and scroll over it | It turns and zooms | | | | |
| TC-09 | Overview | Press **Wind**, **Temperature**, then **Precipitation** | The title, colours and scale below the globe change each time | | | | |
| TC-10 | Overview | Press **India**, then **Karnataka**, then **Karnataka** again | The globe flies in twice, then the Model page opens | | | | |
| TC-11 | Overview | Hover over a city dot | That city's readings appear | | | | |
| TC-12 | Overview | In the city table, press **By temp**, then **By AQI** | The order of the cities changes | | | | |
| TC-13 | Overview | Press **Show all 20 cities**, then **Show fewer** | All 20 cities show, then the shorter list returns | | | | |
| TC-14 | Overview | In a new Incognito window, press F12, open Network, block `*open-meteo.com*`, then reload the page | An "Offline" note gives the date of the saved readings, and the city table says "Saved reading", not "observed now" | | | | |

## Model

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-15 | Model: Forecast ahead | Open the page and press **Forecast ahead** | A map and a city chart for the next 14 days | | | | |
| TC-16 | Model: Forecast ahead | Press each outlook: Next 14 days, Monsoon Surge, North Karnataka Heatwave, Post-Monsoon Showers | The forecast dates and the map change each time | | | | |
| TC-17 | Model: Forecast ahead | Press **Rainfall**, **Max Temp**, then **Min Temp** | The map, scale and chart change to that variable | | | | |
| TC-18 | Model: Forecast ahead | Press **11-Year Normal**, then **State Anomaly** | The map shows the 2010–2020 average, then the forecast minus that average | | | | |
| TC-19 | Model: Forecast ahead | Click an empty part of the page. Press Space, then Space again, then the left and right arrow keys | The days play, then pause. The arrows move one day at a time | | | | |
| TC-20 | Model: Forecast ahead | Press **3D**, then **2D** | The map changes to 3D terrain and back | | | | |
| TC-21 | Model: Forecast ahead | Click a city dot on the map | The chart changes to that city | | | | |
| TC-22 | Model: Replay & verify | Press **Replay & verify** | The start date is 4 May 2024, and a forecast loads | | | | |
| TC-23 | Model: Replay & verify | Press **Actual Recorded**, then **Forecast Error** | The map shows the IMD readings, then the difference from the forecast | | | | |
| TC-24 | Model: Replay & verify | Press the "July 2023 Western Ghats deluge" card | The start date changes to 24 Jul 2023, and rainfall is shown | | | | |
| TC-25 | Model: Replay & verify | Open the date picker and go to December 2025 | 18 Dec 2025 can be chosen. 19 Dec 2025 and later cannot | | | | |

## Comparisons

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-26 | Comparisons | Open the page | A table of four models. ConvLSTM2D shows MAE of 4.39 for rainfall, 1.25 for Tmax and 0.93 for Tmin | | | | |
| TC-27 | Comparisons | Look at the "best" tags in the table | One per column, on the lowest MAE or the highest R² | | | | |
| TC-28 | Comparisons | Press each of the three variable buttons | The lead-day chart and the city chart change | | | | |
| TC-29 | Comparisons | Read "Reading the results" | It says openly that rainfall is the open problem | | | | |

## What-If

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-30 | What-If | Open the page | The start date is today, both sliders are at 0, and all average changes are 0.00 | | | | |
| TC-31 | What-If | Press **Try a monsoon example** | 1 Jul 2024 and −20%. Average changes: −0.55 mm rainfall, −0.04 °C max temp, −0.01 °C min temp | | | | |
| TC-32 | What-If | Click the rainfall slider, then press the right arrow key | It moves by 1% | | | | |
| TC-33 | What-If | Drag both sliders to each end | Rainfall stops at −30% and +30%. Temperature stops at −3 °C and +3 °C | | | | |
| TC-34 | What-If | Move a slider, but do not press Run | A message says to press **Run**, and **Save run** is disabled | | | | |
| TC-35 | What-If | Choose 1 Jul 2024, set rainfall to 0% and temperature to +3 °C, and press **Run** | A note says some input values were capped. Max temp changes by about +2.98 °C | | | | |
| TC-36 | What-If | Choose 24 Dec 2026, set both sliders to 0, and press **Run** | A "Future date" note says the input days are 24 Nov 2025 to 23 Dec 2025 | | | | |
| TC-37 | What-If | Choose 24 Dec 2026, set rainfall to −20%, and press **Run** | A note explains why the rainfall maps look the same | | | | |
| TC-38 | What-If | Open the date picker and go one year ahead | Today's date next year can be chosen. The day after cannot | | | | |
| TC-39 | What-If | Choose another variable, day and city | The three maps and the chart change to match | | | | |
| TC-40 | What-If | Press **Reset** | Today's date, and both sliders at 0 | | | | |
| TC-41 | What-If | Press **Try a monsoon example**, type a name, and press **Save run** | "Saved as …" with a link to History. **Save run** is then disabled | | | | |
| TC-42 | What-If | Move a slider, press **Run**, and save without a name | "Saved without a name." | | | | |

## History

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-43 | History | Open the page after saving two runs | The newest is first. A run without a name says "No name" | | | | |
| TC-44 | History | Compare the saved time with the clock | It is Indian time | | | | |
| TC-45 | History | Save a run called `'; DROP TABLE what_if_runs; --`, then open History | The name shows as plain text, and all other runs are still there | | | | |
| TC-46 | History | Press **View** on a run | A pop-up shows the saved details at once. The maps appear after a short wait | | | | |
| TC-47 | History | In the pop-up, change the variable, day and city | The maps and chart change | | | | |
| TC-48 | History | Close the pop-up with the X, Esc, **Close**, and a click outside, opening it again each time | It closes every time | | | | |
| TC-49 | History | Open the pop-up and press Tab many times | The highlight stays inside the pop-up | | | | |
| TC-50 | History | Open the pop-up and press **Edit in What-If** | What-If opens with the saved date and sliders, and runs them | | | | |
| TC-51 | History | On a run you made for this test, press **Delete**, then **Cancel** | The run is still there | | | | |
| TC-52 | History | On a run you made for this test, press **Delete**, then **Yes, delete** | Only that run disappears, and it is still gone after a reload | | | | |
| TC-53 | History | Stop the app, start it again, and open History | The saved runs are still there | | | | |
| TC-54 | History | Open the pop-up at phone width (390 px) | It fills the screen, and nothing runs off the side | | | | |

## When something is not running

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-55 | Any page | Stop the app. Start only the website with `npm run dev:frontend` | The top bar says "Model offline" | | | | |
| TC-56 | Model | With only the website running, open the page | A warning says "Showing demo data, not model output." | | | | |
| TC-57 | What-If | With only the website running, open the page | "No forecast to show." and a message to start the backend. No maps | | | | |
| TC-58 | History | With only the website running, open the page | "Saved runs cannot be shown." and a **Try again** button | | | | |
| TC-59 | History | Stop the app. Run `$env:DATABASE_URL="sqlite:///Z:/none/x.db"`, then `npm run dev`, and open History. Afterwards, stop the app and run `Remove-Item Env:DATABASE_URL` | A message says the database is not available. What-If still works | | | | |

## Sharing and starting

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-60 | Start Demo.bat | Stop the app, then double-click `Start Demo.bat` | Chrome opens the site full-screen, and the top bar says "Model active" | | | | |
| TC-61 | Stop Demo.bat | Double-click `Stop Demo.bat`, then reload the site | The site no longer opens | | | | |
| TC-62 | Sharing | Run `npm run dev:share`. Open the printed address on a phone on the same Wi-Fi | The site opens on the phone, and What-If works | | | | |
| TC-63 | Sharing | Run `npm run dev`. Open the same address on the phone | The site does not open | | | | |
