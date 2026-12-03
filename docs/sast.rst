SAST with CodeQL
================

The MongoDB Secure Software Development Lifecycle (SSDLC) requires static
application security testing (SAST) in the build and test phases. GitHub
code scanning with CodeQL provides it. This page is not a release action:
the control is the workflow plus the repository ruleset.

GitHub Actions: CodeQL
----------------------

Add ``.github/workflows/codeql.yml``, pinned to a commit SHA:

.. code-block:: yaml

   name: CodeQL

   on:
     push:
       branches: [main]
     pull_request:
       branches: [main]
     merge_group:
       types: [checks_requested]
     schedule:
       - cron: "23 6 * * 2"

   permissions:
     contents: read
     security-events: write

   jobs:
     analyze:
       name: CodeQL
       runs-on: ubuntu-latest
       timeout-minutes: 45
       strategy:
         fail-fast: false
         matrix:
           language: [python, actions]
       steps:
         - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
           with:
             persist-credentials: false
         - uses: github/codeql-action/init@1bd86f2fdb4b86187fa4059f16f31a3202acc9ea # v4.39.4
           with:
             languages: ${{ matrix.language }}
             build-mode: none
         - uses: github/codeql-action/analyze@1bd86f2fdb4b86187fa4059f16f31a3202acc9ea # v4.39.4

`actions/checkout` and both CodeQL actions must use the same CodeQL version
in each workflow. Re-pin all three when you update them.

Ruleset
-------

A successful analysis does not mean that no alerts were found. Add the
CodeQL code-scanning rule to the branch ruleset for ``main``. Set
**Alerts** to **All** and **Security alerts** to **All**.

Readiness check
---------------

``abx-release check`` looks for ``github/codeql-action``. A missing SAST
step is an error when the repository has a release workflow.
