# UC-004: Freight document and dangerous-goods check

**Status:** Draft

**Perspectives:** Transport

**Priority:** 6/10. Envisioning: no source shows that freight dispatchers want this help, but the documents and rules are real and public (CIM Art. 7, RID 5.4.1.1.1). The audience of freight and dangerous-goods specialists is narrower than for the disruption use cases, so it ranks in the middle.

## At a glance

Nordsüd Cargo AG (NSC), a fictional freight railway, takes over international trains at the border with consignment notes in German, French and Italian, a wagon list and dangerous-goods particulars, and we assume its dispatchers compare them by hand. The demo reads synthetic scans of the notes and the wagon list, and fixed rules compare wagon numbers, masses and hazard particulars with each other and with a fictional reference table, link each finding to its box or row, and mark blank or unreadable entries instead of guessing. Goods descriptions get a labelled machine translation, and only for a consignor with findings does a language model pick a reviewed question template, which the dispatcher edits and sends outside the demo. The dispatcher, advised by the dangerous goods safety adviser, decides, and the AI accepts, rejects, releases and classifies nothing.

| | |
| --- | --- |
| **Input** | One fictional train: four to six one-page scanned CIM consignment notes (German, French or Italian, some handwriting), a one-page wagon list, and a fictional reference table of five demo dangerous goods. |
| **AI step** | Document Intelligence reads words, check boxes and table cells with page, position and confidence. Azure Translator translates goods descriptions, labelled. For each consignor with findings, gpt-5.1 picks a question type and the findings it covers. All checks are fixed rules. |
| **Output** | Findings per train with rule-generated texts, each opening its sources with the box or row highlighted. Blank, unreadable and "not checked" items are marked. Where there are findings, an editable question per consignor in DE, FR, IT or EN. |
| **Person decides** | The NSC freight dispatcher, advised by the safety adviser, decides what to ask and whether NSC forwards a consignment. The AI doesn't accept, reject, release or classify, and doesn't say which of two conflicting values is right. |
| **What we build** | A Transport view screen that loads four synthetic train cases, shows each finding next to its highlighted sources, and offers template-based questions to edit and copy. |

### Auf einen Blick (Deutsch)

Die fiktive Güterbahn Nordsüd Cargo AG (NSC) übernimmt an der Grenze internationale Züge mit Frachtbriefen auf Deutsch, Französisch und Italienisch, einer Wagenliste und Gefahrgutangaben, und wir nehmen an, dass ihre Disposition sie von Hand vergleicht. Die Demo liest synthetische Scans der Frachtbriefe und der Wagenliste, und feste Regeln vergleichen Wagennummern, Massen und Gefahrgutangaben untereinander und mit einer fiktiven Referenztabelle, verweisen bei jedem Befund auf Feld oder Zeile und markieren leere oder unleserliche Einträge, statt sie zu erraten. Warenbezeichnungen erhalten eine gekennzeichnete maschinelle Übersetzung, und nur für Absender mit Befunden wählt ein Sprachmodell eine geprüfte Vorlage für die Rückfrage, die die Disposition bearbeitet und ausserhalb der Demo versendet. Es entscheidet die Disposition, beraten von der oder dem Gefahrgutbeauftragten, und die KI nimmt nichts an, weist nichts zurück, gibt nichts frei und klassiert nichts.

| | |
| --- | --- |
| **Eingabe** | Ein fiktiver Zug: vier bis sechs einseitige, gescannte CIM-Frachtbriefe (Deutsch, Französisch oder Italienisch, teils handschriftlich), eine einseitige Wagenliste und eine fiktive Referenztabelle mit fünf Demo-Gefahrgütern. |
| **KI-Schritt** | Document Intelligence liest Wörter, Ankreuzfelder und Tabellenzellen mit Seite, Position und Konfidenz. Azure Translator übersetzt Warenbezeichnungen, gekennzeichnet. Pro Absender mit Befunden wählt gpt-5.1 eine Art der Rückfrage und die betroffenen Befunde. Alle Prüfungen sind feste Regeln. |
| **Ergebnis** | Befunde pro Zug mit regelbasierten Texten, die ihre Quellen mit markiertem Feld oder markierter Zeile öffnen. Leere, unleserliche und «nicht geprüfte» Einträge sind gekennzeichnet. Bei Befunden eine bearbeitbare Rückfrage pro Absender auf Deutsch, Französisch, Italienisch oder Englisch. |
| **Entscheidung durch Menschen** | Die Disponentin oder der Disponent Güterverkehr der NSC entscheidet, beraten von der oder dem Gefahrgutbeauftragten, was nachgefragt wird und ob die NSC eine Sendung weiterbefördert. Die KI nimmt nichts an, weist nichts zurück, gibt nichts frei, klassiert nicht und sagt nicht, welcher von zwei widersprüchlichen Werten stimmt. |
| **Was wir bauen** | Eine Ansicht «Sicht Verkehr», die vier synthetische Zugsfälle lädt, jeden Befund neben seinen markierten Quellen zeigt und vorlagenbasierte Rückfragen zum Bearbeiten und Kopieren anbietet. |

## Key terms

Hub-wide terms are also explained in the [domain primer](../docs/domain-primer.md). Identifiers called "demo" are invented and visibly not real.

