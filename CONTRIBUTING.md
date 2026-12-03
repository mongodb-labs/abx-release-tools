# Contributing

This repository is ABX-owned. Read this page before you change an action or
the readiness check.

## Hardening

The extracted actions have defects. Two sources found them, kept distinct
because they carry different weight.

**Five came from `mongodb-developer/claude-agent-sdk-mongodb-session-store`**,
the first ABX repo to run Garasign signing in production. It carries local
rewrites of `setup` and `gpg-sign` rather than using the extracted versions,
for exactly these reasons. Each has been met in a real release; they are folded
back here so the next integration needs no copy of its own:

- **`gpg-sign` word-split the file list.** `for filename in ${{ inputs.filenames }}`
  splits on whitespace, so `my package.tar.gz` became `my` and
  `package.tar.gz`, neither of which exists. Nothing was signed for it and the
  step exited 0, leaving a release that looks signed. The list now reaches the
  container NUL-delimited over stdin.
- **`gpg-sign` did not pin the key.** Without `--local-user "$GPG_KEY_ID"`, a
  Garasign account holding more than one key signs with whichever gpg picks,
  and the signature verifies against a key the release notes do not name.
- **Credentials were written to a docker `--env-file` unchecked.** The format
  is line-oriented, so a newline in a password silently truncated it and the
  run failed as a Garasign auth error, which is a misleading place to look.
  Presence
  and newlines are now checked first, under `umask 077`.
- **`setup.sh` reconstructed the secret-name prefix** to strip it, which cannot
  work for an ARN. The secret is now loaded under a blank alias, so keys arrive
  unprefixed, and a comma in the secret id is rejected before it is read.
- **`setup.sh` used bare `mkdir`**, so a rerun of a job failed.

**The rest were found auditing the extracted actions while applying those
five.** These are reasoned from the code rather than observed in a release,
which is a weaker claim; each is nonetheless reachable from an input a caller
supplies:

- **Inputs were interpolated into `run:` bodies** in `gpg-sign`,
  `authorized-pub` and `upload-s3-assets`. In `authorized-pub`, a GitHub token
  was among them. `${{ }}` is substituted before bash parses the script, so
  an input arrives as syntax rather than as a value. Inputs now arrive through
  `env:`.
- **A pattern matching nothing was not an error.** Every action that takes
  `filenames` now fails on one. An upload or signing step that quietly handles
  zero files and exits 0 is the failure these steps exist to catch.
- **A file matched by two patterns was handled twice.** `dist/*.whl dist/*`
  signed, reported and uploaded the same artifact twice. In `gpg-sign` the
  second pass then looked for a signature the first pass had already moved, so
  a correct release failed reporting that no signature was produced, which is
  the message that is supposed to mean the container produced nothing.
- **`sbom` left expansions unquoted**, including
  `--sbom-in /repo/${SBOM_IN_PATH}`, which a caller supplies. A path containing
  a space asked silkbomb for two files; one containing a `*` asked it for
  whatever matched in the working directory.
- **`setup.sh` wrote to `/tmp`.** It now writes under `RUNNER_TEMP`, which the
  runner scopes to the job and empties at the end of it. `/tmp` stays as the
  fallback off a runner.

These are generic fixes, so they go upstream to drivers-github-tools too,
rather than living only here.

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
listed above turned on a name containing a space, including two introduced
while fixing the first one.

The suite pulls no container and makes no AWS call, so `gpgloader`,
`--local-user`, the silkbomb invocations and the secret load are not exercised
by it. A real release is still the first test of those.

## Maintenance rules

- This repo is ABX-owned. ABX re-pins action SHAs, fixes lint findings, and
  adapts when DevProd changes SilkBomb or Garasign interfaces.
- Generic fixes go upstream to drivers-github-tools too, so drift stays
  visible instead of silent.
- Run `pre-commit run --all-files` before committing, and `pytest`.
