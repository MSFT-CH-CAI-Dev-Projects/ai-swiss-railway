---
applyTo: "workshops/**"
---

# Workshop material

- Use one folder per session named `YYYY-MM-DD-topic/`. Keep its material together, and include a short README summarizing the session and any ideas that came out of it.
- Write every Markdown artefact in English (`name.md`) and German (`name.de.md`). The German version uses Swiss Standard German (`ss`, never `ß`), Swiss formats and the same idea numbers, sources and links, pointing to German anchors. Put language links at the top of both versions, and change both in the same edit so they never drift apart. List both versions in `workshops/README.md`.
- Workshop material is rough and is not a source of truth. When an idea is agreed, create or update the use case spec and link back to the session folder. Use the `workshop-to-use-cases` skill so ideas that an existing spec already covers are linked to it rather than added again. Park ideas the user wants to keep for much later in `backlog/`.
- Follow the evidence policy in `docs/hub-profile.md`. Ideas without proof of need are welcome for envisioning; label each idea's basis (public evidence, earlier prototype or envisioning) and never present an assumption as a known need.
- Promote reusable fixtures to `data/synthetic/` and maintained diagrams to `docs/diagrams/` instead of referencing them from code here.