| Term | Meaning |
| --- | --- |
| Consignment note (Frachtbrief, lettre de voiture, lettera di vettura), wagon list (Wagenliste) | Uniform CIM document that confirms and evidences the contract of international rail carriage of goods but isn't the contract itself (CIM Art. 6 and 12). One per wagon unless agreed otherwise. Its numbered fields are boxes (Feld, case). A consignment (Sendung, envoi, spedizione) is the goods sent under one note. The wagon list is the handing-over carrier's list of the train's wagons. |
| Taking over (Übernahme, box 16), handover (Übergabe) | Place, date and hour the carrier took over the goods at origin, shown but not compared. The handover is the later passing of the train at the border from the handing-over to the taking-over carrier. |
| Consignment alias (Demo-Alias, box 62) | Box 62 holds a composite consignment identification of codes, number and check digit. Fixtures use aliases such as VS-0451 instead. |
| Gross mass (Bruttomasse, box 25), NHM (box 24) | Mass including packaging in kg, or a quantity expressed otherwise (CIM Art. 7). NHM, the Harmonised Commodity Nomenclature (Nomenclature harmonisée des marchandises), is a goods code, not checked. |
| Dangerous-goods particulars (Gefahrgutangaben), goods entry | The entries RID 5.4.1.1.1 requires on the transport document for each dangerous good, in box 21. The goods entry is the one description per note the demo parses (demo convention). |
| UN number, demo UN number | Four-digit number from the United Nations Model Regulations, written "UN 1234". UN 9901 to 9905 are invented, always shown as "UN 9901 (demo ID)", and aren't RID entries. |
| Proper shipping name, class, labels, packing group (PG) | Official RID name (the demo invents names such as VALDORIN). Hazard class, for example 3 flammable liquids, and label numbers, a subsidiary label in brackets as in 3 (6.1). Packing group I, II or III where assigned. Gases have none. |
| Hazard identification number (Nummer zur Kennzeichnung der Gefahr, Gefahrnummer; HIN) | Two or three digits above the UN number on the orange-coloured plate, prescribed among others on tank wagons (Kesselwagen) and bulk wagons (RID 5.3.2.1.1). They precede "UN" on the document only then, so the demo treats them as not applicable for packages (Versandstücke) such as drums. 33 means highly flammable liquid, 336 adds toxic. |
| Wagon number (Wagennummer; European Vehicle Number; formerly UIC number) | Twelve digits: interoperability code, country of registration (digits 3–4), technical characteristics, serial number, and a check digit computed from digits 1–11 (UTP Marking §9). Required on the note for a full wagon load (CIM Art. 7). |
| Demo wagon identifier (DEMO-NSC …) | "DEMO-NSC" plus twelve digits with country code 00, which the UTP Marking §10 list assigns to no country, so it can't identify a real wagon. |
| Finding, information item (Befund, Hinweis) | A discrepancy found by a rule, with a rule-generated text (regelbasiert), and an item shown without a finding. |
| Field states; not checked, not applicable | Read, blank, unreadable or unparseable (processing step 4). A check that couldn't run on usable values, and a particular the demo convention doesn't require. Neither means "no problem". |
| Clarification question (Rückfrage), template (Vorlage) | The question to the consignor, sent outside the demo, rendered from a reviewed, localised template. |
| Freight dispatcher (Disponentin or Disponent Güterverkehr; team: Disposition) | NSC employee who takes over the train papers and decides on forwarding (Weiterbeförderung). |
| Dangerous goods safety adviser (Gefahrgutbeauftragte or Gefahrgutbeauftragter) | Person who monitors dangerous-goods compliance and advises the company. Companies involved must appoint one (GGBV Art. 4, RID 1.8.3) unless exempt under GGBV Art. 5. |
| Consignor, consignee, carrier (Absender, Empfänger, Beförderer; expéditeur, destinataire; mittente, destinatario) | The company that sends the goods, fills in the note and is liable for its entries (CIM Art. 8), the one that receives them, and the railway undertaking that carries them. |
| COTIF, CIM, RID, OTIF | Convention concerning International Carriage by Rail (Convention relative aux transports internationaux ferroviaires, SR 0.742.403.12). Its Appendix B, CIM (Règles uniformes concernant le contrat de transport international ferroviaire des marchandises), holds the rules for the contract of carriage of goods, and Appendix C, RID (Règlement concernant le transport international ferroviaire des marchandises dangereuses), the rules for dangerous goods. OTIF, the Intergovernmental Organisation for International Carriage by Rail, publishes them. |
| UTP Marking, UIC | OTIF Uniform Technical Prescription on vehicle numbers and markings. UIC is the International Union of Railways (Union internationale des chemins de fer). |
| CIT, GLV-CIM | International Rail Transport Committee (Comité international des transports ferroviaires), an association of carriers, and its CIM Consignment Note Manual (Guide lettre de voiture CIM). |
| RSD, GGBV, BAV, SR | Ordinance on the Carriage of Dangerous Goods by Rail and Cableway (Verordnung über die Beförderung gefährlicher Güter mit Eisenbahnen und Seilbahnen, SR 742.412), which also applies RID to Swiss domestic traffic. Ordinance on dangerous goods safety advisers (Gefahrgutbeauftragtenverordnung, SR 741.622). Federal Office of Transport (Bundesamt für Verkehr). SR is the Classified Compilation of Swiss federal law. |
| Reference table, box map (derived for the demo) | Five fictional goods with no RID data, and fixed polygons of the note boxes and wagon-list columns. |
| Document Intelligence Layout, confidence, polygon | Azure prebuilt model returning words, check boxes (selection marks) and table cells with page, polygon (outline on the page) and, for words and marks, a confidence from 0 to 1. |
| gpt-5.1, structured outputs, Azure Translator | Language model in Switzerland North ([decision 0005](../docs/decisions/0005-switzerland-north-and-ai-services.md)) whose answer follows a JSON schema, and the Azure translation service. |
| EDI; DE, FR, IT, EN | Electronic data interchange, in which CIM allows electronic notes. The hub's language codes. |
| Fictional companies and places | Nordsüd Cargo AG (NSC) takes over the train from its Italian partner Merci Valdora S.p.A. at Terminal Valdora Sud. Polimeri Ventaro (polymers), Marmi and Cave Orvasca (marble, quarries), Brunnwil Kunststoffe (plastics), Matériaux Lacrêt (building materials). Lacrêt and Brunnwil are in Switzerland, Ventaro and Orvasca in Italy. AG, SA, S.p.A. and S.r.l. are company forms. |
| Transport view (Sicht Verkehr) | The hub's Transport perspective, with its shared label, train-front icon and teal colour. |

## Actors and data

### Actors

All companies and people are fictional.

