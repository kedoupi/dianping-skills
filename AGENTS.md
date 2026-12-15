# Agent installation and maintenance

Install the unified `dianping-assistant` skill (`skills/dianping-assistant`) using README instructions. Use the existing Agent Skills loader and built-in tools first. Read docs/configuration.md and run scripts/doctor.py. Do not request credentials in chat; let users set them securely. Never install an unrelated dependency or auto-publish reviews. Keep skill folders portable and retain relative references. Run python3 -m unittest discover -s tests before changes are released.

For maintenance, follow docs/maintenance.md. Do not independently edit installed plugin logic; validate the candidate in the private environment first, commit that source to GitHub, rerun the suite and verify the single private plugin matches the unified `dianping-assistant` skill. Keep private deployment resources out of GitHub. Verify source consistency before declaring completion.

## Pull requests and issues

Maintainers on the owner's authorized machines follow the maintainer `project-flow` skill. If it is not available, stop before committing and say so. Outside contributors follow [CONTRIBUTING.md](CONTRIBUTING.md). Where this document conflicts with `project-flow`, this document wins.

Problems tracked on GitHub follow the issue module of the maintainer `project-flow` skill for discovery through resolution. Do not copy those workflows into this repository; link and keep project-only requirements here and in CONTRIBUTING.

Where this section is stricter than `project-flow`, it wins:

- **Approval:** Commit, push, draft PR, ready and merge follow maintainer `project-flow` authorization (including the owner's standing authorization where `project-flow` allows it). **Release** and **private plugin update** still need the owner's separate approval each time. Never force-push, rewrite pushed history or change repository settings without a separate request.
- **Acceptance:** In the repository root, run each command below that applies. All must pass.
  - `python3 -m unittest discover -s tests`
  - `python3 scripts/doctor.py`
  - `git diff --check <base commit> HEAD`; before committing, also `git diff --check` and `git diff --cached --check`
  - If `tests_image/` exists: `python3 -m unittest discover -s tests_image`, with a Python that already has its packages. Do not install anything for it without approval. If there is no such Python, report the change as not accepted.
- **CI:** Every job in `.github/workflows` must run and pass on the latest commit, for both the push and the pull request event. At least `validate` must pass on Ubuntu, macOS and Windows. GitHub does not enforce this, so check the actual runs. A skipped, cancelled or missing job has not passed.
- **Credential scan:** Use gitleaks as described in `project-flow`: before committing, before pushing, and for every text before it is posted to GitHub.
- **Independent review:** Every pull request needs it; `project-flow` defines which changes are text-only and exempt. Use the current tool's native delegation controls. Only send code to models the owner has authorized for the task and role in the registered dispatch and review groups. Delegation does not transfer approval. Do not record that decision in this public repository. A review that did not read the whole diff does not count; ask the owner how to split the pull request.
- **Private files:** Never add `private/`, `project_sources/`, portraits, home photos, keys or private configuration to a commit, pull request or review prompt, and never point a reviewer to them.
- **Private plugin:** When a change affects what is installed, test the candidate in the private environment before committing, as docs/maintenance.md says. After the merge, rerun the tests on the merged commit. Once the owner approves the plugin update, verify the plugin against that commit. Changes outside `skills/` need no plugin update unless they affect the plugin package.
- **Merge:** Use a merge commit with `--match-head-commit`. Do not delete the remote branch without approval.
