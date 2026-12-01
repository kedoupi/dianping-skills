# Agent installation and maintenance

Install all four skills using README instructions. Use the existing Agent Skills loader and built-in tools first. Read docs/configuration.md and run scripts/doctor.py. Do not request credentials in chat; let users set them securely. Never install an unrelated dependency or auto-publish reviews. Keep skill folders portable and retain relative references. Run python3 -m unittest discover -s tests before changes are released.

For maintenance, follow docs/maintenance.md. Do not independently edit installed plugin logic; validate the candidate in the private environment first, commit that source to GitHub, rerun the suite and verify the single private plugin contains all four skills. Keep private deployment resources out of GitHub. Verify source consistency before declaring completion.

Design rules:

- Use programs, JSON or serialized state for procedural steps that can be chained. Leave only understanding, creative writing and visual judgement to prompts.
- When required data is not found or a lookup fails, say so and stop the affected output. Do not substitute other data. Text-only output that does not need the data may continue.

Verification rules:

- Before describing CI status, check the latest actual run on every platform, not just the workflow file.
- For changes to workflow programs, also test damaged files, lost files, missing input and Windows console encoding (through a real subprocess), and get an independent review.
- For flows with attempt or permission limits, save state. Test different errors in sequence, a missing state file, and whether the flow can continue when output fails after saving.
- Test paths with different spellings of the same folder, and text with both Chinese and characters such as "é", not only ASCII.
- Before calling a real model in a host test, check isolation and permissions against a local fake endpoint, and check the plan's quota where possible.
- When adding an exception to a check, test both normal content and attempts to bypass it. When changing a rule, find and update every place that states it.