| Actor | Organisation | Role in this process | In the demo |
| --- | --- | --- | --- |
| Consignors, for example Polimeri Ventaro S.p.A. | Fictional companies in Italy | Fill in one note per wagon, including the RID particulars, and are liable for their entries (CIM Art. 8). | Their scans are the input. |
| Handover staff | Merci Valdora S.p.A., handing-over carrier | Hand over wagons, notes and wagon list at Terminal Valdora Sud. | Their wagon list is an input. |
| Nadia Rüegg, freight dispatcher | NSC | In NSC's fictional workflow, reviews the papers at the border, asks for clarification and decides whether NSC forwards each consignment. | Main user of the screen. |
| Luca Cattaneo, dangerous goods safety adviser | NSC | Advises on hazard findings and monitors NSC's procedures for identifying dangerous goods (GGBV Art. 11). | Reviews hazard findings on the same screen. |
| Consignees, for example Brunnwil Kunststoffe AG | Fictional companies in Switzerland | Receive the goods. | Not shown. |

### Documents and data

Boxes follow the GLV-CIM. The scan layout is derived for the demo, and each scan carries the banner "SYNTHETIC – demo identifiers, not real" in its language. RID 5.4.1.4.1 requires English, French or German among the languages of the completed entries unless the states involved agree otherwise. The demo doesn't check this, but fixture notes add a German or French equivalent line below an Italian entry. The bilingual printed headings say nothing about the language of the entries.

| Item | Format | From, to | Content |
| --- | --- | --- | --- |
| CIM consignment note | Scanned PDF, one page per note, one note per wagon | Consignor to carriers | Boxes 1 consignor, 4 consignee, 16 taking over, 18 wagon number, 21 description of the goods (one goods entry), 23 RID box, 24 NHM, 25 gross mass, 29 place and date made out, 62 consignment identification. |
| Wagon list | Scanned PDF, one page (layout derived for the demo) | Merci Valdora to NSC | Per wagon: row, wagon number, consignment alias, load mass in kg, HIN and UN number, destination. |
| Reference data (derived for the demo) | JSON in code | Code | The five fictional entries, the RID 5.3.2.3.2 meaning of each HIN used, the sentinel country code and the thresholds. |
| Findings and information items | JSON, shown on screen | Demo to dispatcher | Rule, rule-generated text, consignor, and compared values with state and source location. |
| Clarification question | Editable text | Demo to dispatcher | Per consignor with findings: intent, cited finding IDs, and the text rendered from the template. |

```mermaid
erDiagram
  TRAIN ||--|| WAGON_LIST : "handed over with"
  TRAIN ||--|{ CONSIGNMENT_NOTE : "carries"
  WAGON_LIST ||--|{ WAGON_LIST_ROW : "lists"
  CONSIGNMENT_NOTE |o--o| WAGON_LIST_ROW : "paired by usable wagon number"
  CONSIGNMENT_NOTE ||--o| GOODS_ENTRY : "box 21 holds at most one"
  GOODS_ENTRY }o--o| REFERENCE_ENTRY : "looked up by demo UN number"
  CONSIGNMENT_NOTE ||--|{ EXTRACTED_FIELD : "yields"
  WAGON_LIST_ROW ||--|{ EXTRACTED_FIELD : "yields"
  FINDING }o--|{ EXTRACTED_FIELD : "compares"
  CLARIFICATION_QUESTION }o--|{ FINDING : "cites, same consignor only"
  CLARIFICATION_QUESTION }o--|| TEMPLATE : "rendered from"
  EXTRACTED_FIELD {
    string box "box number, or row and column"
    string state "read, blank, unreadable, unparseable"
    string value "only when read"
    float confidence "lowest word confidence in the box"
    int page
    string polygon
  }
```

## Workflow and value

- **Audience and setting:** freight dispatchers and dangerous goods safety advisers of a freight railway undertaking that takes over international trains at the border.
- **Current workflow and problem:** in NSC's fictional workflow, the dispatcher reviews the documents when NSC takes over a train at the border, as NSC's own working practice. This is neither a prescribed repetition of the departure checks nor a personal statutory duty of the dispatcher, and whether real taking-over carriers do it is an assumption to validate. Friction, also assumed: notes in three languages, 12-digit numbers compared by eye, hazard data that needs specialist knowledge, and little time before the train leaves.
- **Real rules behind it:** CIM Art. 7 lists the particulars of a note, including the wagon number for full wagon loads and the gross mass or a quantity expressed otherwise. RID 5.4.1.1.1 sets the dangerous-goods particulars and their order. RID 1.4.2.2.1 obliges the carrier taking over dangerous goods at the point of departure to check, among other things from the documents and by a visual inspection, that the consignor provided all RID information. Under 1.4.2.2.3 it mustn't forward the consignment until an infringement found there is rectified, and 1.4.2.2.4 requires halting a consignment as soon as possible when a safety-jeopardising infringement is found en route. CIM Art. 11 lets the carrier examine whether the consignment matches the note. The demo's comparisons are document-only and derived for the demo.
- **Expected benefit:** the dispatcher sees discrepancies with their exact sources in one place, sees what couldn't be read or checked, and gets a ready question. We would ask dispatchers and safety advisers after a demo run whether these are the findings they would look for and whether the source links speed up verifying them. We don't claim time savings or accuracy.

## Process flow

### Today, without AI

```mermaid
sequenceDiagram
  participant Consignor as Consignor (fictional)
  participant Handover as Merci Valdora handover staff
  participant Dispatcher as NSC freight dispatcher
  participant Adviser as NSC dangerous goods safety adviser
  Consignor->>Handover: Consignment note per wagon (Person)
  Handover->>Dispatcher: Train, notes and wagon list at the border (Person)
  Dispatcher->>Dispatcher: Compares notes and list by eye (Person, assumption)
  Dispatcher->>Adviser: Asks about unclear hazard data (Person)
  Adviser-->>Dispatcher: Advice (Person)
  Dispatcher->>Consignor: Clarification question by phone or e-mail (Person)
  Consignor-->>Dispatcher: Confirmed or corrected entries (Person)
  Dispatcher->>Dispatcher: Decides whether NSC forwards the consignment (Person)
```

