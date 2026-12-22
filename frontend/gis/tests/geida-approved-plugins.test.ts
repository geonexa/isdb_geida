import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";

import { parseDeploymentPolicy } from "../apps/web/src/lib/deployment-policy";
import { computePluginBundleHash } from "../apps/web/src/lib/plugin-integrity";
import { evaluatePlugin } from "../apps/web/src/lib/plugin-policy";

const PUBLIC = new URL("../apps/web/public/", import.meta.url);
const read = (path: string) => readFileSync(new URL(path, PUBLIC), "utf8");
const deployment = JSON.parse(read("deployment.json"));
const { plugins } = JSON.parse(read("approved-plugins/registry.json"));

describe("GEIDA's approved plugins", () => {
  it("lists exactly the plugins the deployment allows, and no other source", () => {
    assert.deepEqual(plugins.map((p: { id: string }) => p.id).sort(), [...deployment.plugins.allowed].sort());
    const policy = parseDeploymentPolicy(read("deployment.json"));
    assert.equal(policy?.plugins?.sideload, false);
    assert.equal(evaluatePlugin("plot-sampling", "registry", policy).allowed, true);
    assert.equal(evaluatePlugin("copernicus-ems", "registry", policy).allowed, false);
    assert.equal(evaluatePlugin("plot-sampling", "zip", policy).allowed, false);
    assert.equal(evaluatePlugin("plot-sampling", "manifest-url", policy).allowed, false);
  });

  it("serves the reviewed code of each", async () => {
    for (const p of plugins) {
      const folder = `approved-plugins/${p.id}/`;
      const manifest = JSON.parse(read(`${folder}plugin.json`));
      assert.deepEqual([manifest.id, manifest.version], [p.id, p.version]);
      assert.equal(p.manifestUrl, `${p.id}/plugin.json`);
      const hash = await computePluginBundleHash({
        entrySource: read(folder + manifest.entry),
        styleSource: read(folder + manifest.style),
      } as Parameters<typeof computePluginBundleHash>[0]);
      assert.equal(hash, p.bundleSha256, p.id);
      assert.match(read(`${folder}${p.version}/LICENSE`), /MIT/);
    }
  });
});
