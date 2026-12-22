# Domain primer: Swiss railways

**Status:** Draft for review, written on 22.12.2026 from official sources. Every link was opened before it was cited.

A short introduction to Swiss railways for engineers who have never worked in them. Use case specs link here for hub-wide background and explain only their own terms in Key terms. This is background for building demos, not legal advice. Where a statement isn't backed by a source, it is marked as an assumption.

## Big picture

Swiss railway law separates two functions. An **infrastructure manager** (*Infrastrukturbetreiberin*, ISB) builds, operates and maintains the network. A **railway undertaking** (*Eisenbahnverkehrsunternehmen*, EVU) runs passenger or freight trains on it. One company can hold both functions, as integrated railways do, but the roles and their duties stay distinct [1, 2]. The Confederation finances the infrastructure through the railway infrastructure fund and four-year performance agreements, and the Confederation and the cantons order and co-finance regional passenger services [2, 3, 4]. An independent body allocates train paths, so every railway undertaking gets fair access to the network [5]. The Federal Office of Transport supervises safety, but operational safety remains primarily the companies' responsibility [6]. These two functions are the hub's two [perspectives](hub-profile.md#perspectives).

```mermaid
flowchart LR
    BAV["Federal Office of Transport (BAV)<br/>regulator and safety supervisor"]
    BIF["Railway infrastructure fund (BIF)"]
    KT["Confederation and cantons<br/>order regional services"]
    TVS["Train path allocation body (TVS)"]
    ISB["Infrastructure manager (ISB)<br/>perspective: infrastructure"]
    EVU["Railway undertaking (EVU)<br/>perspective: transport"]
    PAX["Passengers and freight customers"]
    OTD["opentransportdata.swiss"]

    BIF -->|"operation, renewal, expansion<br/>(4-year performance agreements)"| ISB
    KT -->|"compensation for planned<br/>uncovered costs"| EVU
    TVS -->|"allocates train paths"| EVU
    EVU -->|"pays the train path price<br/>(collected by the TVS)"| TVS
    ISB -->|"network-use plans<br/>and available capacity"| TVS
    BAV -.->|"safety supervision,<br/>access permits"| ISB
    BAV -.->|"safety supervision,<br/>access permits"| EVU
    EVU -->|"trains, information,<br/>compensation for delays"| PAX
    ISB -->|"timetable and real-time data"| OTD
    EVU -->|"timetable and real-time data"| OTD
```

## Who is who

| Party | Role | Perspective in this hub |
| --- | --- | --- |
| Federal Office of Transport (*Bundesamt für Verkehr*, BAV) | Federal regulator for public transport. Supervises safety through approvals, audits and risk-based inspections, issues the Swiss train operating rules (FDV), runs the timetable process and the funding of infrastructure and regional services [6, 7, 8]. | none |
| Infrastructure managers (ISB) | Operate and maintain track, points, overhead lines, stations and structures, prepare network-use plans and control train traffic from operations control centres [2, 9, 10]. | `infrastructure` |
| Railway undertakings (EVU) | Run passenger or freight trains. They need a network access permit and a safety certificate from the BAV [1, 11]. | `transport` |
| Swiss train path allocation body (*Trassenvergabestelle*, TVS) | Independent federal body that allocates train paths on the interoperable Swiss standard-gauge network, resolves conflicts between requests and collects the train path price [5, 12]. | none |
| Railway commission (RailCom) | Independent authority that ensures non-discriminatory network access [13]. | none |
| Confederation and cantons | Order regional passenger services line by line and compensate planned uncovered costs. About 1'600 lines of about 100 transport companies receive about CHF 2.2 billion a year [4]. | none |
| Alliance SwissPass | Industry association for common fares, travelcards such as the GA and Half Fare, and shared passenger information, including passenger rights [14, 15]. | none |
| opentransportdata.swiss | Open data platform for timetable, real-time and event data, operated by SBB Infrastructure on behalf of the BAV. Use requires attribution and has request limits for API access [16, 17]. | none |

## How the core processes work

### Timetable and train paths

1. The Federal Council approves the long-term network-use concept, and infrastructure managers prepare network-use plans that the BAV approves [9].
2. Cantons and transport companies develop the service pattern. The BAV has overall responsibility for the annual timetable, and the public can comment on the draft [7].
3. Railway undertakings request train paths. The TVS coordinates the requests, looks for alternatives when they conflict and, if necessary, decides by legal priority [5, 9].
4. The timetable is built for two years and comes into force on the second Sunday of December, with smaller changes in between [7]. Only very short-notice operational requests go directly between the railway undertaking and the infrastructure manager, and the TVS checks them afterwards [5].

Switzerland runs a clock-face timetable (*Taktfahrplan*): trains repeat at regular intervals with coordinated connections at hub stations [18]. A delay therefore spreads into connections quickly, which is why disruption management and passenger information matter so much.

### Operations and disruption

1. Train controllers in an operations control centre (*Betriebszentrale*) set routes and monitor traffic.
2. When a train breaks down and blocks the track, dispatchers and train controllers look for alternatives at once, call in the people responsible for track, signals or power lines, organise replacement buses if needed and inform passengers of every change [10].
3. Railway undertakings dispatch their own resources. A freight operator's dispatchers, for example, coordinate locomotives and drivers and arrange replacements or handovers [19].
4. Operators publish current disruptions, alerts and replacement services for passengers [20].

The Swiss train operating rules (*Fahrdienstvorschriften*, FDV, R 300.1–.15) set out how trains are run safely. The current edition has applied since 14.12.2025 [8]. Every demo treats safety and dispatch decisions as decisions of a qualified person (see the [hub profile](hub-profile.md#rules-and-data-protection)).

### Maintenance of infrastructure and rolling stock

- **Infrastructure:** The BAV agrees four-year performance agreements with every infrastructure manager. They set the targets for operation and renewal and how they are measured [2]. Works often need track closures and timetable changes [20].
- **Rolling stock:** Workshops maintain and repair vehicles, both in planned preventive visits and in unplanned repairs [21].

### Passengers and delay compensation

Passenger rights come from the Passenger Transport Act and its ordinance. For a delay of more than 60 minutes, passengers receive at least 25 % of the fare paid, and for more than 120 minutes at least 50 % [22]. The transport company may set a minimum payout, at most CHF 5 [22]. Alliance SwissPass explains the industry rules for passengers, including travelcards [15].

### Freight

- **Single-wagon traffic** (*Einzelwagenladungsverkehr*) collects individual wagons or groups of wagons, sorts them and distributes them again. **Complete trains** run from origin to destination [23].
- **Unaccompanied combined transport** (*Unbegleiteter kombinierter Verkehr*, UKV) carries containers, swap bodies and semitrailers by rail [24].
- Swiss policy shifts transalpine freight from road to rail. In 2025, rail carried 68.6 % of transalpine freight [25].
- Dangerous goods by rail follow the international RID rules, which the RSD applies to domestic transport too [26, 27].

## Rules and confidentiality

| Topic | Rule | Why it matters for demos |
| --- | --- | --- |
| Data protection | Federal Act on Data Protection (DSG, SR 235.1). The Federal Data Protection and Information Commissioner (EDÖB) says it applies directly to AI that processes personal data [28, 29]. | Demos use synthetic data only and never real passengers or staff (HUB-001). |
| Railway operation | Railway Act (EBG, SR 742.101) and Railway Ordinance (EBV, SR 742.141.1), with the FDV [1, 8, 30]. | AI never gives safety or dispatch instructions. A qualified person decides. |
| Network access | EBG, network access permit and safety certificate, path allocation by the TVS, oversight by RailCom [5, 11, 13]. | Timetable and capacity demos show options; allocation stays with the responsible body. |
| Passenger rights | Passenger Transport Act (PBG, SR 745.1) and Ordinance (VPB, SR 745.11) [22, 31]. | A compensation demo prepares a proposal; a person decides each claim. |
| Working time | Working Hours Act for public transport (AZG, SR 822.21) and its ordinance (AZGV, SR 822.211). They set minimum rest between duty shifts, with averages over several weeks and defined exceptions [32, 33, 34]. | A roster demo must model the rules rather than assume one number, and never assigns crews on its own. |
| Dangerous goods | Ordinance on the carriage of dangerous goods by rail and cable car (RSD, SR 742.412), with the RID [26, 27]. | A freight document demo checks and flags; a person accepts or rejects a consignment. |
| Artificial intelligence | On 12.02.2025, the Federal Council decided that Switzerland should ratify the Council of Europe convention on AI and continue sector-specific regulation, including in transport [35]. | Show transparency and human oversight in every demo (HUB-003, HUB-004). |

The protected decisions and the data that must never appear are listed in the [hub profile](hub-profile.md#rules-and-data-protection).

## Glossary

| Term | German term | Meaning |
| --- | --- | --- |
| Infrastructure manager | Infrastrukturbetreiberin (ISB) | Organisation responsible for building, operating and maintaining railway infrastructure. |
| Railway undertaking | Eisenbahnverkehrsunternehmen (EVU) | Company that runs trains on the network. |
| Train path | Trasse | The right to use network capacity for one train at a planned time. |
| Timetable year | Fahrplanjahr | The year a timetable applies, from the second Sunday of December. |
| Clock-face timetable | Taktfahrplan | Trains repeat at regular intervals with coordinated connections. |
| Network-use plan | Netznutzungsplan (NNP) | Plan that secures train paths for passenger and freight traffic on the network. |
| Operations control centre | Betriebszentrale | Centre that monitors and controls train movements. |
| Train controller | Zugverkehrsleiter, Fahrdienstleiter | Person who directs train movements. Titles and duties vary by company. |
| Dispatching | Disposition | Coordinating vehicles and staff and responding to changes in operation. |
| Train operating rules | Fahrdienstvorschriften (FDV) | The Swiss rules for running trains safely, issued by the BAV. |
| Driving staff | Lokpersonal | Staff who drive locomotives and trains. |
| On-board staff | Zugpersonal | Staff on the train who check tickets and help passengers. |
| On call | Pikett | Staff on standby to respond outside ordinary duty. Common usage. |
| Duty roster | Dienstplan | Schedule that assigns staff to duties. Common usage. |
| Rest time | Ruhezeit, Ruheschicht | Time off between duties, regulated by the AZG and AZGV. |
| Rolling stock | Rollmaterial | Trains, locomotives, coaches and wagons. |
| Train formation | Komposition | The vehicles coupled together as one train. |
| Vehicle rotation | Umlauf | The planned sequence of trips of one vehicle or train. Common usage. |
| Disruption | Störung | A fault or event that interrupts or changes normal service. |
| Replacement service | Ersatzverkehr | Alternative transport, often buses, when trains can't run. |
| Customer information | Kundeninformation | Information for passengers about services, delays and alternatives. |
| Points, switch | Weiche | Track mechanism that guides a train from one track to another. |
| Overhead line | Fahrleitung | The electric power line above the track. |
| Maintenance | Instandhaltung | Work that keeps assets usable and safe, including inspection and repair. |
| Performance agreement | Leistungsvereinbarung (LV) | Four-year agreement between the BAV and an infrastructure manager on targets and funding. |
| Railway infrastructure fund | Bahninfrastrukturfonds (BIF) | Federal fund for the operation, renewal and expansion of the infrastructure. |
| Ordering procedure | Bestellverfahren | How the Confederation and cantons order regional passenger services. |
| Compensation (public) | Abgeltung | Public payment for the planned uncovered costs of an ordered service. |
| Delay compensation | Fahrpreisentschädigung | Partial refund of the fare to a passenger after a long delay. |
| Passenger rights | Fahrgastrechte | Rules on information, refunds and compensation for passengers. |
| Half Fare, GA | Halbtax, Generalabonnement | Travelcards for discounted fares and for unlimited travel within their validity area. |
| Single-wagon traffic | Einzelwagenladungsverkehr | Freight service that collects, sorts and distributes single wagons. |
| Unaccompanied combined transport | Unbegleiteter kombinierter Verkehr (UKV) | Rail transport of containers, swap bodies and semitrailers. |
| Modal shift | Verlagerung | Moving freight, especially transalpine freight, from road to rail. |
| Train control system | ETCS | European Train Control System, the standardised train protection system that Switzerland has introduced [37]. |

## Facts

- The Swiss rail network was 5'317 km long in 2020, not counting 126 km of rack railways [18].
- BLS, for example, is responsible for a 424 km network, and about 70 million passengers travelled on its trains in 2025 [36].
- Rail carried 68.6 % of transalpine freight in 2025 [25]. That is not the share of all Swiss freight.

## Sources

1. Fedlex: [Railway Act (EBG), SR 742.101](https://www.fedlex.admin.ch/eli/cc/1958/335_341_347/de). Roles of infrastructure managers and railway undertakings, network access.
2. BAV: [Railway network](https://www.bav.admin.ch/de/eisenbahnnetz). Infrastructure managers and four-year performance agreements.
3. BAV: [Railway infrastructure fund (BIF)](https://www.bav.admin.ch/de/bahninfrastrukturfonds-bif). Financing of operation, renewal and expansion.
4. BAV: [Ordering procedure](https://www.bav.admin.ch/de/bestellverfahren). Ordering and compensation of regional passenger services.
5. TVS: [Use of train paths](https://www.tvs.ch/dienstleistungen/nutzung-von-trassen-und-zusatzleistungen/). Path allocation and conflict resolution.
6. BAV: [Phases of safety supervision](https://www.bav.admin.ch/de/die-phasen-der-sicherheitsaufsicht). Approvals, audits and inspections.
7. BAV: [Timetable process](https://www.bav.admin.ch/de/fahrplanverfahren). Responsibilities, consultation and timetable change.
8. BAV: [Swiss train operating rules (FDV)](https://www.bav.admin.ch/de/fahrdienstvorschriften-fdv). Current edition and scope.
9. BAV: [Network-use concept and plans](https://www.bav.admin.ch/de/netznutzungskonzept-und-plaene). Capacity planning and approvals.
10. BLS: [Inside the Spiez operations control centre](https://www.bls.ch/de/dienstleistungen/waehrend-der-reise/kundenmagazin-1-2017/inside-betriebszentrale-spiez). An example of disruption handling, from a 2017 customer magazine.
11. BAV: [Network access permit and safety certificate](https://www.bav.admin.ch/de/netzzugang). What a railway undertaking needs.
12. TVS: [Responsibilities and tasks](https://www.tvs.ch/uber-uns/zustandigkeit-und-aufgaben/). Network scope, path allocation and train path price.
13. RailCom: [Railway commission](https://www.railcom.admin.ch/de). Oversight of network access.
14. Alliance SwissPass: [About the Alliance SwissPass](https://www.allianceswisspass.ch/de/ueberuns/die-alliance-swisspass). Common fares and travelcards.
15. Alliance SwissPass: [Passenger rights](https://www.allianceswisspass.ch/de/informationen-ov-nutzende/Fahrgastrechte). Delay compensation for passengers.
16. opentransportdata.swiss: [Cookbook](https://opentransportdata.swiss/en/cookbook/). Data categories and access.
17. opentransportdata.swiss: [Terms of use](https://opentransportdata.swiss/en/terms-of-use/). Operator, attribution and limits.
18. BAV: [Public transport fact sheet](https://www.bav.admin.ch/dam/de/sd-web/81hdrzOKH0ac/Faktenblatt%20BAV%20%C3%B6V%20D%20V4.pdf). Network length (2020) and clock-face timetable.
19. BLS: [Dispatching at BLS Cargo](https://www.bls.ch/de/bls-inside/infrastruktur-und-mobilitaet/2026/024-disposition-bls-cargo). Locomotive and staff dispatching.
20. BLS: [Current operating situation](https://www.bls.ch/de/fahren/fahrplan/betriebslage). Disruptions, alerts, construction and replacement services.
21. BLS: [Rolling-stock maintenance](https://www.bls.ch/de/unternehmen/drittkunden/instandhaltung-rollmaterial). Workshops, planned and unplanned repairs.
22. Fedlex: [Passenger Transport Ordinance (VPB), SR 745.11](https://www.fedlex.admin.ch/eli/cc/2009/739/de), Art. 61. Delay compensation.
23. BAV: [Domestic, import and export freight](https://www.bav.admin.ch/de/rahmenbedingungen-fuer-einen-starken-export-import-und-binnengueterverkehr). Single-wagon traffic and complete trains.
24. BAV: [Rolling highway and combined transport](https://www.bav.admin.ch/de/rola-transporte-sollen-auf-der-schiene-bleiben). Unaccompanied combined transport.
25. BAV: [Transalpine freight 2025](https://www.bav.admin.ch/de/newnsb/sChqoniGA9Ubu1aBRF857). Rail share and modal shift.
26. Fedlex: [Dangerous goods by rail and cable car (RSD), SR 742.412](https://www.fedlex.admin.ch/eli/cc/2012/785/de). Applies the RID in Switzerland.
27. BAV: [Transport rules for dangerous goods](https://www.bav.admin.ch/de/transportvorschriften). RID and national rules.
28. Fedlex: [Federal Act on Data Protection (DSG), SR 235.1](https://www.fedlex.admin.ch/eli/cc/2022/491/de). Personal and sensitive personal data.
29. EDÖB: [The current data protection act applies to AI](https://www.edoeb.admin.ch/de/09112023-geltendes-dsg-ist-auf-ki-anwendbar). Statement of 09.11.2023.
30. Fedlex: [Railway Ordinance (EBV), SR 742.141.1](https://www.fedlex.admin.ch/eli/cc/1983/1902_1902_1902/de). Construction and operation of railways.
31. Fedlex: [Passenger Transport Act (PBG), SR 745.1](https://www.fedlex.admin.ch/eli/cc/2009/680/de). Passenger rights.
32. Fedlex: [Working Hours Act for public transport (AZG), SR 822.21](https://www.fedlex.admin.ch/eli/cc/1972/604_612_536/de). Working and rest time.
33. Fedlex: [Working Hours Ordinance (AZGV), SR 822.211](https://www.fedlex.admin.ch/eli/cc/2018/532/de). Rest between duty shifts and exceptions.
34. BAV: [Working Hours Act](https://www.bav.admin.ch/de/arbeitszeitgesetz). Overview and guidance.
35. Federal Council: [AI regulation: Federal Council wants to ratify the Council of Europe convention](https://www.admin.ch/de/nsb?id=104110). Press release of 12.02.2025.
36. BLS: [Annual report 2025, figures](https://www.bls.ch/de/unternehmen/ueber-uns/unternehmensportraet/geschaeftsbericht-2025/03-zahlen). Network length and passenger numbers.
37. BAV: [For safe rail traffic](https://www.bav.admin.ch/de/fuer-einen-sicheren-bahnverkehr). Train protection and ETCS.
