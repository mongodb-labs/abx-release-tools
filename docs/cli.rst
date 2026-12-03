Repository readiness check
==========================

The ``abx-release`` command checks a repository after the
:doc:`onboarding steps <onboarding>` are complete. It reads the GitHub
Actions workflows and reports wiring that would fail in a release. Run it
before the first release and after any change to a release workflow.

The command reads a local checkout by default. It needs no configuration
file and keeps no list of repositories.

To check a repository you do not have on disk, pass ``--repo``. The
command shallow-clones the repository into a temporary directory, checks
it, and removes the directory. For example, to check
``mongodb/strands-mongodb``:

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release check --repo mongodb/strands-mongodb

``--repo`` accepts ``<owner>/<repo>`` or a GitHub URL. A Git clone is
needed; the command does not use uncommitted local changes in this mode.

Run the check
-------------

Run it from the repository root:

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release check

Pin the tool to a commit SHA in a script or a CI job:

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools@<sha> abx-release check

Add ``--github`` to check the GitHub settings too. This needs the ``gh``
command and an authenticated session. Some checks need repository admin;
without it, they report a warning and the rest continue.

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release check --github

To list the actions each workflow uses, run:

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release list

The ``list`` command also accepts ``--repo``.

What the check reports
----------------------

It reports an error when:

- No workflow uses the actions in this repository.
- An action path does not exist.
- An action is not pinned to a 40-character commit SHA.
- ``setup`` does not run before ``sbom``, ``gpg-sign``, ``authorized-pub``,
  or ``upload-s3-assets`` in the same job.
- A job that runs ``setup`` does not declare ``environment: release``.
- A job that runs ``python/publish`` or ``npm/publish`` does not declare
  ``permissions: id-token: write``.
- A ``setup`` step does not set ``aws_role_arn`` to
  ``${{ secrets.AWS_ROLE_ARN }}``, ``aws_secret_id`` to
  ``${{ secrets.AWS_SECRET_ID }}``, or ``aws_region_name`` to
  ``${{ vars.AWS_REGION_NAME }}``.

It reports a warning when a release-like workflow does not use the
actions, or a referenced secret, variable, or ruleset is missing.

The environment name is part of the contract. The AWS role trust policy
binds the ``release`` environment, so another name cannot assume the
role. The check uses the same names as the :doc:`onboarding guide
<onboarding>`.

The check does not run a release. A pass means the workflow wiring is
right. It does not prove that a release works. The IAM policy, the role
trust policy, and the artifact contents are outside its scope.

Exit status
-----------

The command exits with status 0 when it reports no errors, and status 1
otherwise. Warnings do not change the status.
