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
settings (needs the [GitHub CLI](https://cli.github.com/manual/installation)),
or `--repo <owner>/<repo>` to check a repository without a local clone.
See [the readiness check docs](docs/cli.rst).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for provenance, non-goals, tests,
and maintenance rules.
