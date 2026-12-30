# Market-day map (site/map/)

Pick a day, see which Austin-area farmers markets, farm stands and preorder pickups are open. Live at
`/map/` on the guide page once merged (deploys with the daily run, like the rest of `site/`).

- Data: `site/map/spots.js`. Each spot names its source page and the date we checked it. `tests/test_market_map.py` checks the fields.
- Map: Leaflet 1.9.4 (self-hosted in `site/map/leaflet/`, BSD-2) on OpenStreetMap tiles. No API key, no cost.
  Pins come from OpenStreetMap Nominatim or the US Census geocoder; `approx: true` marks street-level pins.
- Taps: `site/tap.js` counts page views and every `data-tap` element with GoatCounter (free, no cookies).
  Site code: `realgroceries` (dashboard: https://realgroceries.goatcounter.com, John's account).
- Re-check hours every 2 weeks and before holidays (Christmas, New Year).

## Swept Dec 7, 2026 (two passes, 60+ candidates) and left off the map (recheck later)

| Market | Why it's not on the map |
|---|---|
| HOPE Farmers Market | Closed (Time Out lists it as closed) |
| Wimberley Farmers Market (Wed) | Listed as closed on visitwimberley.com |
| Pflugerville Pfarmers Market | Seasonal, May to October |
| Hutto Farmers Market (Wed 3-7) | City calendar shows no upcoming dates |
| WilCo Farmers Market (Thu) | "Closed indefinitely" on its own site |
| SFC Downtown (Republic Square) | Merged into Sunset Valley Dec 5, 2026 |
| Lockhart Farmers & Artisans (Sat 9-2) | Only a 2025 chamber listing found |
| 150 Market, Kyle (Sat) | No hours or address published |
| Tiny Farmers Market (2009 Chicon St) | Dates posted on Instagram only |
| Zilker, Guerrilla Grocers, Chaparral Crossing, Texana Bloom | Directory listings only, no own site found |
| Free Range Farmers Market, San Marcos (Fri/Sat at breweries) | Venue addresses not published |
| Craft/market days (Round Rock, Cedar Park, Kyle, Wimberley) | Mostly crafts, not food |
| Always Fun Markets (Cedar Park Sat, Georgetown Sun) | Set dates only, none left in 2026; mostly crafts |
| WilCo Farmers Market, Georgetown square (Thu) | do512 lists it; WilCo's own site says Thursday is closed |
| Lago Vista Farmers Market | Sources disagree (Fri vs Sun); own site gives no schedule |
| Savory Farmers Market (traveling, HOA amenity centers) | No public schedule; many are residents-only |
| Isle Acre Farms, Leander (Wed farm stand) | Its site's security certificate is broken; couldn't read it |
| Market at Indian Mound Ranch / The Market LHTX, Liberty Hill | Seasonal (spring to fall) |
| New Braunfels, Kerrville, Florence | Outside the Austin area |
| Silos Farmers Market, Hutto (Fri 4-8) | Only 2025 listings found; no 2026 source |
| Hutto Farmers Market (Wed) | City calendar marks it ended, no upcoming dates (rechecked Dec 8) |
| Home Grown Farm & Ranch, Dripping Springs | Store moved twice (2400-B, 2800-B, now 2001 US 290); own site gives no hours |
| UT Farm Stand | A few Wednesdays per semester at Jester; no posted dates |
| Lone Star Farmers Market, Jovie Belterra | Not on Lone Star's own site (only Springdale and Steiner) |
| LBJ Farmers Market, Johnson City (Sat) | Directory listings and 2023 city events only |
| Blanco Market Day (3rd Sat) | Monthly courthouse-square market day, mostly crafts |
| Urban Roots, HausBar, Berkeley Farm, Austin Honey Co, Hillside Farm, In the Garden, Lost Flamingo, Ptarm Farm | Directory "farm stand" listings with no public hours on any own site |
| Pure Pastures ranch store, Canyon Lake | Outside the Austin area; no hours published |

## Sweep 3, Dec 8, 2026: added 10

Farmshare Fresh for Less mobile markets (Del Valle Tue, Montopolis Thu, Camino La Costa Thu, Hornsby Bend 3rd Fri; farmshareaustin.org/mobile-markets), Downtown Marble Falls Farmers Market (Tue 4-7, Burnet County tourism calendar), Smithville Farmers Market (Sun 10-2, Community Impact Apr 2026 + a vendor's own page), Eden East farm stand in Bastrop (Sat 9-1, farm's own page), Headlong Farm store in Elgin (Fri-Sat 10-4, City of Elgin page), Amber Oaks Ranch pickups (Domain 1st Sun noon-1, Pflugerville Tue 5-6; ranch's own page now gives addresses). The weekend post caption now trims the longest day and points to the map when the list passes Instagram's limit.

## Re-check, Dec 30, 2026: things to act on next time

- Local Pastures (both stores): its site did not load on any try, so `checked` stays at Dec 23 and the stores drop out of the Jan 2-3 weekend post.
- Leona pickup: Austin Farmers Market now posts winter hours, Sundays 10-2 (was 9-1). Watch for the switch back in spring; the same hours are in `site/meat/meat.js` and `site/eggs/eggs.js`.
- Lakeline: its own site still says every Saturday, year-round, but Amber Oaks Ranch (a vendor) lists Dec 19 as the last market. Not re-dated until the market settles it.
- Domain: Amber Oaks Ranch lists a move to 2218 Donley Dr, Saturdays 9-1 from Jan 16 and Sundays 12-4 from Jan 17, 2027. The market's own site still shows Sundays at The Domain. Settle this on the Jan 13 pass.
- Amber Oaks patio pickup at Dirdie Birdie ends Jan 3, 2027: remove `amber-domain` on the Jan 6 pass.
- Triangle: organizer's home page still says "2027 Dates TBA". Not re-dated.
- Marble Falls: only the county tourism calendar lists it, no organizer page. Not re-dated.
- Farmer George (farmergeorge.market) opens more markets: Hutto, Lowe's, 201 Ed Schmidt Blvd, Sundays 11-3 from Jan 3, 2027; South Austin last Sundays 11-3 from Jan 31 (location TBA); Shoal Creek, Lowe's, 8000 Shoal Creek Blvd, first Sundays 11-3 from Feb 7; North Austin, Lowe's, 13201 RR 620 N, second Sundays 11-3 from Feb 14. Add each once it is open.
- Silos, Hutto: its own page said "Season closed" on Dec 23, while the Lakeline site lists it as Fridays 4-8 year-round. Left off.
