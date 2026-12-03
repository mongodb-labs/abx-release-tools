# Contributing

This repository is ABX-owned. Read this page before you change an action or
the readiness check.

## Provenance

The GitHub Actions were extracted from
[mongodb-labs/drivers-github-tools](https://github.com/mongodb-labs/drivers-github-tools)
at commit `99b1cbd729bc83bf7fc74e1b2a97fffad3d65d7b`, then hardened. Each file
carries a provenance comment listing what diverges and why.

One action is not extracted: `python/generate-sbom`. Upstream has no such
action, because upstream leaves making the input SBOM to the caller. Its
file says so.

Action names and outputs are unchanged. Two behaviours changed deliberately:
`filenames` accepts a newline-separated list, and a pattern that matches
nothing fails the step (see [the signing docs](docs/signing.rst)). Nothing
changed silently: the rule stays that semantics track upstream so fixes
cherry-pick, and where this repo leaves upstream it says so in the file and
here.

Upstream, these same actions run in production in pymongo's release
workflow
([release-python.yml](https://github.com/mongodb/mongo-python-driver/blob/main/.github/workflows/release-python.yml)),
which pins the same commit the actions were extracted from: `setup` and
`gpg-sign` in the post-publish chain, `authorized-pub` and `sbom` through
`full-report`, and `upload-s3-assets` in post-publish. The hardening tracked
in [DRIVERS-3755](https://jira.mongodb.org/browse/DRIVERS-3755) means the
bytes this repo ships are ahead of upstream.

## Non-goals

- The drivers-github-tools release pipeline around `python/post-publish`
  (`full-report`, `bump-version`, `tag-version`, `compliance-report`) is not
  extracted. ABX repos do not use the S3 release pipeline those actions
  assume.
- `git-sign` is not shipped. No ABX repo signs release tags in CI. A person
  signs the tag with SSH and pushes it, which triggers the release workflow.
- ABX repos never use drivers-github-tools directly. When a repo needs one of
  those actions, extract it from drivers-github-tools into this repo first,
  then use it from here.

## Tests

`pytest` (`pip install -r tests/requirements.txt`). `.github/workflows/test.yml`
runs it, and `pre-commit --hook-stage manual`, on every push and pull request.

Nearly all of the logic here lives in the `run:` bodies of composite actions,
which neither existing check opened: the pre-commit shellcheck hook matches
`.sh` files, and a `run:` body is not one. So the suite parses each
`action.yml` and tests those bodies directly.

The static tests assert that no `${{ }}` survives into a `run:` body, that
every expression names a declared input, that every script sets
`-euo pipefail` and declares `shell: bash`, and that each body passes
shellcheck at its default severity. The behavioural tests run the extracted
bodies against a fixture directory with `docker`, `gh` and `aws` stubbed on
`PATH`.

The fixture artifact is named `my package.tar.gz`. Every file-list defect
tracked in [DRIVERS-3755](https://jira.mongodb.org/browse/DRIVERS-3755)
turned on a name containing a space, including two introduced while fixing
the first one.

The suite pulls no container and makes no AWS call, so `gpgloader`,
`--local-user`, the silkbomb invocations and the secret load are not exercised
by it. A real release is still the first test of those.

## Maintenance rules

- This repo is ABX-owned. ABX re-pins action SHAs, fixes lint findings, and
  adapts when DevProd changes SilkBomb or Garasign interfaces.
- Generic fixes go upstream to drivers-github-tools too, so drift stays
  visible instead of silent.
- Run `pre-commit run --all-files` before committing, and `pytest`.
