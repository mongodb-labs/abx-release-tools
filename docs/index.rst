abx-release-tools
=================

Shared release tooling for ABX (AI Builder Experience) integrations.

The tooling covers the four secure-release steps every ABX release
needs, plus the setup action that precedes them:

.. toctree::
   :maxdepth: 2

   Repository onboarding <onboarding>
   Setup <setup>
   Dependency scanning with SilkBomb <scanning>
   Artifact signing with Garasign <signing>
   Artifact tracing: Papertrail or the authorized-publication report <tracing>
   Trusted publishing to PyPI <publishing>

All four steps run on GitHub Actions. Publishing must run there,
because PyPI trusted publishing needs a GitHub OIDC token.

The input SBOM is built with ``scripts/generate-sbom.sh``. See
:doc:`scanning`.

Provenance and the verification trail live in the repo README. Pin
every action to a commit SHA in real workflows.

Read the Docs builds this site from ``.readthedocs.yaml`` at the root
of the repository.
