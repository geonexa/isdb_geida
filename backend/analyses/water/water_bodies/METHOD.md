# Rivers and water bodies

**Question:** Which rivers, lakes, reservoirs and ponds are in or near the area, and where are they?

## Method

1. Rivers, streams, canals, drains and ditches (lines) and lakes, reservoirs, basins and ponds (shapes) are read from
   OpenStreetMap for the area and the distance around it that you choose.
2. **Water seen by satellite:** 30 m pixels that were water at least the chosen share of the time (half, by default)
   are joined into shapes. A shape is added as **Seen by satellite only** when OpenStreetMap maps less than half of it.
   Patches under 0.5 ha are left out.
3. Length and size are measured inside the area and per administrative unit. Water mapped twice counts once in the
   total. For water outside the area, the distance to the nearest point of the area is given.
4. Water bodies smaller than the size you set are left out; by default all are listed.

## Data

- OpenStreetMap: `waterway` lines, `natural=water`, `landuse=reservoir` and `landuse=basin` shapes.
- JRC Global Surface Water v1.4, occurrence 1984–2021, from Landsat, 30 m (Pekel et al. 2016).

## Outputs

Length of rivers, number and size of water bodies; lists with name, type, size, distance and coordinates; totals by
type and administrative unit; maps of rivers and of water bodies; CSV.

## Limitations

- OpenStreetMap is less complete in rural areas: small rivers and ponds may be missing, and many have no name. Use
  **Stream network and order** to find where streams run from the terrain.
- The satellite can't tell a lake from a reservoir or a wide river, doesn't see water narrower than about 30 m or
  under plants, and may show water that has dried up or miss reservoirs built recently.
- At the coast, the sea is included as water seen by satellite.
- Near a border, rivers in the neighbouring country may be missing.
- Lengths are of the lines as mapped; a river mapped as two channels counts twice.
