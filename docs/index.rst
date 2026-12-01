abx-release-tools
=================

Shared release tooling for ABX (AI Builder Experience) integrations.

The tooling covers the three secure-release steps every ABX release
needs, plus setup and publishing:

- :doc:`Setup <setup>`
- :doc:`Dependency scanning with SilkBomb <scanning>`
- :doc:`Artifact signing with Garasign <signing>`
- :doc:`Artifact tracing with the authorized-publication report <tracing>`
- :doc:`Publishing Python libraries with Trusted Publishing <publishing>`
- :doc:`Publishing npm packages with Trusted Publishing <npm-publishing>`

.. toctree::
   :hidden:

   Repository onboarding <onboarding>
   Setup <setup>
   Dependency scanning with SilkBomb <scanning>
   Artifact signing with Garasign <signing>
   Artifact tracing: the authorized-publication report <tracing>
   Publishing Python libraries with Trusted Publishing <publishing>
   Publishing npm packages with Trusted Publishing <npm-publishing>

All steps run on GitHub Actions.