1. **Person:** the consignor fills in a note per wagon (GLV-CIM point 4), with the RID particulars in box 21 and a cross in box 23. The carrier's departure checks happen at origin.
2. **Person:** Merci Valdora hands over train, notes and wagon list at Terminal Valdora Sud, as paper, PDF or electronic data (assumption to validate).
3. **Person:** the dispatcher compares notes, wagon list and hazard particulars by eye. Friction (assumption to validate): notes in three languages, 12-digit numbers compared by eye, and little time before the train leaves.
4. **Person:** for unclear hazard data, the dispatcher asks the safety adviser. Friction (assumption): the adviser may not be on site.
5. **Person:** the dispatcher asks the consignor, directly or through the handing-over carrier. Friction (assumption): often in another language.
6. **Person:** the dispatcher decides whether NSC forwards the consignment now or after clarification.

### With the demo

```mermaid
flowchart TB
  subgraph handover["Merci Valdora"]
    A1["Hands over scans of notes and wagon list"]
  end
  subgraph demo["Demo, synthetic data only"]
    B1["Read words, check boxes and table cells with location and confidence (AI)"]:::ai
    B2["Assign to boxes and set state: read, blank, unreadable, unparseable (Rule)"]:::rule
    B3["Check wagon numbers, pair notes and rows, compare mass, UN and HIN (Rule)"]:::rule
    B4["Parse goods entry, check RID box, compare with fictional reference table (Rule)"]:::rule
    B5["Translate readable goods descriptions, labelled (AI)"]:::ai
    B6["Pick question intent and finding IDs per consignor with findings (AI)"]:::ai
    B7["Validate, then render reviewed template from verified values (Rule)"]:::rule
  end
  subgraph dispatcher["NSC freight dispatcher"]
    C1["Reviews each finding at its sources (Person)"]:::person
    C2["Edits and copies the question, sends it outside the demo (Person)"]:::person
    C3["Decides whether NSC forwards the consignment (Person)"]:::person
  end
  subgraph adviser["NSC dangerous goods safety adviser"]
    D1["Advises on hazard findings (Person)"]:::person
  end
  A1 --> B1 --> B2 --> B3 --> B4 --> B6 --> B7 --> C1
  B2 --> B5 --> C1
  C1 --> D1 --> C3
  C1 --> C2 --> C3
  classDef ai fill:#E0F2F1,stroke:#00695C,stroke-width:2px
  classDef rule fill:#F5F5F5,stroke:#616161
  classDef person fill:#FFF8E1,stroke:#8A4B00
```

Extraction, translation and the question intent are AI. Findings come from fixed rules and question texts from reviewed templates. Reviewing, asking and deciding stay with people.

## Inputs, processing, and outputs

### Input

A case is a train: one PDF per note, one PDF wagon list, and case metadata (train number, handover place, date and time). Notes are A4 scans at 200 to 300 dots per inch, with printed and some handwritten entries. The excerpts below are demo conventions, not compliance guidance and not a copy of the CIT form.

Note VS-0451 of Case A (German, excerpt, layout derived for the demo):

```text
SYNTHETISCH – DEMO-IDs, NICHT REAL          CIM-Frachtbrief / Lettre de voiture CIM
62  Sendung (Demo-Alias):  VS-0451
1   Absender:      Polimeri Ventaro S.p.A., Via dei Tigli 4, Ventaro (Italien)
4   Empfänger:     Brunnwil Kunststoffe AG, Industriestrasse 12, Brunnwil
16  Übernahme:     Ventaro, 11.01.2027, 18 Uhr
18  Wagennummer:   DEMO-NSC 33 00 7912 214-0
21  Bezeichnung des Gutes:  1 Kesselwagen
                   336, UN 9901 VALDORIN, 3, II
23  RID:           [x]
25  Masse:         61480 kg
29  Ventaro, 11.01.2027
```

Wagon list of train 47312 (excerpt, layout derived for the demo):

| Row | Wagon number | Consignment alias | Load mass (kg) | HIN / UN | Destination |
| --- | --- | --- | --- | --- | --- |
| 1 | DEMO-NSC 33 00 7912 214-0 | VS-0451 | 61'480 | 33 / UN 9901 | Brunnwil |
| 6 | DEMO-NSC 31 00 5961 052-0 | VS-0456 | 49'020 | – | Lacrêt |

Reference table (fictional and derived for the demo, all UN numbers are demo IDs):

| UN number | Proper shipping name | Class | Labels | Packing group | HIN |
| --- | --- | --- | --- | --- | --- |
| UN 9901 | VALDORIN | 3 | 3 | II | 33 |
| UN 9902 | SEEWILAT | 8 | 8 | III | 80 |
| UN 9903 | BRUNNGAS | 2 | 2.1 | none | 23 |
| UN 9904 | FELSBACHIN | 6.1 | 6.1 | II | 60 |
| UN 9905 | TALMATTOL | 3 | 3 (6.1) | II | 336 |

HIN meanings come from RID 5.3.2.3.2, for example 33 "highly flammable liquid (flash-point below 23 °C)" and 336 "highly flammable liquid, toxic". They are stored in English with their source and shown in other languages as labelled machine translation.

### Processing

1. **Rule:** the presenter loads one of the four synthetic cases. Nothing comes from real systems.
2. **AI:** the Document Intelligence Layout model returns words with confidence, the box 23 check box as a selection mark with state and confidence, and the wagon-list table cells, each with page and polygon.
3. **Rule:** the box map assigns words and marks to note boxes, and cells to wagon-list columns.
4. **Rule:** set each field's state. An empty extraction result alone doesn't make a box blank. **Blank:** no words or marks in the box, and a fixed ink check on its crop (derived for the demo) finds it empty, giving a "missing" finding for mandatory boxes 18, 21, 25 and 62, shown with the crop. **Unreadable:** a word confidence below 0.80 (derived for the demo, configurable), no field or word confidence at all, competing values such as a struck-through entry and a correction, or no words although the crop isn't clearly empty. **Unparseable:** read, but not in the expected pattern. Unreadable boxes go to manual review: the screen shows only the cropped image, every check that depends on them shows "not checked", and their text is never shown, compared, translated or used in a question. No step searches for digits that would pass a check.
5. **Rule:** a wagon number that isn't "DEMO-NSC" plus twelve digits with country code 00, or whose check digit fails UTP Marking §9, is a finding. Only a read, valid number is a usable key.
6. **Rule:** pair notes and rows (derived for the demo):
   - **Pair:** a usable key found exactly once on the notes and once on the list.
   - **Duplicate:** a usable key on more than one note or row is a finding. Nothing pairs on it, and its dependent checks show "not checked".
   - **Unusable key on the other side:** if any note has an unusable key, each unpaired row becomes an information item, "Row N not matched. Match not checked, because K wagon number(s) on the notes couldn't be used", and vice versa. This doesn't say a note is missing.
   - **Same alias:** otherwise, exactly one unpaired note and one unpaired row with the same readable alias form one grouped finding showing both sides, with mass and hazard "not checked". The demo never pairs on the alias.
   - **Rest:** each other unpaired note or row is its own finding.
