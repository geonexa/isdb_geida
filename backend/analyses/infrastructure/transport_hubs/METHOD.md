# Railways, airports and seaports

**Question:** Which railways, airports and seaports serve the area, and how far are they?

## Method

1. Railways, stations and harbours are read from OpenStreetMap; airports from OurAirports; international seaports from
   the World Bank. The tables and maps show those inside the area and within the distance you choose.
2. Railways are grouped into those in use, metro and tram, sidings and yards, planned or under construction, and not in
   use. The length of railway in the area counts those in use only, without sidings.
3. **The nearest of each** gives the distance from the edge of the area, and the direction. Railways and stations are
   looked for up to 200 km away; airports and seaports at any distance, also in other countries.
4. A harbour within 5 km of a listed seaport is taken for that seaport. A station mapped several times (as a point, a
   building or a platform within 300 m) counts once.
5. The railway length in the area is proposed as evidence for CRI 2.3 (role: verify), for a reviewer to accept or reject.

## Data

- OpenStreetMap: `railway` lines and stations, `harbour`, `landuse=harbour` and `industrial=port`.
- OurAirports (public domain): airports in use by size, with scheduled flights and IATA code. Heliports are left out.
- World Bank, Global International Ports (CC BY 4.0): 856 seaports.

## Outputs

Kilometres of railway; distance to the nearest railway, station, airport with scheduled flights and seaport; tables of
railways, hubs and per administrative unit; maps of railways and of hubs; CSV.

## Limitations

- Distances are straight lines, not travel distances.
- A railway tagged as in use may have no trains, and a station may be closed: confirm with the operator.
- A double track counts twice in the length, as each track is mapped.
- OpenStreetMap is read for one country: railways and stations across a border may be missing.
- Lake and river ports come from OpenStreetMap only (shown as harbours).
