Publishing npm packages with Trusted Publishing
===============================================

GitHub Actions: ``npm/publish``
--------------------------------

Publishes a package to npm with trusted publishing. No stored token:
the job presents a GitHub OIDC token and npm checks it against the
trusted publisher registered for the package. Provenance is generated
automatically for a public package from a public repository.

The publish job needs ``id-token: write``. Without the permission the
OIDC token is not issued and the publish step fails:

.. code-block:: yaml

   publish:
     runs-on: ubuntu-latest
     permissions:
       id-token: write
     steps:
       - uses: actions/checkout@<sha>
       - uses: actions/setup-node@<sha>
         with:
           node-version: '24'
           registry-url: https://registry.npmjs.org
           package-manager-cache: false
       - run: npm ci
       - run: npm run build --if-present
       - uses: mongodb-labs/abx-release-tools/actions/npm/publish@<sha>

Inputs
------

.. list-table::
   :header-rows: 1

   * - Input
     - Required
     - Description
   * - ``working_directory``
     - no
     - Directory that holds ``package.json``. Default ``.``.
   * - ``tag``
     - no
     - Dist-tag to publish under. Default ``latest``.
   * - ``access``
     - no
     - Access level for a scoped package: ``public`` or ``restricted``.
       Empty leaves the npm default.
   * - ``registry_url``
     - no
     - npm registry URL. Default ``https://registry.npmjs.org/``.
   * - ``dry_run``
     - no
     - Print what would be published without publishing. Default
       ``false``.

Trusted publisher
-----------------

Register a trusted publisher before the first release. On npmjs.com,
open Package settings → Trusted Publisher. Choose GitHub Actions, and
give the organization, the repository, and the workflow filename. npm
does not check the form on save: a mistake fails at the first publish.

Requirements:

- npm CLI 11.5.1 or later, and Node 22.14.0 or later. Node 24 ships a
  suitable npm. Do not use a package cache in the release job.
- A GitHub-hosted runner. Self-hosted runners are not supported.
- A public package in a public repository for provenance. Do not pass
  ``--provenance``: trusted publishing generates the attestation.
- A first successful publish within two days of the configuration, or
  it expires.
- At most 10 trusted publishers per package. An existing configuration
  cannot be edited, only deleted and recreated.

OIDC covers publishing only. ``npm ci`` and ``npm install`` still need
read access to private dependencies; use a read-only token for those
steps.
