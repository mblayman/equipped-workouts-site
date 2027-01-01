# Equipped Workouts

Static brochure website for Equipped Workouts. No build step or frontend JavaScript.

Public URL: https://equippedworkouts.com/.

Only `docs/` is published. Repository files such as this README stay outside the
site. Future pages can use `docs/some-page/index.html` for `/some-page/` URLs;
`docs` itself is not part of the public URL.

## Local preview

```sh
mise run serve
```

Open http://localhost:8000/.
Edits are visible on refresh. This does not publish anything to GitHub Pages.

## Verification

```sh
mise run verify
```

The Python standard-library tests in `scripts/verify.py` start a temporary local
server and check the homepage, internal links, local assets, approved artwork, custom domain,
`.nojekyll`, and exclusion of repository files. No additional packages are required.

With the local preview running, `mise run verify-browser` checks desktop and mobile
layouts, loaded assets, FAQ controls, and section navigation. It requires Node.js
22+ and Chromium, uses no npm packages, and writes screenshots to ignored `tmp/`.
These checks do not verify deployed DNS or HTTPS.

## Privacy draft

The homepage footer links to `/privacy/`, served from `docs/privacy/index.html`.
The publisher name is Layman Works, and the public privacy address is
`contact@equippedworkouts.com`. It remains a draft pending final-release
verification and is marked `noindex` until finalized. The current draft is approved
for now. Before app publication, review it against the release build, remove the
"Draft for Review" banner and remaining draft wording, remove `noindex`, update
the policy date and draft-specific test assertions, and verify the published page.
The source audit, evidence, and publication checks are recorded in
[PRIVACY_AUDIT.md](PRIVACY_AUDIT.md),
which is not published with the site. No Android app behavior was changed.

## Publishing

In GitHub Pages settings, select **Deploy from a branch**, branch **main**,
folder **/docs**, with **equippedworkouts.com** as the custom domain.
`docs/.nojekyll` disables Jekyll processing. GitHub handles deployment when
changes are pushed to `main`; no custom workflow is needed.

## DNS

In Cloudflare, configure these records with **DNS only** proxy status and
automatic TTL:

| Type | Name | Content |
| --- | --- | --- |
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| CNAME | www | mblayman.github.io |

Keep `docs/CNAME` set to equippedworkouts.com. Enable Enforce HTTPS in GitHub
Pages once its certificate is ready. GitHub Pages redirects `www` to the apex domain.

## Assets

The kettlebell mark uses the app's original artwork. The display typeface is
Barlow Condensed, self-hosted under the SIL Open Font License in
`docs/assets/fonts/OFL.txt`. The routine preview uses illustrative sample data,
not personal workout records. All page assets are self-hosted; there are no
analytics or third-party embeds.

The current pose master is `art/red/Red Masked Hero with Kettlebell.png`.
`mise run prepare-art` uses ImageMagick to export the full figure, preserve
the source transparency and white eyes, and export `docs/assets/red-hero.webp`.
The equipment section uses `art/red/Red Masked Hero Carrying Sandbag.png`, exported
as the full-body `docs/assets/red-sandbag.webp`. All source masters remain unchanged.
No image-generation API, key, or paid calls are involved in preparing the web asset.

The app preview leads the hero, with the character behind it. There is no mascot
biography, character navigation, or character dialogue. The kettlebell pose is
user-provided AI artwork, not a generated edit by the website tools. Character
references and the image workflow are documented in `art/red/README.md`.
