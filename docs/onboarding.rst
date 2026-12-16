Onboarding
==========

MongoDB's Secure Software Development Lifecycle (SSDLC) is the
standard way we build, test, release, and operate software securely.
It has five phases: plan and design, build, test and verify, release
and deploy, and operate and monitor. It aligns with `NIST SSDF <https://csrc.nist.gov/projects/ssdf>`_,
`BSIMM <https://www.bsimm.com/>`_, and
`CISA secure-by-design <https://www.cisa.gov/securebydesign>`_.

ABX releases can meet the SSDLC release phase requirements by using
the GitHub Actions in this repository: :doc:`SilkBomb <scanning>` for
the SBOM, :doc:`Garasign <signing>` for signatures, and the
:doc:`authorized-publication report <tracing>` for tracing. Publishing
to :doc:`PyPI <publishing>` and :doc:`npm <npm-publishing>` uses
trusted publishing, which needs no stored registry credential.
ABX repositories must
also have :ref:`protected branches and tags <protect-branches-and-tags>`,
required review and checks, signed commits, and a MongoDB email
address.

.. important::

   These steps cover the release phase and the SBOM and SCA evidence it
   needs. They do not cover the whole SSDLC. Classification, threat
   modeling, SAST, secrets scanning, DAST, and vulnerability SLAs come
   from other MongoDB systems. See the SSDLC program documentation.

Complete the onboarding steps on this page to prepare a new repository to use
the GitHub Actions in `abx-release-tools
<https://github.com/mongodb-labs/abx-release-tools>`_.

.. _onboarding-release-environment:

GitHub Settings: create the release environment
-----------------------------------------------

A repo admin creates it under Settings → Environments. Name it
``release``. The name must match the ``sub`` claim in the trust policy
below; under any other name the role cannot be assumed.

Add the team as required reviewers. The environment gate is what makes
a release a deliberate act: the job pauses until a reviewer approves
it, and only then is the AWS role assumable.

Environment secrets:

.. list-table::
   :header-rows: 1

   * - Secret
     - Value
   * - ``AWS_ROLE_ARN``
     - ARN of the release role.
   * - ``AWS_SECRET_ID``
     - Name of the team release secret.

Environment variables:

.. list-table::
   :header-rows: 1

   * - Variable
     - Value
   * - ``AWS_REGION_NAME``
     - ``us-east-1``

The ``setup`` action reads these; see :doc:`setup`.

.. _protect-branches-and-tags:

GitHub Settings: protect the branches and tags
----------------------------------------------

Under Settings → Rules → Rulesets, create or modify a branch ruleset and
a tag ruleset. The SSDLC requires signed commits and protected
branches and tags.

Branch ruleset. Target: branch. Apply to the default branch.

- Require a pull request before merging: at least one approval, code
  owner review, and approval of the most recent push.
- Require status checks to pass, including the SAST check.
- Require signed commits.
- Block force pushes.
- Restrict deletions.

Tag ruleset. Target: tag. Apply to release tags, for example ``v*``.

- Restrict creations to the release team and the release workflow.
- Restrict deletions.

.. _onboarding-aws-secret:

AWS: Create the secret and role
-------------------------------

.. important::

   ABX does not have its own AWS account yet. Until it does, releases
   use the drivers AWS account. Track the request in
   `ABX-24 <https://jira.mongodb.org/browse/ABX-24>`_.

The release infrastructure lives in the ABX AWS account: the secret
and the role below.

Create the secret and the role before the first release.

IAM policy
~~~~~~~~~~

The role needs a policy that reads the secret and writes the bucket.
Replace the bucket name, region, account ID, and secret ARN with your
values.

.. code-block:: json

   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "s3:PutObject",
           "s3:PutObjectAcl",
           "s3:GetObjectAcl"
         ],
         "Resource": "arn:aws:s3:::abx-release-assets/*"
       },
       {
         "Effect": "Allow",
         "Action": [
           "s3:ListBucket",
           "s3:GetBucketLocation"
         ],
         "Resource": "arn:aws:s3:::abx-release-assets"
       },
       {
         "Effect": "Allow",
         "Action": "secretsmanager:ListSecrets",
         "Resource": "*"
       },
       {
         "Effect": "Allow",
         "Action": [
           "secretsmanager:DescribeSecret",
           "secretsmanager:GetSecretValue"
         ],
         "Resource": "arn:aws:secretsmanager:us-east-1:123456789012:secret:abx-release/team-abcdef"
       }
     ]
   }

