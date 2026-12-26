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
| TC-01 | Any page | Start the app with `npm run dev`. Open http://localhost:5173 and wait about 20 seconds | The top bar says "Model active" | Top bar says "Model active" | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-02 | Any page | Click each menu item: Overview, Model, Comparisons, What-If, History | Each page opens, and its menu item is highlighted | All 5 pages opened and were highlighted | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-03 | Any page | Press Ctrl+K, type `saved`, and click the result | The History page opens | Opened History. Display bug: the result is a narrow grey box with hard-to-read text | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-04 | Any page | Press **Tour**, then **Next** until the end | 16 steps, moving between pages by themselves. The last button says "Finish". (15 steps when tested on 26 Dec 2026. The History step was added after that) | 15 steps, last button "Finish". What-If is mentioned but not opened, and History is not in the tour | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-05 | Any page | Start the tour, then press Esc | The tour closes | Tour closed | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-06 | Any page | Make the window about 390 px wide (F12, then the phone icon), and open the menu button | Nothing runs off the side, and all five pages are in the menu | No page runs off the side, and all 5 pages are in the menu. Display bug: the menu is see-through, so page text shows behind it. Tested in a 378 px frame inside the page | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## Overview

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-07 | Overview | Open the page with the internet on | Four tiles show temperature, wind, air quality and PM2.5. The globe loads | Four tiles had readings, and the globe loaded | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-08 | Overview | Drag the globe, and scroll over it | It turns and zooms | Dragging turned the globe, and scrolling zoomed in | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-09 | Overview | Press **Wind**, **Temperature**, then **Precipitation** | The title, colours and scale below the globe change each time | Titles and scales changed: 5 to 45+ °C, 0 to 12+ mm, 0 to 14+ m/s | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-10 | Overview | Press **India**, then **Karnataka**, then **Karnataka** again | The globe flies in twice, then the Model page opens | Flew to India, then Karnataka, then opened the Model page | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-11 | Overview | Hover over a city dot | That city's readings appear | Bhopal: 25.3 °C, humidity 47%, wind, PM2.5 and AQI 151 | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-12 | Overview | In the city table, press **By temp**, then **By AQI** | The order of the cities changes | By temp: Kochi first (32.5 °C). By AQI: Patna first (249). Both ran from highest to lowest | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-13 | Overview | Press **Show all 20 cities**, then **Show fewer** | All 20 cities show, then the shorter list returns | 20 cities, then 10 | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-14 | Overview | In a new Incognito window, press F12, open Network, block `*open-meteo.com*`, then reload the page | An "Offline" note gives the date of the saved readings, and the city table says "Saved reading", not "observed now" | "Offline" note gave 25 Sept, 09:15 pm. Table says "Saved reading". Tested by blocking Open-Meteo and clearing the saved copy in the page, not in Incognito | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## Model

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-15 | Model: Forecast ahead | Open the page and press **Forecast ahead** | A map and a city chart for the next 14 days | Map and chart shown for 27 Dec 2026 to 9 Jan 2027 | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-16 | Model: Forecast ahead | Press each outlook: Next 14 days, Monsoon Surge, North Karnataka Heatwave, Post-Monsoon Showers | The forecast dates and the map change each time | Start dates 1 Jul, 10 May and 15 Oct 2027, and 27 Dec 2026. All four maps were different | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-17 | Model: Forecast ahead | Press **Rainfall**, **Max Temp**, then **Min Temp** | The map, scale and chart change to that variable | Map changed to Rainfall, Tmax and Tmin | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-18 | Model: Forecast ahead | Press **11-Year Normal**, then **State Anomaly** | The map shows the 2010–2020 average, then the forecast minus that average | Showed "11-Year Normal (2010–2020)", then "Projected Climate Anomaly" | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-19 | Model: Forecast ahead | Click an empty part of the page. Press Space, then Space again, then the left and right arrow keys | The days play, then pause. The arrows move one day at a time | Played to day 5 and paused. Right arrow: day 6. Left arrow: day 5 | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-20 | Model: Forecast ahead | Press **3D**, then **2D** | The map changes to 3D terrain and back | 3D terrain appeared, then the flat map came back | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-21 | Model: Forecast ahead | Click a city dot on the map | The chart changes to that city | Chart changed to Mangaluru | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-22 | Model: Replay & verify | Press **Replay & verify** | The start date is 4 May 2024, and a forecast loads | 4 May 2024 loaded. Max temp error 0.23 °C, against 2.45 °C for climatology | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-23 | Model: Replay & verify | Press **Actual Recorded**, then **Forecast Error** | The map shows the IMD readings, then the difference from the forecast | Showed "Actual Recorded Climate", then "Absolute Forecast Error" | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-24 | Model: Replay & verify | Press the "July 2023 Western Ghats deluge" card | The start date changes to 24 Jul 2023, and rainfall is shown | Start date 24 Jul 2023, with rainfall shown | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-25 | Model: Replay & verify | Open the date picker and go to December 2025 | 18 Dec 2025 can be chosen. 19 Dec 2025 and later cannot | 18 Dec 2025 can be chosen. 19 and 31 Dec cannot | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## Comparisons

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-26 | Comparisons | Open the page | A table of four models. ConvLSTM2D shows MAE of 4.39 for rainfall, 1.25 for Tmax and 0.93 for Tmin | Four models. ConvLSTM2D: 4.39 mm, 1.25 °C, 0.93 °C | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-27 | Comparisons | Look at the "best" tags in the table | One per column, on the lowest MAE or the highest R² | One tag per column, on the lowest MAE or highest R² | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-28 | Comparisons | Press each of the three variable buttons | The lead-day chart and the city chart change | Both charts changed each time | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-29 | Comparisons | Read "Reading the results" | It says openly that rainfall is the open problem | It says "Rainfall is the open problem" | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## What-If

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-30 | What-If | Open the page | The start date is today, both sliders are at 0, and all average changes are 0.00 | 26 Dec 2026, both sliders at 0, all averages 0.00 | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-31 | What-If | Press **Try a monsoon example** | 1 Jul 2024 and −20%. Average changes: −0.55 mm rainfall, −0.04 °C max temp, −0.01 °C min temp | 1 Jul 2024 and −20%. −0.55 mm, −0.04 °C, −0.01 °C | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-32 | What-If | Click the rainfall slider, then press the right arrow key | It moves by 1% | Moved from −20% to −19% | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-33 | What-If | Drag both sliders to each end | Rainfall stops at −30% and +30%. Temperature stops at −3 °C and +3 °C | Rainfall stopped at −30% and +30%. Temperature stopped at −3 and +3 °C | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-34 | What-If | Move a slider, but do not press Run | A message says to press **Run**, and **Save run** is disabled | Message shown, and **Save run** was disabled | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-35 | What-If | Choose 1 Jul 2024, set rainfall to 0% and temperature to +3 °C, and press **Run** | A note says some input values were capped. Max temp changes by about +2.98 °C | Capping note shown. Max temp +2.98 °C | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-36 | What-If | Choose 24 Dec 2026, set both sliders to 0, and press **Run** | A "Future date" note says the input days are 24 Nov 2025 to 23 Dec 2025 | Input days 24 Nov 2025 to 23 Dec 2025 | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-37 | What-If | Choose 24 Dec 2026, set rainfall to −20%, and press **Run** | A note explains why the rainfall maps look the same | Note says almost no rain is forecast on this day, so a percentage change does almost nothing | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-38 | What-If | Open the date picker and go one year ahead | Today's date next year can be chosen. The day after cannot | 26 Dec 2027 can be chosen. 27 Dec 2027 cannot | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-39 | What-If | Choose another variable, day and city | The three maps and the chart change to match | Maps and chart changed to match | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-40 | What-If | Press **Reset** | Today's date, and both sliders at 0 | 26 Dec 2026, both sliders at 0 | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-41 | What-If | Press **Try a monsoon example**, type a name, and press **Save run** | "Saved as …" with a link to History. **Save run** is then disabled | "Saved as Test run A" with a link to History. **Save run** was then disabled | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-42 | What-If | Move a slider, press **Run**, and save without a name | "Saved without a name." | "Saved without a name." | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## History

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-43 | History | Open the page after saving two runs | The newest is first. A run without a name says "No name" | "No name" first, then Test run A, then the older runs | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-44 | History | Compare the saved time with the clock | It is Indian time | Showed 12:40 pm, and the clock said 12:40 pm | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-45 | History | Save a run called `'; DROP TABLE what_if_runs; --`, then open History | The name shows as plain text, and all other runs are still there | Name shown as plain text, and all 5 runs still listed | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-46 | History | Press **View** on a run | A pop-up shows the saved details at once. The maps appear after a short wait | Details at once with a loading message. Maps after about 0.8 s | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-47 | History | In the pop-up, change the variable, day and city | The maps and chart change | Maps and chart changed | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-48 | History | Close the pop-up with the X, Esc, **Close**, and a click outside, opening it again each time | It closes every time | Closed all four ways | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-49 | History | Open the pop-up and press Tab many times | The highlight stays inside the pop-up | 45 focus moves, and none left the pop-up | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-50 | History | Open the pop-up and press **Edit in What-If** | What-If opens with the saved date and sliders, and runs them | Opened with 16 Apr 2027, +30% and +1 °C. Same averages as the saved run | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-51 | History | On a run you made for this test, press **Delete**, then **Cancel** | The run is still there | Still there | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-52 | History | On a run you made for this test, press **Delete**, then **Yes, delete** | Only that run disappears, and it is still gone after a reload | Only that run disappeared, and it was still gone after a reload | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-53 | History | Stop the app, start it again, and open History | The saved runs are still there | Stopped and started the app with VS Code. Both saved runs were still there with the same values. The page was opened while the model was loading, so it needed **Try again** once | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-54 | History | Open the pop-up at phone width (390 px) | It fills the screen, and nothing runs off the side | Filled the 390 px screen, and nothing ran off the side. Tested in a 390 px frame inside the page | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## When something is not running

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-55 | Any page | Stop the app. Start only the website with `npm run dev:frontend` | The top bar says "Model offline" | The top bar said "Model offline" | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-56 | Model | With only the website running, open the page | A warning says "Showing demo data, not model output." | "Showing demo data, not model output." shown, with a "Demo data" label | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-57 | What-If | With only the website running, open the page | "No forecast to show." and a message to start the backend. No maps | "No forecast to show." and a message to start the backend. No maps | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-58 | History | With only the website running, open the page | "Saved runs cannot be shown." and a **Try again** button | "Saved runs cannot be shown." and a **Try again** button | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-59 | History | Stop the app. Run `$env:DATABASE_URL="sqlite:///Z:/none/x.db"`, then `npm run dev`, and open History. Afterwards, stop the app and run `Remove-Item Env:DATABASE_URL` | A message says the database is not available. What-If still works | "Saved runs cannot be shown. The database is not available, so saved runs cannot be used. Forecasts still work." What-If ran the monsoon example and gave −0.55 mm/day | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## Sharing and starting

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-60 | Start Demo.bat | Stop the app, then double-click `Start Demo.bat` | Chrome opens the site full-screen, and the top bar says "Model active" | Chrome opened the site and the top bar said "Model active", but the window was not full-screen. Chrome was already open before the test | Fail | Claude, observed by Abhay | 26 Dec 2026 |
| TC-61 | Stop Demo.bat | Double-click `Stop Demo.bat`, then reload the site | The site no longer opens | The site and the backend both stopped, and the site no longer opened. The two small command windows stayed open, empty | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-62 | Sharing | Run `npm run dev:share`. Open the printed address on a phone on the same Wi-Fi | The site opens on the phone, and What-If works | The site opened on the phone, and What-If worked | Pass | Abhay | 26 Dec 2026 |
| TC-63 | Sharing | Run `npm run dev`. Open the same address on the phone | The site does not open | The site did not open on the phone | Pass | Abhay | 26 Dec 2026 |

