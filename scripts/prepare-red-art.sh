#!/usr/bin/env bash
set -euo pipefail

source_image="art/red/Red Masked Hero with Kettlebell.png"

# This source already has alpha. Preserve it and the enclosed white eyes.
magick "$source_image" \
  -crop 650x1060+170+20 +repage \
  -strip -quality 90 docs/assets/red-hero.webp

magick identify -format 'Web export: %f (%wx%h, %[channels])\n' docs/assets/red-hero.webp