7. **Rule:** per pair, a box 25 mass more than 100 kg from the list's load mass is a finding (demo convention, not a compliance threshold), and a quantity in other units is "not checked". The list's UN number and HIN are compared with the goods entry.
8. **Rule:** parse box 21 (demo convention, one goods entry per note): optional HIN, "UN" and four digits, name, labels, optional packing group, in the RID 5.4.1.1.1 order.
   - A second line with the same UN number is a language equivalent, not a second good, and a compared value that differs between the lines is a finding.
   - Two different UN numbers, text outside the pattern, or the RID 2027 transitional statement give "not checked", never "no dangerous goods declared".
   - **HIN:** expected only for a tank wagon whose reference entry has one, otherwise "not applicable". A stated HIN is always compared. **Packing group:** "not applicable" when the reference entry has none, and one stated anyway is a finding.
   - Packages, total quantity and other RID particulars aren't checked.
9. **Rule:** a UN number in box 21 needs a crossed RID box, and vice versa. With neither, the screen says "no UN number recognised and RID box not crossed", never "no dangerous goods".
10. **Rule:** compare name, labels, packing group and HIN with the reference entry for the demo UN number, and attach the RID 5.3.2.3.2 meaning of each HIN involved.
11. **AI:** Azure Translator translates readable goods descriptions, labelled "machine translation". Checks use the original only.
12. **AI:** per consignor with findings, gpt-5.1 sees only that consignor's findings and returns, through structured outputs, an intent (confirm hazard particulars, confirm wagon number, supply a missing entry, confirm mass) and the finding IDs it covers. No free text.
13. **Rule:** the code checks that the intent is known and every ID exists, belongs to this consignor and fits the intent, then renders the reviewed template in the selected language with "read" values only and demo identifiers labelled. Otherwise the screen says "No AI draft. Write the question yourself." and offers nothing to copy.
14. **Person:** the dispatcher checks each finding at its sources, consults the safety adviser on hazard findings, edits and sends the question outside the demo, and decides there whether NSC forwards the consignment.

Candidate Azure building blocks, to confirm against current documentation before implementation:

