Workflow hardening with zizmor
==============================

zizmor is a static analysis tool for GitHub Actions workflow files. It
finds security problems in the pipeline itself: unpinned actions,
excessive permissions, template injection, dangerous triggers, and
credential persistence.

It complements SAST. SAST analyzes application code; zizmor analyzes the
workflow files. It also complements ``abx-release``, which reports
unpinned actions and missing ``id-token: write``. zizmor finds more.

Pymongo, motor, libmongocrypt, and strands-mongodb use it.

MongoDB's SSDLC requirements do not name zizmor. It supports the Secure
Code Management (GitHub) and supply-chain controls.

``abx-release check`` reports ``ok`` when a workflow uses zizmor. It
reports nothing when it is absent, because zizmor is optional.

GitHub Actions
--------------

Add ``.github/workflows/zizmor.yml``, with the action pinned:

.. code-block:: yaml

   name: Zizmor

   on:
     push:
       branches: [main]
     pull_request:

   jobs:
     zizmor:
       runs-on: ubuntu-latest
       permissions:
         security-events: write
       steps:
         - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
           with:
             persist-credentials: false
         - uses: zizmorcore/zizmor-action@45d7276c9ca790aabd705e31ca99c6185c3e76dd # v0.8.1

Config
------

Add ``.github/zizmor.yml`` to set the pin policy:

.. code-block:: yaml

   rules:
     unpinned-uses:
       config:
         policies:
           actions/*: ref-pin
           mongodb-labs/abx-release-tools/*: hash-pin
