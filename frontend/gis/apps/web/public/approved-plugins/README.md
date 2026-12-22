# Plugins approved for GEIDA

Settings > Manage Plugins on the Analytics page offers only the plugins in `registry.json`, served from here. A plugin runs
in the page with the user's session, so its code is read before it is added. Uploading a .zip or adding a web address is off
(`plugins` in `../deployment.json`).

To add or update one:

1. Find it on https://plugins.geolibre.app; check that it has a licence and fits our GeoLibre version.
2. Read its code: where it sends requests, what it stores, whether it loads more code. Leave it out if it goes through
   someone's private server.
3. Copy the script (`index.js`), `style.css` and `LICENSE` to `<id>/<version>/`, and `plugin.json` to `<id>/`, with
   `entry` and `style` pointing into the version's folder. The address of `plugin.json` must stay the same between versions.
4. Add it to `registry.json` with the `bundleSha256` of the public registry, and its id to `plugins.allowed` in
   `../deployment.json`. `tests/geida-approved-plugins.test.ts` checks that the files match the hash.

Users get an Update button when the version here changes.

Not approved (read December 2026): Zarr Time Series Viewer and Contour Lines from DEM have no licence; Copernicus EMS sends
its requests through its author's own proxy.
