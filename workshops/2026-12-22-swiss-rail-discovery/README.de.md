# Workshop 1 · Wo könnte KI Schweizer Bahnen helfen?

[English](README.md) · **Deutsch**

**22.12.2026 · Desk-Research, keine Interviews mit Bahnunternehmen.** Dies sind Hypothesen, keine Kundenanfragen, finanzierten Projekte oder freigegebenen Use Cases. Die Nummern gelten nur in diesem Workshop. Die Ideen 1–9 stammen aus öffentlichen Quellen. Die Ideen 10–12 stammen aus einem früheren Microsoft-Foundry-Prototyp zur Reaktion auf Streckensperren, Idee 13 aus einem früheren Sprach-Prototyp zur Dokumentberatung. Beide werden hier mit öffentlichen Quellen überprüft. Die Ideen 14–25 übertragen frühere Projekte für das [Envisioning](envisioning.de.md): Jede zeigt eine aktuelle Azure-Fähigkeit in einem plausiblen Bahnszenario, und ihr Nutzen für die Bahn ist eine Annahme zur Diskussion.

**Auf einen Blick.** Auf einer Bergstrecke meldet ein Alarm ein Hindernis. Ist es echt? Welche Züge und Dienste sind betroffen, und welcher Pikettrupp sollte ausrücken? Ein früherer Prototyp zeigt diesen Ablauf bereits durchgängig. Bei einer Streckensperre ändern sich zudem die Angaben zum Bahnersatz. Welche Meldungen stimmen noch? In der Werkstatt weicht ein Messwert ab. Liegt es an der Anlage oder am Sensor? Im Güterverkehr verspätet sich ein Zug. Welche Übergaben sind gefährdet? Und eine Geschäftsleitung bereitet einen Investitionsentscheid vor. Was steht wirklich im Dossier? Zwölf weitere Envisioning-Ideen reichen von Fundsachen über Weichendiagnose bis zum Gesprächstraining mit Avatar. Die KI schlägt vor und zeigt Belege und Unsicherheiten. Fachpersonen prüfen die Vorschläge und entscheiden.

## Womit das Gespräch beginnen

| Erste Gespräche | Warum dieses | Was würde unsere Meinung ändern? |
| --- | --- | --- |
| **Reaktion auf Streckensperren** (bereits als Prototyp) | Aus einem Alarm wird ein Ereignis: Bild prüfen, dann Umleitungen, Bahnersatz, Ablösungen und Pikettrupps vorschlagen, jeweils von einer Person freigegeben. Öffentliche Quellen beschreiben Sperren wegen Naturgefahren von bis zu sechs Tagen auf einer Bergstrecke. | Schlagen bestehende Dispositionssysteme bereits regelgeprüfte Alternativen vor, behalten wir das sichtbare Freigabemuster und beschränken die Demo auf die Alarmprüfung und die Kundeninformation. |
| **Fahrgastinformation bei Störungen** | Eine Sperre in Interlaken zeigt, wie schwierig es ist, ortsunkundige Reisende zu leiten. Die Demo zeigt, wie eine geänderte Tatsache einen Entwurf ungültig macht. Sie ist kein neuer Online-Fahrplan. | Halten Vorlagen bereits alle Kanäle synchron, konzentrieren wir uns auf Verständlichkeit und Barrierefreiheit oder hören auf. |
| **Fehlersuche am Rollmaterial** | Schweizer Forschung nennt die Fehlerlokalisierung ausdrücklich als schwierig. Ein Techniker, der einen defekten Sensor von einem Anlagenproblem unterscheidet, macht ML, Belege und Unsicherheit sichtbar. | Erhalten Technikerinnen und Techniker dieselben Belege bereits an einem Ort, fragen wir, bei welcher Übergabe noch Kontext verloren geht. |
| **Risiko bei Übergaben im Güterverkehr** | Nur **47.2 %** der beobachteten Züge des unbegleiteten kombinierten Verkehrs durch die Alpen kamen im zweiten Halbjahr 2025 höchstens 30 Minuten nach Fahrplan an. Wer müsste es früher wissen? | Wenn eine frühere Warnung keine Handlung am Terminal oder im Kundendienst ändert, bringt eine Prognose wenig. |

