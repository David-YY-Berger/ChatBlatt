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

The checked-out `.github/workflows/deploy.yml` was configured to run
`flyctl deploy --remote-only` on pushes to `main`; GitHub currently reports the
workflow active, and its latest known run failed. The owner asked to remove it.
Delete the workflow from the repository, then verify
the deletion reaches GitHub before considering the remote workflow gone. Check whether
its token or Fly service is used elsewhere before revoking credentials or retiring
resources. Do not trigger or recreate this deployment as part of the learning plan.

The app has `frontend/tests` unittest suites, Node tests for the metrics client, and
other tests that may access or write the database. Before running or selecting tests,
prepare an organized inventory: test name/location, what it covers, dependencies,
database/network access, write risk and a safe run command. Review which tests exist
and which to run with the owner. Never use indiscriminate repository-wide discovery.

## Tasks

1. **Inventory first, execute later.** Build the organized test list above and get
   the owner's review of existing tests, safety and the intended CI allowlist before
   running them or adding them to a workflow. Confirm selected tests cannot reach or
   mutate production. Use a disposable service only after Part 2; no real credentials
   in the runner.
2. Then create pull-request CI for the approved tests: check out code, select a
   supported Python, install only declared dependencies and run the reviewed
   allowlist. Include Node metrics tests only if approved and available. Add focused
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
   Remove the Fly workflow as requested, then verify the remote workflow status and
   check for other uses of its token/service before revoking credentials or retiring
   resources. Document the tested commit, testing deployment, production gate,
   smoke checks and rollback.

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
to keep the Streamlit website, retire Railway and learn a full CI/CD release path.
The Fly deployment workflow is being removed; the Railway-compatible Docker path
should remain available. The owner plans to provide credentials for a separate
testing database, but the Streamlit testing site currently shares the production
database. Tests must first be inventoried and reviewed with the owner before
execution or CI selection. The CI/CD pipeline and isolated staging described above
are goals, not existing safeguards. Hosting MCP in the testing environment is
desired but must be proven feasible. Avoid accidentally running population tests that
write real data.
