---
name: workshop-to-use-cases
description: Turn the ideas from a workshop folder into use case specs for this AI demo hub, without duplicating use cases that already exist. Use when the user asks to analyse, distill, or extract use cases from a workshop artefact.
---

# Extract use cases from a workshop

1. **Read the workshop.** Read every file in the `workshops/YYYY-MM-DD-topic/` folder. Files with a German twin (`name.de.md`) carry the same content, so reading the English version is enough. If it has no README summarizing the session, write one first, following `.github/instructions/workshops.instructions.md`.
2. **List the ideas.** Number each distinct idea from the workshop, with a one-line description in English. Split an idea that combines unrelated workflows.
3. **Check for duplicates.** For each idea, run step 1 of the `new-use-case` skill against the catalog, every existing spec, and `backlog/`. Also compare the new ideas with each other.
4. **Confirm with the user.** Present a table with the idea, the classification (duplicate, extension, new, hub-wide, or for later), the closest existing spec, and the reason. Wait for the user to confirm or adjust it before changing any spec.
5. **Handle each idea:**
   - Duplicate: add the workshop link to the existing spec's Implementation links.
   - Extension: add the workshop link. If the use case isn't Implemented yet, update its spec directly, keeping the template structure and keeping At a glance (including the local-language version), Key terms, the diagrams, and the worked example consistent with the new behavior, and revisit its priority and critique. If the spec is Scoped, tell the user that the readiness check and any implementation plan must be revisited. If it is Implemented, draft a change request with the `change-request` skill instead.
   - New: create the spec with steps 2–6 of the `new-use-case` skill, including the real-process research, the diagrams and worked example the template requires, and the rubber-duck review.
   - Hub-wide: add it to `docs/hub-requirements.md` with the `hub-requirement` skill.
   - For later: add a note to `backlog/`.
6. **Close the loop.** Update the workshop README and its German version so each idea links to its spec, change request issue, hub requirement, or backlog note. Check that every spec has a matching catalog row and that `git diff --check` is clean.
7. **Summarize.** List the new specs with their priority, the duplicates, extensions, and hub-wide ideas with where they went, and open questions.
