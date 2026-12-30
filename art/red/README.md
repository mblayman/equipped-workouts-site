# Red Character Resources

Source resources for the first Blender character proof. Nothing in this directory
is part of the published website; Pages serves only `docs/`. Downloaded archives
and extracted assets live in ignored `resources/` rather than Git.

## Direction

- Start with the supplied humanoid mesh, not a body assembled from primitives.
- Use a bald, anonymous head, angular white eyes, red skin, and a sturdy athletic
  build. Keep charcoal shorts, with bare arms and no sleeves, bands, or wrist wraps.
- Red supports the app's presentation. No character biography, Meet Red section,
  or mascot-led navigation.
- First approve one standing pose with a kettlebell and two cel-shading treatments.
  Posing libraries and videos come later.

## Downloads

### MPFB 2.0.18

Archive: `resources/add-on-mpfb-v2.0.18.zip`.

The extension includes the MakeHuman base mesh, body-shape targets, rigging data,
and skinning tools. A separate MakeHuman application is not required.

- [Official extension page](https://extensions.blender.org/add-ons/mpfb/)
- [Versioned download](https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip)
- [Source release](https://github.com/makehumancommunity/mpfb2/releases/tag/v2.0.18)
- Declared minimum Blender version: 4.2.0. The isolated proof workflow runs with
  Blender 5.3.0, including mesh generation, rigging, asset fitting, and EEVEE renders.
- Extension code: GPL-3.0-or-later. Bundled meshes, targets, rigs, and other output
  assets: CC0, separately documented in `resources/licenses/MPFB-LICENSE.md` and
  its companion asset and code license files.

The ZIP's SHA-256 matches the digest published by Blender Extensions. Keep the
ZIP intact for Blender's Install from Disk option; do not install the GitHub
source archive in its place.

### Shorts

Archive: `resources/pants01_cc0.zip`, from the official
[pants01 pack](https://static.makehumancommunity.org/assets/assetpacks/pants01.html).

Download URL: https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip

The selected `cortu_jeans_shorts` asset is also extracted under
`resources/clothes/cortu_jeans_shorts/`. Its mesh, fit definition, material,
thumbnail, and texture maps are retained. The fit definition explicitly credits
Cortu Johnstone and releases this asset under CC0.

This is a starting clothing mesh, not final sportswear. Fit it to the body and
replace the denim material with a plain charcoal material for the proof.

### Eyes

The small low-poly eye mesh, fit definition, and referenced material/texture are
under `resources/eyes/`. These avoid downloading the large system-assets pack.
Use a white stylized material rather than the supplied brown iris for Red.

Source: [MakeHuman](https://github.com/makehumancommunity/makehuman), pinned to
commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`, under
`makehuman/data/eyes/low-poly/` and `makehuman/data/eyes/materials/`.
The asset headers and `resources/licenses/MakeHuman-LICENSE.md` document CC0.

## Verification

From the website repository:

```sh
mise run verify-art-resources
```

This checks the downloaded files and extracted shorts against `SHA256SUMS`.
The non-extension checksums record the downloaded bytes, not independently
published signatures. Both ZIP archives also passed their internal CRC checks.
This does not install the extension or validate a finished character.

## Blender Proof

```sh
mise run proof-red
mise run serve-red-proof
```

The comparison is at http://localhost:8002/. The build script uses the supplied
19,158-vertex human, fits the downloaded shorts and eyes, and adds a 137-bone rig.
It checks actual mesh deformation, renders hard cel and softer shading, then
reopens the saved file without MPFB to check that its rig, materials, and hand
attachment persist. `mise run proof-red -- --check-only` skips rendering.

Generated files under ignored `output/`:

- `red-proof.blend`: editable mesh, rig, camera, lighting, prop, and both materials.
- `red-graphic.png` and `red-soft.png`: transparent-background renders.
- `index.html`: comparison page.
- `validation.json`: geometry, skinning, render timing, and standalone-reopen results.

The launcher creates fresh, project-local Blender profiles and extension
repositories under `tmp/blender-proof/`. It does not install MPFB into personal
preferences, search for a MakeHuman installation, or enable network access.
Re-running the proof regenerates `output/`; it is not the place for manual edits.

This is a technical base-mesh proof, not an approved character. The head remains
too human for the intended anonymous look; musculature, clothing silhouette,
stance, and grip need art-direction work. No exercise-technique animation or
website integration is included.
