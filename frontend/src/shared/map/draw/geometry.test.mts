// npm run test:map
import assert from "node:assert/strict";
import { test } from "node:test";

import * as G from "./geometry.ts";

const near = (a: number, b: number, tol: number) => assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);
const rect: G.Shape = { tool: "rectangle", coords: [[34, 2], [34.1, 2.1]] };

test("sizes", () => {
  near(G.lineKm([[0, 0], [1, 0]]), 111.2, 0.1);
  near(G.ringKm2(G.outline(rect)), 123.6, 0.5);
  const circle: G.Shape = { tool: "circle", coords: [[34, 2], [34.1, 2]] };
  near(G.ringKm2(G.outline(circle)), Math.PI * G.lineKm(circle.coords) ** 2, 1);     // 64 sides: 0.2% less
  assert.equal(G.measure([rect, { tool: "polygon", coords: [[0, 0]], open: true }]), "124 km²");
});

test("dragging keeps a rectangle a rectangle and moves a whole circle", () => {
  const r = G.moveHandle(rect, 1, [34.3, 1.9]);                                           // the corner at 34.1, 2
  assert.deepEqual(G.outline(r).map((p) => p.join()).sort(), ["34,1.9", "34,2.1", "34.3,1.9", "34.3,2.1"]);
  const c = G.moveHandle({ tool: "circle", coords: [[10, 10], [11, 10]] }, 0, [20, 5]);
  assert.deepEqual(c.coords, [[20, 5], [21, 5]]);
});

test("points are added on a side and removed down to the smallest shape", () => {
  const tri: G.Shape = { tool: "polygon", coords: [[0, 0], [2, 0], [2, 2]] };
  assert.equal(G.midpoints(tri).length, 3);
  const four = G.insertPoint(tri, 2, [0, 2]);
  assert.deepEqual(four.coords[3], [0, 2]);
  assert.deepEqual(G.removePoint(four, 3)?.coords, tri.coords);
  assert.equal(G.removePoint(tri, 0), null);
  assert.equal(G.midpoints({ tool: "line", coords: tri.coords }).length, 2);
});

test("GeoJSON: closed rings, only finished areas, and back", () => {
  const g = G.toMultiPolygon([rect, { tool: "rectangle", coords: [[0, 0]], open: true }]);
  assert.equal(g?.coordinates.length, 1);
  assert.deepEqual(g?.coordinates[0][0][0], g?.coordinates[0][0][4]);
  assert.equal(G.fromGeometry(g)?.[0].coords.length, 4);
  const holes = { type: "Polygon" as const, coordinates: [[[0, 0], [9, 0], [9, 9], [0, 0]], [[1, 1], [2, 1], [2, 2], [1, 1]]] };
  assert.equal(G.fromGeometry(holes), null);
  assert.equal(G.toMultiPolygon([]), null);
});

test("picking a shape, and a map panned round the world", () => {
  assert.ok(G.contains(rect, [34.05, 2.05]));
  assert.ok(!G.contains(rect, [34.2, 2.05]));
  assert.deepEqual(G.roundLngLat([394.05, 2]), [34.05, 2]);
});
