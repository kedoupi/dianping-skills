# Agent installation and maintenance

Install all four skills using README instructions. Use the existing Agent Skills loader and built-in tools first. Read docs/configuration.md and run scripts/doctor.py. Do not request credentials in chat; let users set them securely. Never install an unrelated dependency or auto-publish reviews. Keep skill folders portable and retain relative references. Run python3 -m unittest discover -s tests before changes are released.

For maintenance, follow docs/maintenance.md. Do not independently edit installed plugin logic; validate the candidate in the private environment first, commit that source to GitHub, rerun the suite and verify the single private plugin contains all four skills. Keep private deployment resources out of GitHub. Verify source consistency before declaring completion.

## Pull requests

Maintainer changes follow the maintainer's `pr-flow` skill. If it is not available, stop before committing and say so. Outside contributors follow CONTRIBUTING.md instead. Where this section is stricter, it wins:

- **Approval:** Ask the owner separately before each commit, each push, marking a pull request ready, merging it, and any release or private plugin update. A push approval covers opening the draft pull request or updating it, including its description and review comments. One approval never covers the next step. A task, a review result or passing CI is not an approval. Never force-push, rewrite pushed history or change repository settings without a separate request.
- **Acceptance:** In the repository root, run each command below that applies. All must pass.
  - `python3 -m unittest discover -s tests`
  - `python3 scripts/doctor.py`
  - `git diff --check <base commit> HEAD`; before committing, also `git diff --check` and `git diff --cached --check`
  - If `tests_image/` exists: `python3 -m unittest discover -s tests_image`, with a Python that already has its packages. Do not install anything for it without approval. If there is no such Python, report the change as not accepted.
- **CI:** Every job in `.github/workflows` must run and pass on the latest commit, for both the push and the pull request event. At least `validate` must pass on Ubuntu, macOS and Windows. GitHub does not enforce this, so check the actual runs. A skipped, cancelled or missing job has not passed.
- **Credential scan:** Use gitleaks as described in `pr-flow`: before committing, before pushing, and for every text before it is posted to GitHub.
- **Independent review:** Every pull request needs it, except changes that `pr-flow` exempts as text only. Before each round, the owner must confirm which model may receive the code. Do not record that decision in this public repository. A review that did not read the whole diff does not count; ask the owner how to split the pull request.
- **Private files:** Never add `private/`, `project_sources/`, portraits, home photos, keys or private configuration to a commit, pull request or review prompt, and never point a reviewer to them.
- **Private plugin:** When a change affects what is installed, test the candidate in the private environment before committing, as docs/maintenance.md says. After the merge, rerun the tests on the merged commit. Once the owner approves the plugin update, verify the plugin against that commit. Changes outside `skills/` need no plugin update unless they affect the plugin package.
- **Merge:** Use a merge commit with `--match-head-commit`. Do not delete the remote branch without approval.