Name the policy, for example ``abx-release-assets``.

IAM role trust policy
~~~~~~~~~~~~~~~~~~~~~

The role trusts the GitHub OIDC provider for one environment. Replace
the account ID, repository, and IDs with your values. Keep the
environment name ``release``.

.. code-block:: json

   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Principal": {
           "Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
         },
         "Action": "sts:AssumeRoleWithWebIdentity",
         "Condition": {
           "StringEquals": {
             "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
             "token.actions.githubusercontent.com:sub": [
               "repo:<org>/<repo>:environment:release",
               "repo:<org>@<owner-id>/<repo>@<repo-id>:environment:release"
             ]
           }
         }
       }
     ]
   }

The environment name in the subject must be ``release``. GitHub uses
the second subject format for repositories created after July 15, 2026,
or after an opt-in. Keep both values while repositories use both
formats.

.. _onboarding-aws-s3:

AWS: Create an S3 bucket
------------------------

.. important::

   ABX does not have its own AWS account yet. Until it does, releases
   use the drivers AWS account. Track the request in
   `ABX-24 <https://jira.mongodb.org/browse/ABX-24>`_.

Create a private bucket in the ABX AWS account, in the same region as
the secret and the role (``us-east-1``). Block public access and turn on
default encryption.

The `upload-s3-assets
<https://github.com/mongodb-labs/abx-release-tools/blob/main/actions/upload-s3-assets/action.yml>`_
action writes the authorized-publication report and the SBOM to the
bucket. ``setup`` reads the bucket name from the ``release-assets-bucket``
key of the AWS secret and exports it as ``AWS_BUCKET``.

The action writes each file under a product and version prefix, for
example:

.. code-block:: text

   s3://abx-release-assets/strands-mongodb/1.0.0/authorized-publication.txt
   s3://abx-release-assets/strands-mongodb/1.0.0/cyclonedx.sbom.json

The bucket ARN is ``arn:aws:s3:::abx-release-assets``, and the objects
are under ``arn:aws:s3:::abx-release-assets/*``. The role needs write
access to the object ARN; the policy is above.

.. _onboarding-kondukto:

Kondukto: Create a project
--------------------------

If the repository is in the ``mongodb`` org, file an `RNDSEC request
<https://jira.mongodb.org/projects/RNDSEC>`_ to onboard it to
Kondukto. Use the summary ``Onboard GitHub Repository to Kondukto -
<org>/<repo>`` and assign it to ``R&D Security``. The Kondukto project
name is ``<org>_<repo>``, for example
``mongodb-labs_abx-release-tools``. A token alone is not enough: the
repository must exist on the Kondukto side for the SBOM upload to land.

GitHub Actions: Confirm SAST coverage
-------------------------------------

The SSDLC requires SAST. Semgrep coverage is usually central. Confirm that
the ``semgrep-cloud-platform/scan`` check runs on the repository. CodeQL
through ``drivers-github-tools/codeql`` is also accepted. Ask Product
Security in ``#ask-product-security`` if the repository has neither. See
:doc:`sast`.

GitHub Actions: Add the workflows
---------------------------------

Next, add the workflows that call the actions in this repository, pinned
to a commit SHA. :doc:`setup <setup>` runs first; the rest follow in
the order the release needs them.

.. code-block:: text

   .github/workflows/
   ├── codeql.yml          # SAST, if not covered centrally
   └── release-python.yml
       ├── build
       ├── sign
       │   ├── setup
       │   └── gpg-sign
       ├── publish
       │   └── python/publish
       ├── github-release
       ├── scan
       │   ├── setup
       │   ├── python/generate-sbom
       │   └── sbom
       └── trace
           ├── setup
           ├── authorized-pub
           └── upload-s3-assets

A repository that publishes one package needs one release workflow.
For a complete example, see the `strands-mongodb release workflow
<https://github.com/mongodb/strands-mongodb/blob/main/.github/workflows/release-python.yml>`_.

.. _onboarding-readiness-check:

Check the repository
--------------------

After the workflows are in place, run the readiness check from the
repository root. It reports wiring mistakes before the first release,
such as an unpinned action, a wrong step order, or a missing
``id-token: write``.

.. code-block:: console

   uvx --from git+https://github.com/mongodb-labs/abx-release-tools abx-release check

Add ``--github`` to check the environment, secrets, and rulesets. See
:doc:`the readiness check <cli>`.