## Extra checks

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-64 | Any page | Open an address that does not exist, such as `/nonsense` | A clear "page not found" message | Blank page with only the menu | Fail | Claude, observed by Abhay | 26 Dec 2026 |
| TC-65 | What-If | Double-click **Save run** | Only one run is saved | One run was saved | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-66 | What-If | Press **Run**, then move a slider while the model is running | The results match the inputs that were run, and the page asks for a new run | Results were for the run inputs, and the page said to press **Run** again | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-67 | History | Save a very long name that contains HTML | Cut to 80 characters, shown as plain text, and the page does not run off the side | As expected | Pass | Claude, observed by Abhay | 26 Dec 2026 |

## Retests after the fixes of 26 December 2026

| ID | Page | Steps | Expected result | Actual result | Pass/Fail | Tester | Date |
|---|---|---|---|---|---|---|---|
| TC-68 | Any page (retest of TC-64) | Open an address that does not exist, such as `/nonsense`. Then press **Go to Overview** | "Page not found" with the address. The button opens Overview | "Page not found" shown, with the address /nonsense. The button opened Overview | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-69 | Any page (retest of TC-03) | Press Ctrl+K, type `saved`, and look at the result. Then click it | The result fills the width of the list, with no grey box or raised border, and is easy to read. History opens | The result was 598 px wide, the same as the list, with no grey box or border. It opened History | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-70 | Any page (retest of TC-06) | Make the window about 390 px wide, and open the menu button | The menu background is solid, and no page text shows through it | The menu background was solid, and no page text showed through. Tested in a 386 px frame inside the page | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-71 | Any page (retest of TC-04) | Press **Tour**, then **Next** until the end | 16 steps. Step 14 opens What-If and step 15 opens History. The last button says "Finish" | 16 steps. Step 14 opened What-If, step 15 opened History, and the last button said "Finish" | Pass | Claude, observed by Abhay | 26 Dec 2026 |
| TC-72 | Start Demo.bat (retest of TC-60) | Stop the app and leave Chrome open. Double-click `Start Demo.bat`, then press F11 twice | The site opens full-screen, and the top bar says "Model active". F11 changes to a window, then back to full screen. Your own Chrome tabs stay open | Opened full-screen with "Model active" while Chrome was already open. F11 changed to a window and back. It also opened full-screen on a second start, with the old demo window still open | Pass | Claude, and Abhay (F11) | 26 Dec 2026 |
| TC-73 | Stop Demo.bat (retest of TC-61) | After TC-72, double-click `Stop Demo.bat` | The "HavaMana API" and "HavaMana site" windows close, and no other window closes. The site no longer opens after a reload | Both command windows closed, and the Chrome, VS Code and File Explorer windows stayed open. The site no longer opened | Pass | Claude, observed by Abhay | 26 Dec 2026 |
