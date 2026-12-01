Repository onboarding
=====================

MongoDB's Secure Software Development Lifecycle (SSDLC) is the
standard way we build, test, release, and operate software securely.
It has five phases: plan and design, build, test and verify, release
and deploy, and operate and monitor. It aligns with `NIST SSDF <https://csrc.nist.gov/projects/ssdf>`_,
`BSIMM <https://www.bsimm.com/>`_, and
`CISA secure-by-design <https://www.cisa.gov/securebydesign>`_.

ABX releases meet the SSDLC release phase requirements with the
tooling in this repository: SilkBomb for the SBOM, Garasign for
signatures, the authorized-publication report for tracing, and trusted
publishing for PyPI. ABX repositories must also
have protected branches and tags, required review and checks, signed
commits, and a MongoDB email address.

Onboard the repository to Kondukto
----------------------------------

If the repository is in the ``mongodb`` org, file a `DevProd ticket
<https://jira.mongodb.org/projects/DEVPROD>`_ to onboard it to
Kondukto. A token alone is not enough: the repository
must exist on the Kondukto side for the SBOM upload to land.

GitHub Settings: create the release environment
-----------------------------------------------

A repo admin creates it under Settings → Environments. Name it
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

GitHub Settings: protect the branches and tags
----------------------------------------------

Under Settings → Rules → Rulesets, create or modify a branch ruleset and
a tag ruleset. The SSDLC requires signed commits and protected
branches and tags. The ruleset contents are in the ABX release how-to
guides.

.. note::

   The release tag is a human action. A person signs the tag with SSH
   and pushes it, and the tag push triggers the release workflow. The
   workflow never pushes a commit or a tag, so it needs no release bot,
   no GitHub App id or private key, and no ruleset bypass actor. CI
   uses ``GITHUB_TOKEN`` only to create the GitHub Release and to read
   the releaser's name. ``strands-mongodb`` works this way.

Add the workflows
-----------------

Last, add workflows that call the actions in this repository, pinned
to a commit SHA. ``setup`` runs first; the rest follow in the order
the release needs them. The example below shows the order. Only the
``mongodb-labs/abx-release-tools`` steps come from this repository;
the checkout, build, version, and release steps are examples, so adapt
them to the project.

.. code-block:: yaml

   name: Release

   on:
     push:
       tags:
         # Prefix the tag if the repo versions more than one package,
         # for example python-v*.
         - 'v*'

   permissions:
     contents: read

   jobs:
     release:
       runs-on: ubuntu-latest
       environment: release
       permissions:
         contents: write   # Create and fill the GitHub Release.
         id-token: write   # AWS and PyPI trust the OIDC token.
       steps:
         - uses: actions/checkout@<sha>
           with:
             persist-credentials: false
         - uses: actions/setup-python@<sha>
           with:
             python-version: '3.12'
         # Strip the tag prefix. Change it with the pattern above.
         - name: Set the version from the tag
           run: echo "VERSION=${GITHUB_REF_NAME#v}" >> "$GITHUB_ENV"
         - name: Build
           run: |
             pip install build
             python -m build
         - uses: mongodb-labs/abx-release-tools/actions/setup@<sha>
           with:
             aws_role_arn: ${{ secrets.AWS_ROLE_ARN }}
             aws_region_name: ${{ vars.AWS_REGION_NAME }}
             aws_secret_id: ${{ secrets.AWS_SECRET_ID }}
         # The default reads requirements.txt. Pass the project type and its
         # path when the project keeps dependencies elsewhere.
         - uses: mongodb-labs/abx-release-tools/actions/python/generate-sbom@<sha>
           with:
             source: requirements
             source_path: requirements.txt
         - uses: mongodb-labs/abx-release-tools/actions/sbom@<sha>
         - uses: mongodb-labs/abx-release-tools/actions/gpg-sign@<sha>
           with:
             filenames: dist/*
         - name: Collect the release files
           run: |
             mkdir -p release
             cp dist/* release/
             cp "$RELEASE_ASSETS"/*.sig release/
             cp "$RELEASE_ASSETS"/cyclonedx.sbom.json release/
         - uses: mongodb-labs/abx-release-tools/actions/authorized-pub@<sha>
           with:
             product_name: <product>
             release_version: ${{ env.VERSION }}
             filenames: release/*
             token: ${{ github.token }}
         - uses: mongodb-labs/abx-release-tools/actions/upload-s3-assets@<sha>
           with:
             product_name: <product>
             version: ${{ env.VERSION }}
         - uses: mongodb-labs/abx-release-tools/actions/python/publish@<sha>
           with:
             dist_path: dist/
         - name: Create the GitHub Release
           env:
             GH_TOKEN: ${{ github.token }}
           run: |
             gh release create "$GITHUB_REF_NAME" --verify-tag --notes "Release $GITHUB_REF_NAME"
             gh release upload "$GITHUB_REF_NAME" --clobber release/*

.. note::

   Replace these when you copy the example:

   - Every ``<sha>`` with the pinned commit SHA. Pin
     ``actions/checkout`` and ``actions/setup-python`` too.
   - ``<product>`` with the package name.
   - The tag pattern and the ``${GITHUB_REF_NAME#v}`` strip if the tag
     has a prefix.
   - The SBOM ``source`` and ``source_path`` if the project does not
     use ``requirements.txt``.
   - The build step and the Python version.

   The earlier sections give the prerequisites: the ``release``
   environment, the AWS secret and role, Kondukto onboarding, and the
   PyPI pending publisher.
