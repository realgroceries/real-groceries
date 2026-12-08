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
| Amber Oaks pickups (Taylor, Pflugerville, Domain) | No street addresses on the ranch's page |
| Craft/market days (Round Rock, Cedar Park, Kyle, Wimberley) | Mostly crafts, not food |
| Always Fun Markets (Cedar Park Sat, Georgetown Sun) | Set dates only, none left in 2026; mostly crafts |
| WilCo Farmers Market, Georgetown square (Thu) | do512 lists it; WilCo's own site says Thursday is closed |
| Lago Vista Farmers Market | Sources disagree (Fri vs Sun); own site gives no schedule |
| Savory Farmers Market (traveling, HOA amenity centers) | No public schedule; many are residents-only |
| Isle Acre Farms, Leander (Wed farm stand) | Its site's security certificate is broken; couldn't read it |
| Market at Indian Mound Ranch / The Market LHTX, Liberty Hill | Seasonal (spring to fall) |
| New Braunfels, Kerrville, Florence | Outside the Austin area |
