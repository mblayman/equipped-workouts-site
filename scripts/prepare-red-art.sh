#!/usr/bin/env bash
set -euo pipefail

source_image="art/red/Red Masked Hero with Kettlebell.png"

# This source already has alpha. Preserve it and the enclosed white eyes.
magick "$source_image" \
  -crop 650x1500+170+20 +repage \
  -strip -quality 90 docs/assets/red-hero.webp

magick "art/red/Red Masked Hero Carrying Sandbag.png" \
  -crop 700x1500+130+20 +repage \
  -resize 560x1200 \
  -strip -quality 90 docs/assets/red-sandbag.webp

magick identify -format 'Web export: %f (%wx%h, %[channels])\n' \
  docs/assets/red-hero.webp docs/assets/red-sandbag.webp
