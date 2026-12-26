# Release apps

Release the backend and site first; old app versions must keep working against them. The project's release guide wins.

"Ship it" stops at testers. "Submit it" sends the build they have to the stores: run `ship.py --submit` when `ship.toml` has a store step, then App Review below.

## iPhone, iPad, Apple TV

- **Ship it:** upload with the project's script and wait until the build reads `VALID` in TestFlight.
- **Submit it:** submit that same build for App Review. Fill in What's New from the changelog, attach current screenshots, and set the version to release automatically after approval, to everyone, with no phased release. Submit once. If the answer is unclear, read `asc review status --app <id>` instead of submitting again.

The `asc-*` skills cover signing, metadata and rejections. Lumen also has Projector on tvOS and iPad.

## Android

- **Ship it:** upload to the internal testing track with status `completed`.
- **Submit it:** promote that same bundle to production with status `completed`. Google refuses a second build with the same version code. Confirm the version code that production serves; Google can take hours, so check later with `--resume` and do not upload again.

## Release notes and screenshots

Write notes from what changed since the last public version: what people can do now, in plain words, no version talk. App Store What's New and Google Play (500 characters) come from the project's changelog file. Retake a store or site picture only when the screen in it changed, with the project's own capture script. `release-skills` covers sizes and uploads.

## Mac

`mac = "<Product>"` in `ship.toml` signs, notarizes, publishes and checks the download, using the channels in `scripts/ship_mac.py`. It proves that the public file is byte-for-byte the signed one and that the update feed points at it.

- Raise the version before landing. Cesura also needs its new site link; keep its earlier pins and downloads.
- Spiral: after it goes live, run `node scripts/update-release-docs.mjs --version <version>`, then update the cask in `~/src/homebrew-spiral` from the verified digest and `ci ship` there. Windows is on hold.
- Packaging edits build counters and update feeds in its own copy. Ship names those files; land them.

## Waive

Before releasing, the Studio checkout must be clean at the landed SHA. The TestFlight verifier uses its existing `.venv-asc/bin/python` from the isolated release checkout. If missing, use the project's ASC setup before retrying verification.

A production row does not cover Play internal. When the plan flags it, check `python3 scripts/native_release.py play-internal <sha>` from Studio. If no matching receipt exists, establish whether that version code reached Play. Only for a confirmed new upload, run `python3 scripts/native_release.py upload-internal <sha>` there and verify the receipt. Never rebuild to promote a tested bundle. If the configured production command rebuilds it, promote the tested version directly through Play instead.
