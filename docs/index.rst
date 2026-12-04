abx-release-tools
=================

Shared release tooling for ABX (AI Builder Experience) integrations.

The tooling covers the three secure-release steps every ABX release
needs (:doc:`artifact signing <signing>`, :doc:`dependency scanning
<scanning>`, and :doc:`artifact tracing <tracing>`), plus
:doc:`onboarding <onboarding>`, :doc:`setup action <setup>`, and publishing
for :doc:`Python <publishing>` and :doc:`Node <npm-publishing>`.

Signing runs before publishing. Dependency scanning and artifact
tracing run after the release is published.

The release workflow is:

.. raw:: html

   <img class="only-light" src="_static/release-pipeline.svg" alt="ABX release workflow" style="display: block; max-width: 100%; height: auto; margin: 0 auto;">
   <img class="only-dark" src="_static/release-pipeline-dark.svg" alt="ABX release workflow" style="display: block; max-width: 100%; height: auto; margin: 0 auto;">

Read the :doc:`onboarding guide <onboarding>` first.

.. toctree::
   :maxdepth: 2

   Onboarding <onboarding>
   Setup action <setup>
   Artifact signing with Garasign <signing>
   Trusted publishing to PyPI <publishing>
   Trusted publishing to npm <npm-publishing>
   Dependency scanning with SilkBomb <scanning>
   Artifact tracing: the authorized-publication report <tracing>
   Repository readiness check <cli>

All steps run on GitHub Actions.

.. toctree::
   :maxdepth: 2
   :caption: References

   SAST <sast>
   Workflow hardening with zizmor <zizmor>
