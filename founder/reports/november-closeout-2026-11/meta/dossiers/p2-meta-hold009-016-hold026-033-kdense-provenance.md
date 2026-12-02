# HOLD-009–016 / HOLD-026–033 — skill vs package provenance

**Disposition: retain.** No verified alternate maker of the ten installed `SKILL.md` implementations; no registry write or reassignment of either package popularity or aggregate K-Dense popularity.

Read the pinned `K-Dense-AI/scientific-agent-skills` snapshot `c21d13b3cc2894680229ba9959a53281acb9200e` (2026-11-23) in one cached shallow clone. Each target’s `skills/<name>/SKILL.md` frontmatter explicitly declares `metadata.skill-author: K-Dense Inc.`. Repository `CITATION.cff` attributes the collection to that organization; it does not identify each implementation’s original individual author. Its README distinguishes K-Dense-authored and community-contributed skills, and credits underlying packages separately. `docs/open-source-sponsors.md` gives the project links below. Those links were read in the pinned repository; they have not been individually probed as separate evidence sources. In the bounded checkout, the last target-path change was `ed4cea6` by Timothy Kassis, a docs update; this is not an original authorship claim.

| Cards | Agent skill | Underlying package project named by upstream |
|---|---|---|
| 009, 027 | deepchem | `deepchem/deepchem` |
| 010, 028 | pymc | `pymc-devs/pymc` |
| 011, 029 | pytorch-lightning | `Lightning-AI/pytorch-lightning` |
| 012 | qiskit | `Qiskit/qiskit` |
| 013, 030 | scanpy | `scverse/scanpy` |
| 014, 032 | stable-baselines3 | `DLR-RM/stable-baselines3` |
| 015, 033 | torch-geometric | `pyg-team/pytorch_geometric` |
| 016 | transformers | `huggingface/transformers` |
| 026 | rdkit | `rdkit/rdkit` |
| 031 | scvi-tools | `scverse/scvi-tools` |

The package project is a good lead for upstream product attribution, not evidence the package maintainers made this agent skill. No verified identical implementation or lineage outside the collection was established by this pass. Leave the current records unchanged. Seek an authored source or a credible import/credit record before changing ownership or reclassifying the collection as proxy for any of these implementations.
