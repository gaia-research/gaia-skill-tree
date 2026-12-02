# P1-ART update 2 — PNG masters leave git (founder ruling 2026-11-27)

Founder, verbatim (CAMPAIGN.md §Founder rulings):

> /gaia-image-production requires webp for png assets. All should go through here to minimize repo size. PNG should go to workbenches locally, backed up frequently either to google drive rclone or [the private backup server].

Gaia-research identity rule unchanged: repo-local identity only, no AI trailers.

## 1. Move the A3 master out of git
- Copy the rotated master (`ee1127fe4f28048caeb7bbf69284cad05b34c9c34aa56b8f53a4b59db78f6b1a`, 9,078,549 B) to `assets/workbench/masters/skill-tree-redesign/st-redesign-a3-observatory-floor.png` (gitignored) and verify the hash. The unrotated `76d640b` master is superseded; you do not need to keep it.
- Backup: try `rclone lsf Gdrive:` first. At ruling time its token was expired (`invalid_grant`). If it is still expired, **do not run `rclone config reconnect`** (interactive, the founder's step) and do not use any identity on the private backup server beyond your scoped read-only one. Record `backup: pending (rclone token expired)` and go on. If rclone works, upload the master next to the #338 masters, re-hash the remote copy (`rclone hashsum sha256` or download and compare), and record the link.

## 2. Rewrite #343 so no commit carries a PNG
- Rebuild `assets/skill-tree-redesign-a3-2482` from the #338 head (`assets/skill-tree-redesign-2482`) as one commit: the 1600×1600 WebP (`d5e2ff18…51bb`, unchanged bytes) plus the ledger entry. Keep the entry's master `path`, `sha256`, `bytes` and `dimensions` as they are (the #338 pattern), and put the master's location (workbench path, plus the Drive link or `backup: pending`) in `notes`, as the A1 entries do.
- Prove it before pushing: `git rev-list --objects origin/assets/skill-tree-redesign-2482..HEAD | grep -i '\.png'` prints nothing, and the WebP hash is unchanged. Then push with `--force-with-lease`. This rewrite is authorized by the ruling, for this branch only.
- Run sync-asset-ledger.ts and check-asset-ledger.ts --strict. The A3 master being absent now fails strict exactly as #338's five do. Report it as the same pattern; do not change the checker or the schema.
- Short independent Terra re-check of the new head: no PNG object on the branch, the WebP hash and ledger entry match, and the master hash in the notes matches the workbench file. Post it on #343.

## 3. Encode the rule in the canonical skill (separate PR)
In gaia-research, open a small PR to `main` from a new branch that edits `.agents/skills/gaia-image-production/SKILL.md`. The line "Approved/generated masters: `assets/generated/`" becomes: masters stay in the local workbench and are backed up to Drive (rclone) or the private backup server; only WebP derivatives are committed; the ledger notes carry the master's location and SHA-256. Quote the ruling and keep the change to that rule. Mirror it wherever that repo mirrors skills. Run that repo's skill checks. Leave the PR ready and unmerged; the founder decides.

## 4. Handoff
Update `lanes/P1-ART.md` on a new branch `docs/nov26-art-handoff-2` off `origin/dev/november-2026-cosmetics` (#2531 is merged), PR to cosmetics. Include the new #343 head, the PNG-free proof, the backup state, the skill PR, and the Terra re-check. End with a one-paragraph status.
