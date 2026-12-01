# Agent installation and maintenance

Install all four skills using README instructions. Use the existing Agent Skills loader and built-in tools first. Read docs/configuration.md and run scripts/doctor.py. Do not request credentials in chat; let users set them securely. Never install an unrelated dependency or auto-publish reviews. Keep skill folders portable and retain relative references. Run python3 -m unittest discover -s tests before changes are released.

For maintenance, follow docs/maintenance.md. Do not independently edit installed plugin logic; validate the candidate in the private environment first, commit that source to GitHub, rerun the suite and verify the single private plugin contains all four skills. Keep private deployment resources out of GitHub. Verify source consistency before declaring completion.

Design rules:

- Use programs, JSON or serialized state for procedural steps that can be chained. Leave only understanding, creative writing and visual judgement to prompts.
- When required data is not found or a lookup fails, say so and stop the affected output. Do not substitute other data. Text-only output that does not need the data may continue.

Verification rules:

- Before describing CI status, check the latest actual run on every platform, not just the workflow file.
- For changes to workflow programs, also test damaged files, lost files, missing input and Windows console encoding (through a real subprocess), and get an independent review.
