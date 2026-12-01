abx-release-tools
=================

Shared release tooling for ABX (AI Builder Experience) integrations.

The tooling covers the four secure-release steps every ABX release
needs, plus the setup action that precedes them:

- :doc:`Setup <setup>`
- :doc:`Dependency scanning with SilkBomb <scanning>`
- :doc:`Artifact signing with Garasign <signing>`
- :doc:`Artifact tracing with the authorized-publication report <tracing>`
- :doc:`Python publishing <publishing>`

.. toctree::
   :hidden:

   Repository onboarding <onboarding>
   Setup <setup>
   Dependency scanning with SilkBomb <scanning>
   Artifact signing with Garasign <signing>
   Artifact tracing: the authorized-publication report <tracing>
   Python publishing <publishing>

All four steps run on GitHub Actions.

.. note::

   Publishing must run on GitHub Actions. Trusted publishing uses a
   GitHub OIDC token for PyPI and npm.

The input SBOM is built with ``scripts/generate-sbom.sh``. See
:doc:`scanning`.

Provenance and the verification trail live in the repo README. Pin
every action to a commit SHA in real workflows.

Read the Docs builds this site from ``.readthedocs.yaml`` at the root
of the repository.
