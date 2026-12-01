Artifact signing
================

GitHub Actions: ``gpg-sign``
----------------------------

Signs release artifacts with the Garasign container and moves the
detached ``.sig`` files to ``RELEASE_ASSETS``. Complete the
:ref:`AWS secret and role <onboarding-aws-secret>` step first, then run
the :doc:`setup action <setup>`.

The ``filenames`` input contract, shared by every action that takes a
file list: entries may be **space- or newline-separated**, and each may
be a glob. A pattern that matches nothing fails the step; a file
matched by two patterns is handled once.

Usage
-----

.. code-block:: yaml

   - uses: mongodb-labs/abx-release-tools/actions/gpg-sign@<sha>
     with:
       filenames: dist/*

Inputs
------

.. list-table::
   :header-rows: 1

   * - Input
     - Required
     - Description
   * - ``filenames``
     - yes
     - File names to sign. Can be a glob.
   * - ``ecr_registry``, ``ecr_repository``
     - no
     - Garasign container location. Default
       ``release-infrastructure/garasign-git`` in the DevProd registry.

Pass a glob, never a package's file names. A rename or version bump
then never means editing the workflow.

Verification
------------

Users check a signature against MongoDB's public key:

.. code-block:: shell

   gpg --verify artifact.whl.sig artifact.whl

The public key lives at
https://pgp.mongodb.com/ai-builder-experience.asc. Publish the location
in the project README. Attach each ``.sig`` file to the GitHub Release
next to the artifact, as pymongo does.
