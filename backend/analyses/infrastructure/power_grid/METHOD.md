# Power grid and power plants

**Question:** Where are the power lines, substations and power plants, and how far is the grid?

## Method

1. Power lines, substations, transformers and power plants are read from OpenStreetMap for the area and around it. The
   tables and maps show those inside the area and within the distance you choose; **The nearest of each** looks up to 200 km.
2. Lines are grouped by their highest mapped voltage. High voltage means 60 kV or more. Lines without a voltage are
   shown apart: main lines (usually transmission) and minor lines (usually local distribution).
3. Power plants come from OpenStreetMap and from the Global Power Plant Database (plants of 1 MW or more). A plant of
   the database is taken for the one in OpenStreetMap when it is within 5 km with the same fuel, or within 30 km with
   the same name; it then only fills in a missing name, fuel or capacity. Small generators and solar panels on roofs aren't listed.
4. **Close to the grid:** the share of the land, and of the settlements mapped in OpenStreetMap, within the chosen
   distance of any mapped line, including lines just outside the area.
5. The length inside the area is proposed as evidence for CRI 1.3 (role: verify), for a reviewer to accept or reject.

## Data

- OpenStreetMap: `power` lines, cables, substations, transformers and plants, and named settlements.
- Global Power Plant Database v1.3 (WRI and others, CC BY 4.0): plants known up to 2021, with fuel and capacity.

## Outputs

Kilometres of line, distance to the nearest line, high-voltage line, substation and plant, land and settlements close
to a line; tables by voltage, of plants, by fuel, of substations and per administrative unit; three maps; CSV.

## Limitations

- High-voltage lines are mapped well in most countries; local distribution lines often aren't, so the grid can be
  closer than it looks. Living close to a line doesn't mean being connected.
- Distances are straight lines, measured from the edge of the area.
- OpenStreetMap is read for one country: lines and substations across a border may be missing.
- Plants opened after 2021 are listed only if OpenStreetMap has them; the capacity isn't always known.
