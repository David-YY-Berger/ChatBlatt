# Part 4 — CI/CD and software supply chain

[Contents](README.md) · **Prerequisites:** none for offline CI; Parts 1–2 for
staging and promotion · **Effort:** 1–2 days · **Cost:** local or eligible free CI

## The idea

**Continuous integration** automatically checks a change; **continuous delivery**
keeps it releasable, often with manual promotion; **continuous deployment** releases
every passing change automatically. A green check only proves the checks that ran.
A build artifact should be traceable to a commit and its dependencies; rollback
redeploys an earlier compatible version rather than magically reverting data.

For a podcast: walk through a pull request, test isolation, artifacts, deployment
gates and the difference between CI passing and real-user availability.

## Start with the repository as it is

The repository has no deployment workflow. `.github/workflows/tests.yml` runs only the
reviewed, isolated test suites; it does not publish or deploy. Keep production credentials
out of CI and do not add population or live-database tests to the automatic allowlist.
The checked-in `deploy/start.sh` remains the separate Railway-compatible path.

`python run_tests.py` runs the explicit Python test directories and Node's built-in tests
for the browser metrics client. The runner selects the testing deployment, forces
read-only mode, clears database credentials and GA secrets, and the integration tests
that start servers bind only to loopback. `backend_pipeline/QA/Tests/test_db_health.py`,
`test_populate_lmm_data.py`, and `test_questions_from_csv.py` include skipped live or
destructive cases and are not run by this target.

## Tasks

1. **Keep the test allowlist explicit.** Review `control_docs/testing/README.md` and
   `run_tests.py` when adding suites. Confirm they cannot reach production or mutate
   persistent data. Use a disposable service only after Part 2; never add real
   credentials to the runner.
2. The pull-request workflow checks out code, selects Python and Node, installs only
   declared dependencies and runs the reviewed allowlist. Add focused
   safety tests for configuration, fixture isolation, bilingual user journeys,
   source/number/entity/relationship search, and compatibility with new
   source types as those features are implemented. Keep fast mocked tests and a
   smaller real-Mongo integration layer distinct; mock databases do not prove Mongo
   transaction or permission semantics.
3. Add a container **build** check if useful. It should build but not publish or
   deploy. Consider dependency auditing and an SBOM (software bill of materials)
   as optional, reviewed tools; pin third-party Actions to reviewed full commit
   SHAs and minimize `GITHUB_TOKEN` permissions. Don't expose secrets to untrusted
   pull-request code or use privileged pull-request triggers to run it.
4. Show a deliberate broken test makes the check red, then fix it and see green.
   Observe runtime and logs; configure reasonable timeouts and concurrency so old
   superseded runs stop. Don't save dumps or credentials as CI artifacts.
5. Learn the full CI/CD path, not just CI: build a traceable artifact, deploy the same
   checked commit to the isolated testing environment, run reviewed smoke checks, then
   promote to production only after a gate that demonstrably blocks failed checks.
   If Streamlit Community Cloud's branch-based deployment cannot be gated by the
   chosen free GitHub features, document and test the limitation before enabling
   automatic production deployment; do not treat a green badge as a gate.
6. Preserve the existing Railway-compatible Docker path as a possible return route.
   The test workflow does not change deployment. Document the tested commit, testing
   deployment, production gate, smoke checks and rollback before enabling any release
   automation.

## Cost and security guardrails

GitHub says standard hosted runners for public repositories are free; private
repositories have included usage and may incur charges. Check current plan and
storage limits, avoid larger runners/paid services, set a restrictive spending
limit **where supported**, and use a local test command if a strict $0 limit cannot
be enforced. Limits, permissions and branch protection depend on plan and repository
visibility. A self-hosted runner uses your own machine and must not run untrusted
public PR code with access to local secrets or production.

## Done when

A user-reviewed test set runs without network access to production or production
secrets; an intentionally broken test fails CI; and a passing, traceable commit moves
through the testing and production gates. Demonstrate that a failing check cannot
reach production under the actual chosen promotion mechanism, and rehearse rollback
without writing the production DB. Keep all steps within the strict $0 boundary.

**References:** [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions);
[secure workflow use](https://docs.github.com/en/actions/reference/security/secure-use);
[existing test commands](../frontend/metrics.md#verification).

## Eitz Habina context for a standalone podcast

Eitz Habina, also called ChatBlatt, is a Torah-source research app. Users search
Hebrew and English passages and explore people, places, numbers, relationships and
trees, with links to supporting passages. A separate offline pipeline collects
Sefaria passages and uses language-model-assisted extraction, validation and review
to prepare metadata; the website reads the results. Metadata may contain errors.

The Python Streamlit website calls backend code directly. MongoDB's `Sources` stores
passages, `Graphs` stores entities, relationships and passage metadata, and `Faiss`
stores semantic FAISS and keyword BM25 indexes. Tanach and Babylonian Talmud are
populated today; Talmud Yerushalmi, Midrash and Mishna are planned. The user intends
to keep the Streamlit website and learn a full CI/CD release path. No deployment
workflow is checked in; the Railway-compatible Docker path remains available. The
code supports a separate Free testing cluster, but its provisioning and hosted
isolation remain to be verified. The current workflow checks tests only; isolated
staging and gated release are still goals. The Community Cloud MCP entrypoint is
locally tested but still needs hosted verification. Avoid accidentally running
population tests that write real data.
