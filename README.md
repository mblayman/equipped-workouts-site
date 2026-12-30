# Equipped Workouts

Minimal static website for Equipped Workouts. No build step or JavaScript.

Initial public URL: https://mblayman.github.io/equipped-workouts-site/.
The custom domain, equippedworkouts.com, will be connected later.

Only `docs/` is published. Repository files such as this README stay outside the
site. Future pages can use `docs/some-page/index.html` for `/some-page/` URLs;
`docs` itself is not part of the public URL.

## Local preview

```sh
python3 -m http.server 8000 --directory docs
```

Open http://localhost:8000/.

## Verification

```sh
mise run verify
```

The Python standard-library tests in `scripts/verify.py` start a temporary local
server and check the homepage, absence of a premature custom-domain mapping,
`.nojekyll`, and exclusion of repository files from the site. No additional
packages are required. These are local checks, not verification of deployed DNS
or HTTPS.

## Publishing

In GitHub Pages settings, select **Deploy from a branch**, branch **main**,
folder **/docs**. Leave the custom domain unset while using the initial URL;
adding it would redirect visitors before the domain's DNS is ready.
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

When ready, set equippedworkouts.com as the custom domain in GitHub Pages before
pointing DNS at it. GitHub creates `docs/CNAME` for branch publishing; update the
domain verification test at that point. Once GitHub issues the TLS certificate,
enable Enforce HTTPS. GitHub Pages redirects `www` to the apex domain.
