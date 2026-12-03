# Contributing

Run `pre-commit run --all-files` and `pytest` before you commit.

The actions were extracted from
[mongodb-labs/drivers-github-tools](https://github.com/mongodb-labs/drivers-github-tools)
at commit `99b1cbd729bc83bf7fc74e1b2a97fffad3d65d7b`. Each file carries a
provenance comment that records where it diverges. The hardening is tracked
in [DRIVERS-3755](https://jira.mongodb.org/browse/DRIVERS-3755).

## Non-goals

- The drivers-github-tools release pipeline around `python/post-publish` is
  not extracted.
- `git-sign` is not shipped. A person signs the tag with SSH.
- ABX repos never use drivers-github-tools directly. Extract an action here
  first.

## Tests

`pytest` (`pip install -r tests/requirements.txt`). CI runs pytest, the docs
build, and pre-commit.

## Maintenance rules

- This repo is ABX-owned. ABX re-pins action SHAs and adapts when DevProd
  changes SilkBomb or Garasign.
- Generic fixes go upstream to drivers-github-tools too.
