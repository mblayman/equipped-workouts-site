# Red Artwork

Use approved AI-generated raster artwork for Red. The character supports the app's
presentation; there is no character biography or mascot-led navigation.

## Masters

- `Red Masked Hero in Athletic Shorts.png`: approved character reference.
- `Red Masked Hero with Kettlebell.png`: current front-rack pose for the website.
- `Red Masked Hero Carrying Sandbag.png`: action artwork for the equipment section.

Keep the supplied masters unchanged. New poses should use the approved character
as an image reference, preserving its mask, eyes, anatomy, clothing, palette,
and rendering style. Keep the shorts and bare arms, with no arm bands or sleeves.
The user chooses which variants are approved and when work is committed.

## Website Export

From the website repository:

```sh
mise run prepare-art
```

This uses ImageMagick to export the full kettlebell figure as `docs/assets/red-hero.webp`
and export the full-body sandbag carry as `docs/assets/red-sandbag.webp`. Both
preserve source transparency. It does not generate images, alter anatomy, or call
an image API. The source PNGs stay outside the published `docs/` directory.

With `mise run serve` running, use `mise run verify` and `mise run verify-browser`
to check the website. Layout checks protect the app preview and the visible bell,
grip, and face; they do not certify anatomical or artistic quality.
