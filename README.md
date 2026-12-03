# abx-release-tools

Shared release tooling for ABX (AI Builder Experience) integrations:
`mongodb/strands-mongodb`, `mongodb-developer/ms-agent-framework-mongodb`,
`mongodb-developer/claude-agent-sdk-mongodb-session-store`, and new
integrations that join that list.

Covers the three secure-release steps, plus setup and publishing; the
[documentation](docs/index.rst) has the details:

- [Setup action](docs/setup.rst)
- [Artifact signing with Garasign](docs/signing.rst)
- [Publishing Python libraries with Trusted Publishing](docs/publishing.rst)
- [Publishing npm packages with Trusted Publishing](docs/npm-publishing.rst)
- [Dependency scanning with SilkBomb](docs/scanning.rst)
- [Artifact tracing: the authorized-publication report](docs/tracing.rst)

## Documentation

Sphinx docs with the Furo theme, under `docs/`:

```
python -m pip install -r docs/requirements.txt
sphinx-build -b html docs docs/_build/html
```

Read the Docs builds the docs from `.readthedocs.yaml`. Update that
file when the repo moves or renames.

## Layout

- `actions/`: GitHub Actions composite actions, consumed with `uses:`.
- `scripts/`: shell the actions run. `generate-sbom.sh` is called by the
  `python/generate-sbom` action and by the tests.
- `src/abx_release_tools/`: the `abx-release` readiness check. See
  [the docs](docs/cli.rst).

## Usage

```
uses: mongodb-labs/abx-release-tools/actions/setup@main
uses: mongodb-labs/abx-release-tools/actions/sbom@main
uses: mongodb-labs/abx-release-tools/actions/gpg-sign@main
uses: mongodb-labs/abx-release-tools/actions/authorized-pub@main
uses: mongodb-labs/abx-release-tools/actions/upload-s3-assets@main
uses: mongodb-labs/abx-release-tools/actions/python/generate-sbom@main
uses: mongodb-labs/abx-release-tools/actions/python/publish@main
uses: mongodb-labs/abx-release-tools/actions/npm/publish@main
```

Pin to a commit SHA in real workflows.

The actions are documented individually under [docs](docs/index.rst).
`python/publish` and `npm/publish` need `permissions: id-token: write` on
the publish job. `sbom`, `gpg-sign`, `authorized-pub`, and
`upload-s3-assets` need the environment `setup` provides, so run `setup`
first in the same job. `python/generate-sbom` and `npm/publish` need no
`setup`.

## Readiness check

```
uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release check
```

Run it after the onboarding steps. Add `--github` to check the GitHub
settings, or `--repo <owner>/<repo>` to check a repository without a
local clone. See [the readiness check docs](docs/cli.rst).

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
`full-report`, and `upload-s3-assets` in post-publish. The hardening in
[CONTRIBUTING.md](CONTRIBUTING.md) means the bytes this repo ships are ahead
of upstream; the upstream fixes are tracked in
[PYTHON-6234](https://jira.mongodb.org/browse/PYTHON-6234).

## Out of scope (deliberately)

The drivers-github-tools release pipeline around `python/post-publish`
(`full-report`, `bump-version`, `tag-version`, `compliance-report`) is not
extracted. ABX repos do not use the S3 release pipeline those actions
assume. `git-sign` is not shipped: no ABX
repo signs release tags in CI. A person signs the tag with SSH and pushes it,
which triggers the release workflow. ABX repos never use drivers-github-tools
directly: when a repo needs one of those actions, extract it from
drivers-github-tools into this repo first, then use it from here.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the hardening history, tests,
and maintenance rules.
