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

Add ``--github`` to check the GitHub settings and the central Semgrep
check too. It uses the
environment, secret, and variable names the workflows reference. A
different name from the onboarding guide is a warning; a referenced name
that does not exist is an error. If no abx workflow references an
environment, secret, or variable, the output says the check was skipped,
so an empty result is not a pass. A name that a step uses only when that
same name is set, such as ``if: vars.X != ''``, is optional and is not
checked. This needs the `GitHub CLI
<https://cli.github.com/manual/installation>`_ and an authenticated
session. Some checks need repository admin; without it, they report a
warning and the rest continue.

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release check --github

To list the actions each workflow uses, run:

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release list

The ``list`` command also accepts ``--repo``.

What the check reports
----------------------

It reports an error when:

- An action path does not exist.
- An action is not pinned to a 40-character commit SHA.
- ``setup`` does not run before ``sbom``, ``gpg-sign``, ``authorized-pub``,
  or ``upload-s3-assets`` in the same job.
- A job that runs ``setup`` declares no environment.
- A job that runs ``python/publish`` or ``npm/publish`` does not declare
  ``permissions: id-token: write``.
- A ``setup`` step omits ``aws_role_arn``, ``aws_region_name``, or
  ``aws_secret_id``.
- A required release practice is missing. See below.

It reports a warning when the environment or a ``setup`` input uses a
name other than the one in the :doc:`onboarding guide <onboarding>`, or a
referenced secret, variable, or ruleset is missing. If no workflow uses
the actions, it reports a warning and checks for equivalent practices.

The onboarding guide names the environment ``release`` and the
credentials ``AWS_ROLE_ARN``, ``AWS_SECRET_ID``, and ``AWS_REGION_NAME``.
The check warns when a workflow uses different names, because a role
trust policy can name a different environment. A missing environment or
input is an error.

Release practices
-----------------

The check also looks for the SSDLC release practices, whether or not a
workflow uses the actions in this repository. It detects:

- SBOM generation: CycloneDX, Syft, cdxgen, or ``generate-sbom``.
- Dependency scanning: the ``sbom`` action, Kondukto, pip-audit,
  OSV-Scanner, Trivy, Snyk, or OWASP dependency-check.
- Artifact signing or provenance: Garasign, ``gpg-sign``, cosign,
  Sigstore, SLSA, in-toto, or PyPI and npm provenance.
- SAST: Semgrep, Coverity, or CodeQL.
- Dependency updates: a Dependabot configuration.
- Release tracing: ``authorized-pub`` and ``upload-s3-assets``.
- Trusted publishing: a PyPI or npm publish step in a job with
  ``permissions: id-token: write`` and no stored token.
- A release dry run, in either form: a separate workflow that does not
  publish and says "dry run" or passes ``dry_run: "true"``, or a release
  workflow with ``workflow_dispatch`` whose publish jobs are gated on
  ``github.event_name``.

A missing SBOM, dependency scan, or signing step is an error when the
repository has a release workflow. A missing SAST, dependency update,
tracing practice, or dry run is a warning. SAST is a warning because Semgrep coverage
can be central. A publish step without ``id-token: write``, or with a
stored token, is an error.

The check does not run a release. A pass means the workflow wiring is
right. It does not prove that a release works. The IAM policy, the role
trust policy, and the artifact contents are outside its scope.

Output
------

The findings are grouped into panels: workflow checks, release practices,
and GitHub settings. Each panel counts its passes, warnings, and errors.
The summary at the end counts them all.

.. image:: _static/abx-release-check.png
   :alt: abx-release check output, with one panel per group of findings
   :align: center

Exit status
-----------

The command exits with status 0 when it reports no errors, and status 1
otherwise. Warnings do not change the status.
