---
applyTo: "data/**"
---

# Synthetic data

- All data must be fabricated. Don't use real data of the kinds listed in `docs/hub-profile.md` under "Data that must never appear", such as real names, identifiers, addresses, or records, even as a starting point.
- Use fictitious names for organizations, never the real organizations listed in the hub profile.
- Put fixtures in `data/synthetic/uc-NNN/` for a single use case or `data/synthetic/shared/` when several demos use them.
- Each dataset folder needs a README that explains how the data was generated, what it contains, which perspective it belongs to (a perspective ID from the hub profile, or shared), and which code consumes it. State whether AI helped create it and whether a railway expert reviewed it. Record the review date and role, never the name, and keep the demo notice in sync (HUB-019).
- If data is produced by a script, commit the script alongside the data so it can be regenerated.
