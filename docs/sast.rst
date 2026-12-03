SAST
====

The MongoDB Secure Software Development Lifecycle (SSDLC) requires static
application security testing (SAST) in the build and test phases. MongoDB
uses Semgrep, Coverity, and CodeQL for it.

Semgrep
-------

Semgrep is the default for ABX repositories. Coverage is usually central:
Semgrep Cloud runs the ``semgrep-cloud-platform/scan`` check on pull
requests and the default branch, without a workflow file in the
repository. Confirm that the check runs before you add a workflow.

If the check does not run, ask Product Security in
``#ask-product-security`` to enable Semgrep Cloud for the repository.

Coverity
--------

Coverity is for large compiled builds. MongoDB runs it through Evergreen,
not in a GitHub Actions workflow. It is not the default for ABX Python and
npm packages.

CodeQL
------

Pymongo uses CodeQL in its release pipeline. Its workflow calls the
``drivers-github-tools/codeql`` reusable action, and the publish job
depends on the static-scan job. An ABX repository can use the same action,
or rely on the central Semgrep coverage.

The SSDLC checklist names Semgrep or Coverity. CodeQL is also in use at
MongoDB.

Readiness check
---------------

``abx-release check`` looks for Semgrep, Coverity, or CodeQL in a workflow.
With ``--github``, it also looks for the ``semgrep-cloud-platform/scan``
check on the default branch or the last merged pull request, so central
coverage counts. A missing SAST step is a warning.
