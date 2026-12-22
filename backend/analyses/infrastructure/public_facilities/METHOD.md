# Public facilities

**Question:** Which markets, banks, offices, police, post offices and places of worship exist?

## Method

1. Public facilities are read from OpenStreetMap and kept when they are inside the area. They form six groups:
   government offices (town halls, offices); police, fire and courts (also prisons); post, community and social
   (post offices, community centres, social facilities, libraries); markets; banks and money transfer (also cash
   machines and currency exchange); places of worship. You can list all of them or one group.
2. A facility mapped twice, with the same name and type within 250 m (as a point and as a building), counts once.
3. They are counted by type and per administrative unit, listed, and shown on the map by group.

## Data

- OpenStreetMap: `amenity` and `office=government`, as points; areas become a point inside them. The date of the
  OpenStreetMap copy is in the summary.

## Outputs

Number, density per 100 km²; tables by type, per administrative unit and of every facility; map by group; CSV.

## Limitations

- These are the facilities mapped, not all that exist: small offices, markets and money transfer agents are often missing.
- The type is as mappers tagged it; opening status isn't known.
- Schools and health facilities are in **Schools in the area** and **Health facilities in the area**.