Die Reaktion auf Streckensperren ist am weitesten: Ein funktionierender Prototyp verbindet bereits die Ideen 10–12 und kann mit Idee 1 enden. Die anderen drei bringen direkte Schweizer Belege und unterschiedliche Techniken: Textrevisionen, Sensordaten und Prognosen. Der Güterverkehr hat das am besten belegte Problem, aber den unsichersten Zugang zu brauchbaren Prognosedaten. Für ein reines Publikum aus dem Personenverkehr eignet sich stattdessen die Übung zur Kapazität im Bahnersatz. Für ein Führungspublikum kommt Idee 13 hinzu: Ein zweiter früherer Prototyp bespricht bereits ein fiktives Entscheidungsdossier einer Bahn.

## Übersicht der Ideen

| # | Geschäftsfrage und Belege | Möglicher Beitrag | Spec |
| --- | --- | --- | --- |
| 1 | [Welche Meldungen sind jetzt falsch?](research.de.md#1-fahrgastinformation) | Revisionen vergleichen und mehrsprachige Korrekturen entwerfen | [UC-002](../../use-cases/uc-002-disruption-passenger-information.md) |
| 2 | [Schafft eine reisende Person den barrierefreien Umstieg noch?](research.de.md#2-barrierefreies-umsteigen) | Klärung per Sprache oder Text und begleitete Übergabe | Später, evtl. Erweiterung von [UC-002](../../use-cases/uc-002-disruption-passenger-information.md) |
| 3 | [Wird der Ersatzbus voraussichtlich voll?](research.de.md#3-kapazität-im-bahnersatz) | Bandbreiten der Nachfrage unter veränderten Bedingungen prognostizieren | Später |
| 4 | [Welche Anschlüsse verdienen einen zweiten Blick?](research.de.md#4-anschlüsse) | Unsicherheit im weiteren Verlauf schätzen, keine Dispositionsanweisungen | Später |
| 5 | [Welche Übergaben im Güterverkehr sind gefährdet?](research.de.md#5-übergaben-im-güterverkehr) | Verpasste Annahmeschlusszeiten prognostizieren und Änderungen erklären | Später |
| 6 | [Liegt es an der Anlage oder an der Messung?](research.de.md#6-diagnose-am-rollmaterial) | Telemetrie mit Referenzfahrten und Handbüchern vergleichen | [UC-003](../../use-cases/uc-003-rolling-stock-fault-investigation.md) |
| 7 | [Was hat die nächste Schicht verpasst?](research.de.md#7-schichtübergabe-in-der-werkstatt) | Gesprochene Notizen in eine geprüfte Instandhaltungsübergabe verwandeln | Später, evtl. Erweiterung von [UC-003](../../use-cases/uc-003-rolling-stock-fault-investigation.md) |
| 8 | [Kollidiert ein geänderter Bauplan mit dem Zugang zur Werkstatt?](research.de.md#8-bauarbeiten) | Daten extrahieren und explizite Konfliktprüfungen ausführen | Später |
| 9 | [Welche Inspektionsfotos sind wirklich vergleichbar?](research.de.md#9-alpine-schutzbauten) | Wiederholte Aufnahmen gruppieren und Lücken zur Prüfung durch Fachleute markieren | Später |
| 10 | [Ist dieser Streckenalarm ein echtes Hindernis?](research.de.md#10-streckenalarme) | Alarmdatensatz mit dem Standbild vergleichen und beschreiben, was dem Datensatz fehlt | [UC-001](../../use-cases/uc-001-line-blockage-response.md) |
| 11 | [Welche Züge und Dienste bricht eine Sperre?](research.de.md#11-züge-und-personal-neu-disponieren) | Umleitungen, Bahnersatz und Ablösungen vorschlagen, die explizite Regeln einhalten | [UC-001](../../use-cases/uc-001-line-blockage-response.md) |
| 12 | [Welcher Pikettrupp soll ausrücken?](research.de.md#12-pikettrupps) | Benötigte Fähigkeiten, Verfügbarkeit und Anfahrtszeit abgleichen, eine Person bestätigt | [UC-001](../../use-cases/uc-001-line-blockage-response.md) |
| 13 | [Was steht wirklich im Entscheidungsdossier?](research.de.md#13-entscheidungsdossiers) | Fiktive Dokumente per Sprache oder Text besprechen, mit Seitenangaben und einer freigegebenen Zusammenfassung der eigenen Überlegungen | [UC-005](../../use-cases/uc-005-decision-dossier-consultation.md) |

**Envisioning aus früheren Projekten.** Diese Ideen zeigen aktuelle Fähigkeiten; ob eine Bahn sie braucht, ist offen.

| # | Geschäftsfrage | Möglicher Beitrag | Spec |
| --- | --- | --- | --- |
| 14 | [Extrazug, längerer Zug oder nichts nach einem Grossanlass?](envisioning.de.md#14-grossanlässe) | Nachfragebandbreiten prognostizieren und prüfen, welche Optionen machbar sind | Später |
| 15 | [Passen die Frachtbriefe zum Zug?](envisioning.de.md#15-frachtpapiere-und-gefahrgut) | Mehrsprachige Frachtpapiere extrahieren und mit Regeln prüfen | [UC-004](../../use-cases/uc-004-freight-documents-dangerous-goods.md) |
| 16 | [Ist dieser gefundene Rucksack der vermisste?](envisioning.de.md#16-fundsachen) | Meldungen und Fotos mit multimodaler Suche zuordnen | Später |
| 17 | [Worauf gibt dieser Antrag auf Verspätungsentschädigung Anspruch?](envisioning.de.md#17-entschädigung-bei-verspätung) | Antrag extrahieren, feste Regeln im Code anwenden und eine Antwort entwerfen | Später |
| 18 | [Welches Dorf verliert seine letzte Abendverbindung?](envisioning.de.md#18-fahrplanvarianten-und-erreichbarkeit) | Nachfrage schätzen und Erreichbarkeit je Fahrplanvariante vergleichen | Später |
| 19 | [Welches Rückfallverfahren gilt gerade?](envisioning.de.md#19-rückfallebenen) | Gültige Version finden und eine Anleitung mit Quellen entwerfen | Später |
| 20 | [Wann könnte ein Ersatzteil ausgehen?](envisioning.de.md#20-ersatzteile) | Verbrauch und Lieferbandbreiten prognostizieren | Später |
| 21 | [Ist die Weiche verschlissen, vereist oder falsch gemessen?](envisioning.de.md#21-weichendiagnose) | Anomalien in Stromkurven erkennen und untersuchen | Später |
| 22 | [Sind die Schadenfotos eines Wagens vollständig?](envisioning.de.md#22-schäden-an-güterwagen) | Nötige Ansichten mit multimodaler Inhaltsextraktion prüfen | Später, evtl. Erweiterung von [UC-004](../../use-cases/uc-004-freight-documents-dangerous-goods.md) |
| 23 | [Kann eine neue Zugbegleiterin ein schwieriges Gespräch üben?](envisioning.de.md#23-training-für-den-kundenkontakt) | Rollenspiel per Sprache in Echtzeit, optional mit Avatar, und Feedback mit Quellen | Später |
| 24 | [Wie sieht ein guter Ausflug mit Zug, Schiff und Seilbahn aus?](envisioning.de.md#24-ausflugsassistent) | Ein Low-Code-Assistent, der nur bei Bedarf einen Pro-Code-Agenten aufruft | Später |
| 25 | [Können Diagnosedaten im Depot bleiben?](envisioning.de.md#25-daten-bleiben-im-depot) | Hybride lokale und Cloud-Agenten mit Datengrenzen im Code | Später, evtl. Erweiterung von [UC-003](../../use-cases/uc-003-rolling-stock-fault-investigation.md) |

Siehe [Recherche und Quellen](research.de.md), [Envisioning-Ideen](envisioning.de.md) sowie [Wiederverwendung früherer Projekte und Azure-Optionen](reuse.de.md#sollen-die-früheren-projekte-demos-werden). Jedes künftige Beispiel muss erfunden, vom Live-Betrieb getrennt und ausdrücklich zur Prüfung durch Menschen bestimmt sein.

**Nächstes Gespräch:** Eine Fachperson aus der Praxis geht einen Ausnahmefall durch: Welche Werkzeuge sind im Einsatz, was wird von Hand geprüft, was kostet ein Fehlalarm, und wann würde eine frühere Antwort ihr Handeln ändern? Die ersten fünf [Specs](../../use-cases/README.md) entstanden am 22.12.2026 aus den Ideen 1, 6, 10–13 und 15; ihre offenen Fragen eignen sich als Agenda. Die übrigen Ideen bleiben Kandidaten für eine spätere Runde. Perspektiven und Umsetzungsentscheide stehen im [Hub-Profil](../../docs/hub-profile.md) und in den [Entscheiden](../../docs/decisions/README.md), nicht hier.
