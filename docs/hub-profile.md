# Hub profile

**Status:** Configured

Configured on 22.12.2026 with the `setup-hub` skill, after [Workshop 1](../workshops/2026-12-22-swiss-rail-discovery/README.md). Every rule, instruction and skill in this repository reads its domain values from this file. The hub-wide requirements are in [hub-requirements.md](hub-requirements.md).

## Identity

| Setting | Value |
| --- | --- |
| Hub name | Azure AI Demo Hub for Swiss Railways |
| Industry | Railway |
| Country or region | Switzerland |
| Audience | Software engineers, data scientists, product managers and business teams in Swiss railways |
| Presenters | Internal only: mostly the hub owner, sometimes a few Microsoft colleagues. They show the demos to railway teams, and none of them has access to railway production data, so a demo may let them type their own text (HUB-001). |
| Domain primer | [Swiss railway primer](domain-primer.md) |
| Purpose statement | A broad envisioning hub: show what current Azure AI and machine learning could contribute to railway work, so teams can explore ideas worth pursuing. |
| Evidence policy | An idea or use case may be included without proof that railways need it, if it is a plausible railway scenario and shows a current Azure capability. Label its basis as public evidence, earlier prototype or envisioning, and mark an unproven need as an assumption. Never invent facts, volumes or benefits. |

## Perspectives

Swiss railway law separates two roles: the infrastructure manager (*Infrastrukturbetreiberin*, ISB) and the railway undertaking (*Eisenbahnverkehrsunternehmen*, EVU). They are functions, not necessarily separate companies, because an integrated railway can hold both. Every use case shows one or both of them. A presentation theme (HUB-014) is never a perspective.

| Setting | `infrastructure` | `transport` |
| --- | --- | --- |
| Name | Infrastructure (*Infrastruktur*) | Transport (*Verkehr*) |
| Represents | Teams of an infrastructure manager: network and timetable capacity, track, points, overhead lines, structures, natural hazards, construction sites, the operations control centre and on-call crews | Teams of a railway undertaking: trains and rolling stock, driving and on-board staff, passengers and customer information, freight and dangerous goods |
| Typical reviewing roles | Train controller (*Zugverkehrsleiter* or *Fahrdienstleiter*), on-call coordinator (*Pikett*), maintenance planner, asset engineer, natural hazards specialist, management committee member preparing a decision | Resource dispatcher (*Disponent*), customer information editor, rolling-stock maintenance engineer, freight dispatcher, dangerous goods safety adviser |
| Label DE | Sicht Infrastruktur | Sicht Verkehr |
| Label FR | Vue infrastructure | Vue transport |
| Label IT | Vista infrastruttura | Vista trasporto |
| Label EN | Infrastructure view | Transport view |
| Short label (DE · FR · IT · EN) | Infrastruktur · Infrastructure · Infrastruttura · Infrastructure | Verkehr · Transport · Trasporto · Transport |
| Accent token | `--persp-a` `#8A4B00` (ochre, 6.8:1 on white) | `--persp-b` `#00695C` (teal, 6.6:1 on white) |
| Icon idea | Points (a track that splits) | Front of a train |

## Languages and formats

