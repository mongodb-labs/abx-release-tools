abx-release-tools
=================

Shared release tooling for ABX (AI Builder Experience) integrations.

The tooling covers the three secure-release steps every ABX release
needs (:doc:`dependency scanning <scanning>`, :doc:`artifact signing
<signing>`, and :doc:`artifact tracing <tracing>`), plus
:doc:`onboarding <onboarding>`, :doc:`setup <setup>`, and
:doc:`publishing <publishing>`:

.. toctree::
   :maxdepth: 2

   Onboarding <onboarding>
   Setup <setup>
   Dependency scanning with SilkBomb <scanning>
   Artifact signing with Garasign <signing>
   Artifact tracing: the authorized-publication report <tracing>
   Trusted publishing to PyPI <publishing>
   Trusted publishing to npm <npm-publishing>

All steps run on GitHub Actions.
