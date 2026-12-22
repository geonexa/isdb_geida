# Telecoms, water and pipelines

**Question:** Which telecom towers, water works and pipelines are in or near the area?

## Method

1. Telecom towers, masts and exchanges, water works, water towers, covered reservoirs, pumping stations, wastewater
   plants and pipelines are read from OpenStreetMap for the area and around it. The tables and maps show those inside
   the area and within the distance you choose; **The nearest of each** looks up to 200 km. You can show one network only.
2. Pipelines are grouped by what they carry: water, sewage and drainage, gas, oil and fuel.
3. Sites are counted, and pipelines measured, inside the area and per administrative unit. For those outside, the
   distance from the edge of the area is given.

## Data

- OpenStreetMap: `man_made` (towers, masts, water and wastewater works, pipelines), `tower:type=communication` and `telecom`.

## Outputs

Number of telecom and water sites, kilometres of pipeline; the nearest of each; tables by type, of every site and
pipeline and per administrative unit; maps of sites and pipelines; CSV.

## Limitations

- Coverage is partial: many telecom towers and most buried pipes and cables aren't in OpenStreetMap. Nothing mapped
  doesn't mean nothing is there: ask the utilities before digging or planning works.
- Towers and masts whose use isn't mapped are left out, as they may be for lighting, observation or defence.
- Mobile coverage isn't shown, only the towers. Wells and taps are in **Area profile** (water points).
- OpenStreetMap is read for one country: networks across a border may be missing.
