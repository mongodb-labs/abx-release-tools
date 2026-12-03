Setup action
============

The ``setup`` action prepares the release environment. Complete the
:ref:`release environment step <onboarding-release-environment>` first.
Run ``setup`` before the
other actions: every other action except ``python/publish`` reads the
environment it writes.

Run ``setup`` in every job that uses the other actions. It exports
variables and writes files under ``RUNNER_TEMP``, and neither crosses a
job boundary. The AWS credentials are job-scoped. A workflow with
separate sign, scan, and trace jobs therefore runs ``setup`` once in
each job.

For a dry run without AWS, a step that exports ``RELEASE_ASSETS`` and
``S3_ASSETS`` to ``GITHUB_ENV`` counts as ``setup`` for the readiness
check.

GitHub Actions: ``setup``
-------------------------

Usage
-----

.. code-block:: yaml

   - uses: mongodb-labs/abx-release-tools/actions/setup@<sha>
     with:
       aws_role_arn: ${{ secrets.AWS_ROLE_ARN }}
       aws_region_name: ${{ vars.AWS_REGION_NAME }}
       aws_secret_id: ${{ secrets.AWS_SECRET_ID }}

Inputs
------

.. list-table::
   :header-rows: 1

   * - Input
     - Required
     - Description
   * - ``aws_role_arn``
     - yes
     - AWS role that can read the release secret.
   * - ``aws_region_name``
     - yes
     - AWS region of the secret.
   * - ``aws_secret_id``
     - yes
     - Name or ARN of the AWS Secrets Manager secret holding the
       release credentials. A comma is rejected: the secrets-manager
       action reads it as an alias separator.
   * - ``ecr_registry_id``
     - no
     - ECR registry id. Default ``901841024863``.
   * - ``ecr_role_arn``
     - no
     - ECR pull role. Default ``ecr-role-gha-ro``.
   * - ``ecr_region``
     - no
     - ECR region. Default ``us-east-1``.

Secret keys
-----------

The secret named by ``aws_secret_id`` holds JSON. The action reads these
keys:

.. list-table::
   :header-rows: 1

   * - Key
     - Required
     - Use
   * - ``garasign-username``
     - yes
     - Garasign username.
   * - ``garasign-password``
     - yes
     - Garasign password.
   * - ``gpg-key-id``
     - yes
     - Key ID passed to ``gpg --local-user``.
   * - ``gpg-public-url``
     - no
     - Exported as ``GPG_PUBLIC_URL``.
   * - ``release-assets-bucket``
     - no
     - Exported as ``AWS_BUCKET``. ``upload-s3-assets`` needs it.
   * - ``security-report-url``
     - no
     - Exported as ``SECURITY_REPORT_URL``.
   * - ``kondukto-token``
     - no
     - Written to ``KONDUKTO_ENVFILE``. ``sbom`` augment needs it.

What it writes
--------------

The action logs in to ECR, reads the AWS secret, and exports:

- ``RELEASE_ASSETS``: directory for artifacts that ship with the
  release.
- ``S3_ASSETS``: directory for files uploaded to the release S3
  bucket.
- ``GARASIGN_ENVFILE``: environment file for the Garasign container.
  Holds ``GARASIGN_USERNAME`` and ``GARASIGN_PASSWORD`` from the secret.
- ``KONDUKTO_ENVFILE``: environment file with ``KONDUKTO_TOKEN``.
  Written only if the secret contains the token.
- ``AWS_BUCKET``: release S3 bucket (``RELEASE_ASSETS_BUCKET`` key in
  the secret).
- ``GPG_KEY_ID``, ``GPG_PUBLIC_URL``, ``SECURITY_REPORT_URL``: passed
  through from the secret when present.

The credential values are checked before the env files are written: a
missing ``GARASIGN_USERNAME``, ``GARASIGN_PASSWORD``, or ``GPG_KEY_ID``
fails the step, as does a newline in any of them (docker env files are
line-oriented). The files are written under ``RUNNER_TEMP`` with
``umask 077``.
