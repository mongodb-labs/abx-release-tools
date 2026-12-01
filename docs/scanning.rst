Dependency scanning
===================

Dependency scanning uses SilkBomb through the ``sbom`` action.
Complete the :ref:`Kondukto onboarding <onboarding-kondukto>` first,
then run the :doc:`setup action <setup>`. ``setup`` reads the
``kondukto-token`` key from the AWS secret and writes
``KONDUKTO_ENVFILE``. ``sbom`` passes that file to the SilkBomb
container.

GitHub Actions: ``sbom``
------------------------

The ``sbom`` action generates an SBOM with SilkBomb, then augments it.
It writes ``cyclonedx.sbom.json`` to both ``RELEASE_ASSETS`` and
``S3_ASSETS``. Run the :doc:`setup action <setup>` first.

Usage
-----

.. code-block:: yaml

   - uses: mongodb-labs/abx-release-tools/actions/sbom@<sha>
     with:
       kondukto_sub_project: main

Inputs
------

.. list-table::
   :header-rows: 1

   * - Input
     - Required
     - Description
   * - ``sbom_in_path``
     - no
     - Input SBOM. Default ``sbom.json``.
   * - ``sbom_file_name``
     - no
     - Output SBOM name. Default ``cyclonedx.sbom.json``.
   * - ``kondukto_sub_project``
     - no
     - Kondukto sub-project, appended to the branch name.
   * - ``ecr_registry``, ``ecr_repository``
     - no
     - SilkBomb container location. Defaults to the DevProd registry.

The ``sbom`` action reads the input SBOM; it does not make one. Run
``python/generate-sbom`` first, or an ecosystem-native tool of your own.

The augment step needs the Kondukto token, so the AWS secret must
contain ``KONDUKTO_TOKEN``. See :doc:`setup`.

GitHub Actions: ``python/generate-sbom``
----------------------------------------

Builds the input SBOM for a Python project with ``cyclonedx-py``. It
needs no ``setup``: nothing here touches AWS.

.. code-block:: yaml

   - uses: mongodb-labs/abx-release-tools/actions/python/generate-sbom@<sha>
   - uses: mongodb-labs/abx-release-tools/actions/sbom@<sha>

Name the project type. ``cyclonedx-py`` reads one type per subcommand,
and the default, ``requirements``, reads ``requirements.txt`` from the
working directory. A project that declares its dependencies in
``pyproject.toml`` has no such file, and the run then fails.

Point ``source_path`` at the pinned release requirements. Dev
dependencies do not ship, so they do not belong in the SBOM.

Inputs
------

.. list-table::
   :header-rows: 1

   * - Input
     - Required
     - Description
   * - ``source``
     - no
     - ``cyclonedx-py`` subcommand naming the project type:
       ``requirements``, ``poetry``, ``pipenv`` or ``environment``.
       Default ``requirements``.
   * - ``source_path``
     - no
     - Positional argument for that subcommand: a requirements file, a
       project directory for ``poetry`` and ``pipenv``, an interpreter
       for ``environment``. Each subcommand has its own default, so
       this may be left empty.
   * - ``sbom_out``
     - no
     - File to write. Default ``sbom.json``, which is what ``sbom``
       reads.
   * - ``cyclonedx_version``
     - no
     - Version of ``cyclonedx-py`` to install. Empty installs whatever
       pip resolves. An installed ``cyclonedx-py`` is left alone.
