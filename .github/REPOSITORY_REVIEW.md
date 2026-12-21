# Repository review

Samson's external repository-review service reviews the default branch nightly,
using the same runner, evidence checks, private result storage and completion
notifications as llm-gateway. Model credentials and review scheduling live in the
private service configuration; GitHub Actions does not run model reviews.

The separate **Offline verification** workflow runs this repository's existing
regression tests on pushes and pull requests with read-only permissions. Tests
use temporary fixtures and require no downloaded model or inference service.
