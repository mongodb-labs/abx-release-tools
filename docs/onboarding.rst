Onboarding
==========

MongoDB's Secure Software Development Lifecycle (SSDLC) is the
standard way we build, test, release, and operate software securely.
It has five phases: plan and design, build, test and verify, release
and deploy, and operate and monitor. It aligns with NIST SSDF, BSIMM,
and CISA secure-by-design.

ABX releases meet the SSDLC release phase requirements with the
tooling in this repository: SilkBomb for the SBOM, Garasign for
signatures, Papertrail or the authorized-publication report for
tracing, and trusted publishing for PyPI. ABX repositories must also
have protected branches and tags, required review and checks, signed
commits, and a MongoDB email address.

To release a repository, confirm that the team steps are complete.
Another team member usually does them once per team. Then complete any
missing repo steps for your repository. A release fails if either set
is missing.

Team onboarding
---------------

Request the credentials
~~~~~~~~~~~~~~~~~~~~~~~

Two DevProd tickets, both of which take days to turn around. File them
first.

1. A Kondukto CI API token for the team. It becomes the
   ``kondukto-token`` entry in the release secret, and the SBOM upload
   in :doc:`scanning` fails without it.
2. A Garasign username, a Garasign password, and a GPG key. These sign
   every release artifact and every release tag; see :doc:`signing`.

Garasign identifies a key by its public URL rather than its id, and
the ``setup`` action needs the id. Read it off the key:

.. code-block:: bash

   curl -O https://pgp.mongodb.com/<garasign-username>.pub
   gpg --import <garasign-username>.pub

The import prints the key id. ``<garasign-username>`` is the first
part of the Garasign username.

Store the credentials
~~~~~~~~~~~~~~~~~~~~~

An AWS admin creates the bucket, the secret, and the policy described
in :doc:`setup`, then stores the Garasign username and password, the
GPG key id, and the Kondukto token in the secret.

Name the secret so that non-admins cannot read it. A secret under a
prefix that is readable org-wide exposes the Garasign password, which
is enough to sign artifacts as the team.

Repo onboarding
---------------

Request repository access
~~~~~~~~~~~~~~~~~~~~~~~~~

Raise a ZenDesk IT ticket to give ``mongodb-dbx-release-bot`` access
to the repository. The request must come from a repository owner, so
send it from an owner's account rather than forwarding it.

If the repository is in the ``mongodb`` org, file a DevProd ticket to
onboard it to Kondukto. A token alone is not enough: the repository
must exist on the Kondukto side for the SBOM upload to land.

Create the release environment
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A repo admin creates it under Settings, Environments. Name it
``release``. The name must match the ``sub`` claim in the trust policy
in :doc:`setup`; under any other name the role cannot be assumed.

Add the team as required reviewers. The environment gate is what makes
a release a deliberate act: the job pauses until a reviewer approves
it, and only then is the AWS role assumable.

Environment secrets:

.. list-table::
   :header-rows: 1

   * - Secret
     - Value
   * - ``APP_PRIVATE_KEY``
     - GitHub App private key, from the release bot AWS secret.
   * - ``AWS_ROLE_ARN``
     - ARN of the release role.
   * - ``AWS_SECRET_ID``
     - Name of the team release secret.

Environment variables:

.. list-table::
   :header-rows: 1

   * - Variable
     - Value
   * - ``APP_ID``
     - GitHub App id, from the release bot AWS secret.
   * - ``AWS_REGION_NAME``
     - ``us-east-1``

The ``setup`` action reads the last three; see :doc:`setup`. The app
id and private key mint the bot token that pushes the release commit
and tag.

Protect the branches and tags
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Under Settings, Rules, Rulesets, create or modify a branch ruleset and
a tag ruleset. Add the bot to the bypass list in each. The release job
pushes a version bump and a signed tag, and the rulesets block both
unless the bot can bypass them.

The DBX Repository and Commit Security Policy requires this: commits
signed, branches and tags protected. The ruleset contents are in the
ABX release how-to guides.

Add the workflows
~~~~~~~~~~~~~~~~~

Last, add workflows that call the actions in this repository, pinned
to a commit SHA. ``setup`` runs first; the rest follow in the order
the release needs them.

ABX repositories do not use ``drivers-github-tools`` directly. When a
repository needs one of those actions, extract it into this repository
first, then use it from here. The README explains why.
