Artifact tracing
================

Trace a release with the authorized-publication report, uploaded to the
release S3 bucket. This is the report pymongo's release workflow
uploads.

GitHub Actions: ``authorized-pub`` and ``upload-s3-assets``
-----------------------------------------------------------

Run the two actions in that order; there is no release chain that runs
them for you. Complete the :ref:`S3 bucket <onboarding-aws-s3>` step
first, then run the :doc:`setup action <setup>`. Both take a
``filenames`` input
under the contract in :doc:`signing`: space- or newline-separated, each
a glob, unmatched patterns error.

.. code-block:: yaml

   - uses: mongodb-labs/abx-release-tools/actions/authorized-pub@<sha>
     with:
       product_name: strands-mongodb
       release_version: ${{ env.VERSION }}
       filenames: dist/*

   - uses: mongodb-labs/abx-release-tools/actions/upload-s3-assets@<sha>
     with:
       product_name: strands-mongodb
       version: ${{ env.VERSION }}

``authorized-pub`` inputs:

.. list-table::
   :header-rows: 1

   * - Input
     - Required
     - Description
   * - ``product_name``
     - yes
     - Product name in the report.
   * - ``release_version``
     - yes
     - Released version.
   * - ``filenames``
     - no
     - Artifact files in the report. Can be a glob.
   * - ``token``
     - no
     - GitHub token used to read the releaser's name.

``upload-s3-assets`` inputs:

.. list-table::
   :header-rows: 1

   * - Input
     - Required
     - Description
   * - ``version``
     - yes
     - Published version. Forms the S3 key.
   * - ``product_name``
     - yes
     - Product name. Forms the S3 key.
   * - ``filenames``
     - no
     - Files to upload. Default ``*``.
   * - ``dry_run``
     - no
     - Print the files instead of uploading. Default ``false``.

The report lists Product, Version, Releaser, Build Source, Build
Number, and one Filename and Shasum pair per dist file. This is the
same report pymongo's release uploads to its release S3 bucket.
``setup`` reads the bucket name from the AWS secret and exports it as
``AWS_BUCKET``; see :doc:`setup`.