| Setting | Value |
| --- | --- |
| Supported languages | DE, FR, IT, EN |
| Default language | German (DE) |
| Date and time | `dd.mm.yyyy` and 24-hour `HH:mm`, for example 22.12.2026 14:05 |
| Numbers and currency | Apostrophe as thousands separator and point as decimal separator, for example 1'250.50. Amounts as `CHF 1'250.50`. Delays in whole minutes, for example +7 min |
| Spelling conventions | Swiss Standard German, `ss` instead of `ß` |
| Local-language summary | German “Auf einen Blick” alongside the English summary in every spec |
| Local-language terms | Swiss railway terms from the [primer glossary](domain-primer.md#glossary), for example *Trasse*, *Störung*, *Ersatzverkehr*, *Pikett* and *Disposition*. Use the official terms of the Swiss federal administration in French and Italian |

## Rules and data protection

| Setting | Value |
| --- | --- |
| Data protection law and sector rules | Federal Act on Data Protection (DSG, SR 235.1), which applies directly to AI. Railway Act (EBG, SR 742.101) and Railway Ordinance (EBV, SR 742.141.1) with the Swiss train operating rules (FDV, R 300.1–.15). Passenger Transport Act (PBG, SR 745.1) and its ordinance (VPB, SR 745.11) for passenger rights. Working Hours Act for public transport (AZG, SR 822.21) and its ordinance (AZGV, SR 822.211) for working and rest time. Dangerous goods by rail (RSD, SR 742.412) with RID. Summary and links in the [domain primer](domain-primer.md#rules-and-confidentiality). |
| Preferred official sources | [fedlex.admin.ch](https://www.fedlex.admin.ch) for law, [bav.admin.ch](https://www.bav.admin.ch) for railway safety, timetable, financing and the FDV, [edoeb.admin.ch](https://www.edoeb.admin.ch) for data protection, [admin.ch](https://www.admin.ch) for Federal Council decisions, [tvs.ch](https://www.tvs.ch) for train path allocation, [railcom.admin.ch](https://www.railcom.admin.ch/de) for network access oversight, [opentransportdata.swiss](https://opentransportdata.swiss) for public timetable and real-time data (with attribution) and [allianceswisspass.ch](https://www.allianceswisspass.ch) for industry fares and passenger rights |
| Data that must never appear, even de-identified | Real passenger journeys, tickets, travelcards, complaints or accessibility needs. Real employee rosters, qualifications, assessments, medical or disciplinary records. Real incident, dispatch, maintenance, inspection, vehicle diagnostic or dangerous-goods consignment records. Non-public details of infrastructure, security or IT systems. Credentials, access codes or security configurations. Any personal, confidential or internal material of a real organisation. Public research is context only, never fixture data. |
| Real organizations that must not be named in fixtures | No real Swiss or foreign railway companies, their subsidiaries, suppliers, shippers or customers as actors. Use fictional operators. Public authorities such as the BAV or the TVS and their laws may be named when a fixture cites a rule, never as actors in a fictional case. Real Swiss places, lines and stations may give geographic context, but every event, vehicle, roster and person attached to them is fictional, and no fixture may reproduce a real, identifiable incident. |
| Decisions AI must never make on its own | Safety or dispatch instructions. Train movements, route settings or line closures and reopenings. Release of a vehicle, track or structure after maintenance or inspection. Crew assignments that affect working-time compliance, and any employment decision about a person. Passenger compensation, refund or complaint decisions. Acceptance or rejection of a dangerous-goods consignment. Investment, funding or service-ordering decisions. Demos never connect AI output to live operational systems; a qualified person decides. |
| Demo disclaimer | For demonstration only, with synthetic data. Not for operational, safety-critical or production use. An independent demo, not affiliated with or endorsed by any railway company. |

## Access and work tracking

| Setting | Value |
| --- | --- |
| Who may sign in (HUB-011) | Only individual accounts explicitly added to the separate demo tenant and assigned the Presenter role. Applies to both UI and APIs. |
| Issue tracking | GitHub organisation issue types Feature, Task and Bug |

## Visual character

| Setting | Value |
| --- | --- |
| Presentation themes (HUB-014) | `red` (default) and `green`. Labels in DE · FR · IT · EN: RED-Modus · Mode RED · Modalità RED · RED mode and GREEN-Modus · Mode GREEN · Modalità GREEN · GREEN mode. Name modes by colour only. Use the [theme tokens](../.github/skills/frontend-design/reference.md#presentation-themes-hub-014), original artwork and shared fonts. Never associate a mode with an operator or use its assets or layouts. The switch states that the hub is independent. |
| Character | Calm, precise Swiss product design: generous space, clear hierarchy, few colours, data shown large and exact, like a well-run timetable |
| Signature | RED: signal red with white details and charcoal text. GREEN: lime with deep blue details and controls. The hub mark plus at most one accent moment per page |
| Perspective accents | `infrastructure` ochre `#8A4B00`, `transport` teal `#00695C`, the same in both themes |
| Imagery | Swiss railway landscapes, tracks, bridges, tunnels, depots and control rooms, generated or self-made. No real liveries, logos, vehicle numbers or recognisable people |
| Density | Showcase pages airy, workspace screens compact (13–15 px interface text) for presenting on a laptop |