- **Baseline:** Document Intelligence prebuilt Layout in Switzerland North ([decision 0005](../docs/decisions/0005-switzerland-north-and-ai-services.md)) with the box map, so no HUB-015 exception. An extraction spike on the fixtures in Stage 2 (implementation plan) first confirms page, polygon and usable confidence for words in boxes, wagon-list cells and the box 23 check box, and that the Case C box comes out unreadable.
- **Off-region fallbacks only:** Azure Content Understanding and custom neural model training, neither offered in Switzerland North, each usable only with a [HUB-015](../docs/hub-requirements.md#hub-015-switzerland-first) exception agreed in the implementation plan. If the spike fails and no exception is agreed, the scope is narrowed, for example by dropping the handwritten entries or the boxes the spike can't read, and this spec is updated. Extraction never silently switches regions.
- **gpt-5.1** (Standard deployment) with structured outputs, and **Azure Translator**, both in Switzerland North.
- Checks, templates, reference table, HIN meanings, sentinel and thresholds live in code and configuration, never in a prompt.

### Output

The screen shows the train header, findings and information items, and a document viewer. A fixed footer, shown in every case and also when findings appear, says the demo only compares documents and isn't a RID compliance check, and names the freight dispatcher as the person who reviews and decides, advised by the safety adviser on hazard findings. Selecting a finding opens every compared source: the note page with the box highlighted, the wagon-list page with row and cell highlighted, or the reference entry. Extracted values stay in the document's language, everything else follows the selected language. Case A in German, with "[Zugfront]" for the shared Transport icon:

```text
+-- [Zugfront] Sicht Verkehr ----- Synthetische Daten. KI-Ergebnisse prüfen. -----+
| Zug 47312 (fiktiv)  Terminal Valdora Sud  Übergabe 12.01.2027 04:50  [DE v]     |
| 6 Frachtbriefe  6 Zeilen Wagenliste  2 Befunde  0 unleserlich  0 Hinweise       |
+----------------------------------------+----------------------------------------+
| F1 VS-0451  Gefahrnummer: Frachtbrief  | Frachtbrief VS-0451, Seite 1, Feld 21  |
|    336, Wagenliste 33, Referenz 33     | «336, UN 9901 VALDORIN, 3, II»         |
|    [regelbasiert]                      | Wagenliste Seite 1, Zeile 1, Spalte    |
| F2 VS-0456  Wagennummer im Frachtbrief |  Gefahrnummer/UN: «33 / UN 9901»       |
|    nicht in der Wagenliste, Zeile 6    | Referenz: UN 9901 (Demo-ID), 33        |
|    mit gleichem Demo-Alias, nicht      | RID 5.3.2.3.2 zu 33 und 336            |
|    zugeordnet  [regelbasiert]          |  [maschinelle Übersetzung]             |
| Ohne Befund: 4 Frachtbriefe            |                                        |
+----------------------------------------+----------------------------------------+
| [KI-Entwurf, Vorlage: Polimeri Ventaro]  [KI-Entwurf, Vorlage: Marmi Orvasca]   |
| Nur Dokumentvergleich, keine Konformitätsprüfung nach RID.                      |
| Es prüft und entscheidet die Disposition Güterverkehr, bei Gefahrgutbefunden    |
| beraten von der oder dem Gefahrgutbeauftragten.                                 |
+---------------------------------------------------------------------------------+
```

Each compared value carries its provenance, as in this excerpt of F1:

```json
{"id": "F1", "rule": "hin_differs", "consignor": "Polimeri Ventaro S.p.A.", "text": "rule-generated",
 "values": [
  {"from": "note VS-0451", "box": 21, "value": "336", "state": "read", "page": 1, "polygon": [0.62, 4.10, 3.95, 4.10, 3.95, 4.34, 0.62, 4.34], "confidence": 0.97},
  {"from": "wagon list 47312", "row": 1, "column": "HIN / UN", "value": "33 / UN 9901", "state": "read", "page": 1, "polygon": [5.10, 2.31, 6.20, 2.31, 6.20, 2.52, 5.10, 2.52], "confidence": 0.98},
  {"from": "reference table v1", "entry": "UN 9901 (demo ID)", "value": "33"}]}
```

## Worked example

**Case A, two findings.** On 12.01.2027 at 04:50, Merci Valdora hands over NSC train 47312 at Terminal Valdora Sud: six wagons, three of them tank wagons, and six notes, two each in German, French and Italian. Nadia Rüegg opens the case in German.

1. All boxes are read with a confidence of at least 0.80. Nothing is blank or unreadable.
2. All twelve wagon numbers are valid demo identifiers, and five notes pair with a row. Note VS-0456 (French, from Marmi Orvasca S.r.l. to Matériaux Lacrêt SA) names DEMO-NSC 31 00 5961 118-9, while row 6, unpaired, names DEMO-NSC 31 00 5961 052-0 with the same alias. No key is unusable, so they form the grouped finding F2. Neither number is called right, and mass and hazard for VS-0456 show "not checked".
3. The five paired masses agree within 100 kg, and every RID box agrees with its box 21.
4. Note VS-0451 states "336, UN 9901 VALDORIN, 3, II", while the reference table and row 1 give HIN 33 for UN 9901 (demo ID), and everything else matches. F1 shows the three values with sources and both meanings: 336 adds "toxic", but the stated labels are 3 only.
5. Per consignor, gpt-5.1 returns an intent and finding IDs, and the code validates them and renders the template. To Polimeri Ventaro S.p.A.:

   > Betreff: Rückfrage zur Sendung VS-0451 (Demo-Alias), Zug 47312 (fiktiv), Übergabe 12.01.2027
   >
   > Guten Tag. Im Frachtbrief der Sendung VS-0451, Wagen DEMO-NSC 33 00 7912 214-0, steht in Feld 21 zu UN 9901 (Demo-ID) die Nummer zur Kennzeichnung der Gefahr 336. In der Wagenliste steht 33. Bitte prüfen Sie die Gefahrgutangaben und teilen Sie uns die zutreffenden Angaben mit (Befund F1). Freundliche Grüsse

6. Nadia asks Luca Cattaneo about F1, then edits and sends the question outside the demo. There she decides that NSC won't forward VS-0451 until the consignor answers, and has the wagon number of VS-0456 read on the wagon. The demo records neither decision.

**Case B, nothing found.** Train 47318 has five notes and a matching list: a tank wagon with UN 9905 (demo ID), HIN 336 and labels 3 (6.1); a gas tank wagon with UN 9903 (demo ID) and HIN 23, packing group "not applicable"; drums of UN 9904 (demo ID), HIN "not applicable"; and two notes without RID particulars. The screen says "No discrepancies found by the demo checks — not a compliance or forwarding decision." and offers no question.

**Case C, unreadable and blank.** Train 47316 has four notes and four rows.

- **Unreadable:** box 18 of the Italian note VS-0471 has a printed wagon number struck through and a smudged handwritten correction. With competing values and a word confidence of 0.41, F1 marks it "unreadable" and shows only the cropped box.
- **Blank:** box 25 of the German note VS-0473 is empty, so F2 reports "mandatory box 25 blank", and its mass comparison shows "not checked".
- **Unmatched row:** because one note's wagon number is unusable, row 3 (DEMO-NSC 31 00 6915 263-8) is an information item: "Row 3 not matched. Match not checked, because 1 wagon number on the notes couldn't be used." It isn't called a missing note or paired with VS-0471.

In Italian, the questions ask Cave Orvasca S.r.l. to confirm the wagon number of VS-0471 and Polimeri Ventaro S.p.A. for the gross mass of VS-0473.

**Case D, rule findings only.** Train 47320 has five notes and five rows.

- **Check digit:** the French note VS-0482 states DEMO-NSC 33 00 7912 545-9, but digits 1–11 give 7, so F1 reads "stated check digit 9, computed 7". Pairing and mass for VS-0482 show "not checked", and row 4 (DEMO-NSC 33 00 7912 455-9) is an information item, as in Case C.
- **Mass:** the German note VS-0483 pairs with row 5 but states 59'800 kg against 58'900 kg. F2 shows the 900 kg difference, above the 100 kg demo tolerance, without saying which value is right.

## Demo scope

- **Scenario:**
  1. Open UC-004 in the Transport view in German and load Case A. Select F1 and F2 to see their highlighted sources side by side.
  2. Edit and copy the question to Polimeri Ventaro, replay the invalid model output for Marmi Orvasca to show the manual handover, then switch to French, Italian and English with the case open.
  3. Load Case B (nothing found), then Case C (unreadable, blank, "not checked", an information item), and optionally Case D.
- **AI contribution:** the AI extracts text, check boxes and table cells with location and confidence, translates goods descriptions (labelled), and picks the question intent per consignor. It must not accept, reject, hold, forward or release a consignment, classify goods, decide which of two values is right, fill an unreadable or blank value, write free question text, cite another consignor's finding, or send anything.
- **Human oversight and limitations:**
  - **Who reviews:** the freight dispatcher verifies every finding and decides on forwarding, and the safety adviser reviews hazard findings.
  - **Document-only:** the demo covers none of the carrier's departure checks (RID 1.4.2.2.1), the visual inspection (placards, plates, leaks, overload), loading prohibitions, instructions in writing, packages, total quantity or other RID 5.4.1.1.1 particulars, special provisions, the language rule, real RID data, customs, the NHM code, or the box 16 date and hour.
  - **Out of scope:** wagon damage photos and freight handover forecasting (see Critique).
- **Legal edition:** the cases are set in January 2027 under RID 2027, which the RSD applies from 01.01.2027. RID 2027 1.6.1.1 still allows carriage under the RID applicable up to 31.12.2026 until 30.06.2027, with the 5.4.1.1.12 statement. The fixtures don't use this, and a note with that statement shows "not checked".
- **Demo acceptance criteria:**
  - **Sources ([HUB-004](../docs/hub-requirements.md#hub-004-source-linked-ai-findings)):** every value in a finding or information item opens its page with box, row or cell highlighted, or its reference entry. Click through both sides of F1 (box 21, the HIN/UN cell of row 1, UN 9901 in the reference table) and F2 (boxes 18 and 62 of VS-0456, the wagon-number and alias cells of row 6) in Case A, and the list-only row 3 in Case C.
  - **Not invented:** in Case C, box 18 of VS-0471 is unreadable and sent to manual review with the cropped image only and no reading anywhere, including the findings JSON, and box 25 of VS-0473 is blank, shown with its crop, with dependent checks "not checked".
  - **Counts:** A exactly F1 (HIN) and the grouped F2. B no findings, the clean-case sentence and no question. C exactly F1 (unreadable) and F2 (blank) plus one information item. D exactly F1 (check digit 9, computed 7) and F2 (900 kg) plus one information item.
  - **Perspective and notices:** every screen shows the shared Transport label, icon and colour ([HUB-006](../docs/hub-requirements.md#hub-006-visible-perspective)), the demo notice ([HUB-002](../docs/hub-requirements.md#hub-002-demo-notice-on-every-screen)) and that AI output needs review ([HUB-003](../docs/hub-requirements.md#hub-003-ai-output-is-decision-support)). Finding texts are labelled rule-generated, translations machine translation, questions AI-assisted drafts from a template.
  - **Language ([HUB-005](../docs/hub-requirements.md#hub-005-supported-languages)):** with Case A open, switching DE, FR, IT and EN keeps the case, finding IDs and source values unchanged, while labels, rule-generated texts, translations and questions change. The German screen shows no English labels.
  - **Reviewing role and limits:** in all four cases and languages, the footer names the freight dispatcher as the person who reviews and decides, advised by the safety adviser on hazard findings, and says the demo only compares documents and isn't a RID compliance check, also in Cases A, C and D, where findings appear.
  - **Questions:** each cites only its consignor's findings and verified values, with demo identifiers labelled. No question in the four cases and languages states acceptance, rejection, holding, release or safety, or names a value as correct.
  - **Edit and copy:** in Case A, the dispatcher edits the Polimeri Ventaro draft on screen and copies it, and pasting elsewhere gives the edited text. The demo sends nothing and records no decision.
  - **Manual handover:** replaying the recorded invalid model output for Marmi Orvasca in Case A shows "No AI draft. Write the question yourself." in the selected language and offers no draft text to copy, while the Polimeri Ventaro draft and all findings stay unchanged.
  - **Supporting unit tests, not a substitute for the checks above:** no field or word confidence, or a crop with ink but no words, gives "unreadable"; an unparseable box 21 gives "not checked", never "no dangerous goods"; an unknown intent or finding ID, or another consignor's finding, yields no copyable AI draft; and the check digit is 8 for 33 84 4796 100 and 0 for 31 51 3320 198 (UTP Marking §9 examples, in no fixture or screen).
  - **No decision actions and no rules in prompts:** no screen offers an accept, reject, hold, forward or release action, and changing the reference table changes the hazard findings without changing a prompt.

## Synthetic data to prepare

All in `data/synthetic/uc-004/`. Every name, train number, alias, wagon identifier and UN number is fictional and visibly marked as demo. Case values are in the worked example.

| Case | Purpose | Key content |
| --- | --- | --- |
| A: train 47312 | The main path. | Six notes (2 DE, 2 FR, 2 IT, Italian entries with a German or French equivalent line), a six-row list, three tank wagons, and a recorded invalid model output for Marmi Orvasca to replay the manual handover. |
| B: train 47318 | The demo finds nothing. | Five notes and a matching list, with a subsidiary label, a "not applicable" packing group and a "not applicable" HIN. |
| C: train 47316 | Mark instead of guess. | Four notes with a struck-through, smudged box 18, a blank box 25 and an unpaired row. |
| D: train 47320 | Check digit and mass. | Five notes with a transposed wagon number keeping its old check digit, and a mass difference above the tolerance. |
| Reference data and box map | Drive the checks. | The five-entry table, the RID 2027 meanings of HIN 23, 33, 60, 80 and 336 with source, the sentinel 00, thresholds, and box and column polygons. |
| Unit-test fixtures, not shown | Edge cases. | Two goods entries in one box, equivalents with different UN numbers, an unparseable entry with the RID box crossed, the transitional statement, a duplicate wagon number, two unpaired rows sharing an alias, a field without confidence, a box with faint ink but no words, a non-demo wagon number, invalid model outputs, and questions in four languages. |

## Implementation links

- Workshop: [Workshop 1, idea 15](../workshops/2026-12-22-swiss-rail-discovery/envisioning.md#15-freight-documents-and-dangerous-goods), and the freight story in [What to reuse, story 5](../workshops/2026-12-22-swiss-rail-discovery/reuse.md#five-ways-to-tell-the-story). Idea 15 was adapted from an import-clarification idea in another demo hub.
- Implementation plan, parent issue, frontend, backend and fixtures: not yet created. The plan will hold the extraction spike, any fallback with its HUB-015 exception (approval, service, deployment type, region, data leaving Switzerland, and why), extraction training, and the copy mechanics of the question.

### Process and rules

- Fedlex: [Ordinance on the Carriage of Dangerous Goods by Rail and Cableway (RSD), SR 742.412, as at 01.01.2027](https://www.fedlex.admin.ch/eli/cc/2012/785/20270101/de). Art. 3 applies RID to domestic traffic, Art. 4 names the BAV or a body it designates as competent authority, Art. 10 letter b makes neglecting duties of RID chapters 1.4 and 5.4 among others punishable, and Annex 1 sets RID 2027 from 01.01.2027.
- BAV: [Transport rules for dangerous goods](https://www.bav.admin.ch/de/transportvorschriften). RID binds domestic and cross-border rail traffic. No document details.
- OTIF: [RID 2027](https://otif.org/fileadmin/docs/LegalTexts/COTIF/DangerousGoodsRID/RID/RID_2027_E_17_November_2026.pdf), with effect from 01.01.2027, editions listed on the [OTIF RID page](https://otif.org/en/?page_id=1105). Used: 1.4.2.2.1, .3 and .4 (carrier checks at departure, no forwarding until rectified, halting en route), 1.6.1.1 and 5.4.1.1.12 (transition), 1.8.3 (safety adviser), 5.3.2.1.1 (orange-coloured plates), 5.3.2.3.2 (HIN meanings), 5.4.1.1.1 (particulars, their order and conditions) and 5.4.1.4.1 (languages).
- OTIF: [Uniform Rules CIM, Appendix B to COTIF](https://otif.org/fileadmin/docs/LegalTexts/COTIF/COTIF1999/COTIF_1999_01_12_2010_e_CIM.pdf), consolidated as at 01.12.2010, so later amendments are possible. Art. 6 (the note confirms the contract, electronic form allowed), Art. 7 §1 (h, j and m: RID description, wagon number for full wagon loads, gross mass or quantity), Art. 8 (consignor's liability), Art. 11 (examination by the carrier) and Art. 12 (the note as evidence).
- Fedlex: [Convention concerning International Carriage by Rail (COTIF), SR 0.742.403.12](https://www.fedlex.admin.ch/eli/cc/2006/485/de). Swiss German CIM text, source of the German terms.
- CIT: [CIM Consignment Note Manual (GLV-CIM), edition 01.07.2025](https://cit-rail.org/secure-media/files/documentation/freight/glv-cim/glv-2024-07-01/glv-cim_en_2025-07-01_signed.pdf?cid=416057), a carriers' association recommendation, current edition on the [CIT manuals page](https://cit-rail.org/en/freight-traffic/products/manuals/?id=122704). Point 4 (evidence of the contract, one note per wagon, wagon lists) and Appendix 2 (languages and the boxes used).
- Fedlex: [Ordinance on dangerous goods safety advisers (GGBV), SR 741.622](https://www.fedlex.admin.ch/eli/cc/2001/268/de). Art. 4 (appointment), Art. 5 (exemptions in the annex, for army units, or granted case by case), Art. 11 (tasks, including checking procedures for identifying dangerous goods).
- OTIF: [UTP Marking, adopted 17.06.2025](https://otif.org/fileadmin/docs/Activities/Technical_Interoperability/Working_Group_Tech/Working_Documents/2025/2026-UTP-Marking-e-adopted.pdf). Check-digit rule with two worked examples (§9) and country codes (§10), without 00. The applicability date is blank.

### Challenge and evidence

No source shows how often discrepancies occur at border handovers or that dispatchers want this help. These sources only show that the Azure capabilities exist.

- Microsoft Learn: [Document Intelligence language support for read and layout](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/language-support/ocr?view=doc-intel-4.0.0). Handwriting in German, French and Italian is supported, with no accuracy figures for railway forms.
- Microsoft Learn: [Document layout analysis](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/layout?view=doc-intel-4.0.0). Words and selection marks with confidence, and table cells with bounding regions. Nothing on smudged boxes, hence the spike.
- Microsoft Learn: [Interpret accuracy and confidence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/concept/accuracy-confidence?view=doc-intel-4.0.0). Confidence can route a value to human review, but not all fields return one.
- Microsoft Learn: [Custom neural model](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/train/custom-neural?view=doc-intel-4.0.0) and [Content Understanding region and language support](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/language-region-support). Neither neural training nor Content Understanding is offered in Switzerland North (page updated 04.12.2026).
- Microsoft Learn: [Structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). A schema-conforming answer isn't necessarily true, hence the validation and template rendering in step 13.

## Critique

- **The need is an assumption.** CIM Art. 6, the GLV-CIM and RID allow electronic notes, so scanning paper may look dated to experts. The pattern also works on printouts, but the share of paper at border handovers is unknown.
- **The border review is fictional.** The real RID duties bind the carrier at departure. The presenter must call the demo a fictional practice that only compares documents.
- **Demo identifiers look artificial.** "DEMO-NSC", country code 00 and UN 9901 to UN 9905 rule out any match with real wagons or goods, at some cost in realism for safety advisers.
- **Only part of RID.** One goods entry per note and a narrow pattern cover a fraction of RID 5.4.1.1.1 and none of the visual inspection. The demo must never look like a complete RID check, so the footer keeps the document-only limitation visible even when findings appear.
- **Small model contribution.** With templates, the model only picks intent and finding IDs, which a rule might do as well. If the readiness check confirms this, drop the model from the question step.
- **Extraction robustness.** Layout with a box map works because the fixtures share one layout. Real notes vary, which may later need an off-region fallback with a HUB-015 exception, or a narrower scope. Faint or smudged ink may return no words, so an empty result doesn't prove a box is blank: ambiguous crops go to manual review and their dependent checks show "not checked".
- **Overlap.** No other spec covers freight documents. UC-003 and UC-005 have different inputs and decisions.
- **Later extensions, not in scope:** wagon damage photos at the handover ([idea 22](../workshops/2026-12-22-swiss-rail-discovery/envisioning.md#22-wagon-damage-evidence)) and freight handover forecasting ([idea 5](../workshops/2026-12-22-swiss-rail-discovery/research.md#5-freight-handovers)) would complete the freight story, each with its own spec.

## Open questions

- At a border handover, who checks the consignment notes, in which system, and how much is still paper or PDF?
- Does the taking-over carrier ask the consignor directly, or through the handing-over or contractual carrier?
- Do dispatchers compare against a train-level wagon list, and which columns does it really have?
- Which mass tolerance and confidence threshold make sense to reviewers?
- Should the HIN meanings come from the official German and French RID editions instead of a machine translation?
- Should the demo also check the RID language rule and the order of the particulars?
- Should wagon damage photos (idea 22) or handover forecasting (idea 5) extend this use case later?
