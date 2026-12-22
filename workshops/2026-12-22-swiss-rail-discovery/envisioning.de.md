# Ideen 14–25: Envisioning aus früheren Projekten

[English](envisioning.md) · **Deutsch** · [Workshop-Übersicht](README.de.md) · [Belege zu den Ideen 1–13](research.de.md) · [Wiederverwendung und Azure-Optionen](reuse.de.md)

Dieser Hub dient dem Envisioning. Eine Idee gehört hierher, wenn sie ein plausibles Bahnszenario ist und eine aktuelle Fähigkeit von Azure AI oder Machine Learning zeigt, auch wenn keine öffentliche Quelle belegt, dass eine Bahn sie braucht. Jede Idee nennt ihre Grundlage, damit eine Annahme nie als bekanntes Bedürfnis erscheint:

- **Öffentliche Belege:** Eine öffentliche Quelle beschreibt das Problem oder den Ablauf (Ideen 1–9).
- **Prototyp:** Ein früherer Prototyp zeigt das Muster bereits, und öffentliche Quellen beschreiben das Problem (Ideen 10–13).
- **Envisioning:** Aus einem früheren Projekt übertragen; das Bedürfnis der Bahn ist eine Annahme zur Diskussion (Ideen 14–25).

Die Ideen 14–23 übertragen den öffentlichen [Workshop des Hubs für Schweizer Postdienste](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md). Dessen Idee zur Gesprächsübergabe deckt Idee 2 bereits ab. Die Ideen 24 und 25 stammen aus Optionen der früheren Prototypen zu Streckensperren und Telemetrie. Alle Daten sind fiktiv, und eine Person prüft jedes Ergebnis.

## 14. Grossanlässe

**Grundlage:** Envisioning, übertragen von [Post-Idee 1, Paketspitzen](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#1-paketspitzen). Ein fiktiver Grossanlass endet um 22:00 Uhr. Einen Extrazug einsetzen, einen Zug verlängern oder nichts tun?

- **Eingabe:** synthetische Zählungen früherer Anlässe, Veranstaltungskalender, Wetter, freies Rollmaterial, freie Trassen und verfügbares Personal.
- **Verarbeitung:** Azure Machine Learning prognostiziert eine Nachfragebandbreite je Abfahrt. Eine Prüfung der Randbedingungen zeigt, welche Optionen machbar sind. Ein Sprachmodell erklärt das Ergebnis, erzeugt den Plan aber nie. Dann wird eine Reservekomposition entfernt: Die bevorzugte Option fällt weg.
- **Ausgabe:** Optionen mit der erwarteten Bandbreite zurückbleibender Fahrgäste und der Grund, weshalb eine Option nicht machbar ist.
- **Zeigt:** Prognose mit Unsicherheit, kombiniert mit Optimierung. Eine Variante für einen Rangierbahnhof nach verspäteten Güterzügen nutzt dasselbe Muster.
- **Grenzen:** keine Disposition und keine Zugaufträge. Zu klären ist, welcher Hebel mit dieser Vorlaufzeit noch verfügbar ist.

## 15. Frachtpapiere und Gefahrgut

**Grundlage:** Envisioning, übertragen von [Post-Idee 2, Importverzollung](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#2-importverzollung). Ein fiktiver internationaler Güterzug kommt mit Frachtbriefen auf Deutsch, Französisch und Italienisch an. Ein Frachtbrief nennt einen Wagen, der nicht auf der Wagenliste steht, und eine Gefahrnummer passt nicht zur angegebenen Klasse.

- **Eingabe:** gescannte fiktive Frachtbriefe, Wagenliste und Gefahrgutangaben.
- **Verarbeitung:** Azure Content Understanding oder Document Intelligence extrahiert Felder mit Seitenangabe. Code prüft Wagennummern, Gewichte und Gefahrgutcodes gegen eine fiktive Referenztabelle. Ein Modell entwirft eine Rückfrage in der gewählten Sprache.
- **Ausgabe:** markierte Widersprüche mit Fundstelle, ein Entwurf der Rückfrage und ein sauberer Fall, in dem nichts markiert wird.
- **Zeigt:** mehrsprachige Dokumentextraktion mit Quellenbezug und deterministischen Prüfungen.
- **Grenzen:** keine Zugannahme, keine Sicherheitsfreigabe und keine Gefahrgutklassierung. Eine Fachperson entscheidet.

## 16. Fundsachen

**Grundlage:** Envisioning, übertragen von [Post-Idee 3, Nachforschung](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#3-nachforschung). Eine reisende Person meldet einen blauen Rucksack, der in einem fiktiven Abendzug liegen geblieben ist. Das Fundbüro verwahrt Hunderte Fundsachen.

- **Eingabe:** eine Verlustmeldung per Text, Sprache oder Foto in einer der Sprachen des Hubs; ein synthetischer Katalog der Fundsachen mit Fotos, Fundort und Zeit.
- **Verarbeitung:** Ein Bildmodell beschreibt die Fotos der Fundsachen. Die [Vektorsuche in Azure AI Search](https://learn.microsoft.com/en-us/azure/search/vector-search-overview) findet ähnliche Gegenstände, und Regeln filtern nach Datum, Linie und Ort. Das Modell nennt, was übereinstimmt und was widerspricht, etwa Farbe oder Marke.
- **Ausgabe:** eine Rangliste möglicher Treffer mit Begründung. Das Personal bestätigt das Eigentum und kontaktiert die Person.
- **Zeigt:** multimodale, mehrsprachige Suche.
- **Grenzen:** keine automatische Herausgabe und keine echten Personendaten.

## 17. Entschädigung bei Verspätung

**Grundlage:** Envisioning auf einem dokumentierten Ablauf, übertragen von Post-Idee 3. Die [Alliance SwissPass zu den Fahrgastrechten](https://www.allianceswisspass.ch/de/informationen-ov-nutzende/Fahrgastrechte) gewährt ab 60 Minuten Verspätung am Reiseziel 25 % des Billettpreises und ab 120 Minuten 50 %, ohne Auszahlung unter CHF 5. Abonnemente erhalten den Tageswert, höchstens 10 % des Abowerts. Die Quelle zeigt nicht, wie viele Anträge eine manuelle Bearbeitung brauchen.

- **Eingabe:** ein Antrag in freiem Text mit Anhang, fiktive Billettdaten sowie Reise- und Verspätungsdaten.
- **Verarbeitung:** Ein Modell extrahiert die geltend gemachte Reise mit [strukturierten Ausgaben](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs). Code rekonstruiert die Verspätung am Reiseziel und wendet die festen Regeln an. Ein Antrag über zwei Stunden bei Daten, die 55 Minuten zeigen, wird markiert, nicht entschieden.
- **Ausgabe:** ein Vorschlag mit der Regel und den Daten dahinter sowie ein Antwortentwurf in der Sprache der Kundin oder des Kunden.
- **Zeigt:** Sprachverständnis, kombiniert mit deterministischen Regeln.
- **Grenzen:** Code, nicht das Modell, berechnet die Beträge. Keine automatische Auszahlung oder Ablehnung.

## 18. Fahrplanvarianten und Erreichbarkeit

**Grundlage:** Envisioning, übertragen von [Post-Idee 4, Zugang zu Postdiensten](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#4-zugang-zu-postdiensten). Eine regionale Planerin vergleicht zwei fiktive Fahrplanvarianten für eine Tallinie; eine davon dünnt das Abendangebot aus.

- **Eingabe:** fiktive Fahrplanvarianten, Nachfrage je Dorf und Stunde sowie ein Reisezeitnetz.
- **Verarbeitung:** Azure Machine Learning schätzt die Nachfrage je Stunde. Deterministische Reisezeitberechnungen zeigen die Erreichbarkeit je Dorf, mit der Empfindlichkeit gegenüber den Annahmen.
- **Ausgabe:** eine Karte und eine Tabelle mit einem Dorf, das seine letzte Verbindung verliert, während sich der Durchschnitt verbessert.
- **Zeigt:** Nachfrageschätzung mit räumlicher Berechnung.
- **Grenzen:** keine Empfehlung zum Abbau des Angebots. Unsicherheit zeigen statt Dörfer zu ranken.

## 19. Rückfallebenen

**Grundlage:** Envisioning, übertragen von [Post-Idee 5, Versand bei Systemausfall](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#5-versand-bei-systemausfall). Ein fiktives Verkaufssystem fällt in der Morgenspitze aus, und sein Status ändert sich, während die Anleitung für das Personal entsteht.

- **Eingabe:** versionierte fiktive Rückfallverfahren und Statusmeldungen zum Ereignis.
- **Verarbeitung:** Azure AI Search findet die gültige Version, und Regeln filtern, was zutrifft. Ein Modell entwirft eine Anleitung für das Personal mit Quellenangaben. Ein veraltetes oder widersprüchliches Verfahren blockiert den Entwurf.
- **Ausgabe:** eine kurze Anleitung in vier Sprachen, die ungültig wird, sobald sich der Status ändert.
- **Zeigt:** versionsbewusste Suche und Entwürfe mit Quellenbezug.
- **Grenzen:** nur kommerzielle und IT-Rückfallebenen, nie Betriebs- oder Sicherheitsvorschriften. Keine automatische Veröffentlichung.

## 20. Ersatzteile

**Grundlage:** Envisioning, übertragen von [Post-Idee 6, Fahrzeugbeschaffung](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#6-fahrzeugbeschaffung). Ein Teil eines Türantriebs für eine fiktive Flotte hat eine lange Lieferzeit, und eine Lieferung verspätet sich.

- **Eingabe:** synthetischer Verbrauchsverlauf, Laufleistung der Flotte, Instandhaltungsplan und Lieferhistorie der Lieferanten.
- **Verarbeitung:** Azure Machine Learning prognostiziert Verbrauch und Lieferbandbreiten. Regeln prüfen Kompatibilität und Mindestbestand. Ein Modell erklärt die Treiber.
- **Ausgabe:** das Zeitfenster, in dem der Bestand ausgehen könnte, mit Optionen für die Planung.
- **Zeigt:** Prognose mit Unsicherheit und Erklärung.
- **Grenzen:** keine automatische Bestellung und keine Freigabe von Fahrzeugen. Zu klären ist, ob eine frühere Warnung eine Beschaffungsoption ändert.

## 21. Weichendiagnose

**Grundlage:** Envisioning, übertragen von [Post-Idee 7, Sortieranlage](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#7-sortieranlage) und dem früheren Agenten für Telemetrie-Untersuchungen. Ein fiktiver Weichenantrieb braucht jeden Morgen länger für die Umstellung. Liegt es an Verschleiss, Eis oder am Sensor?

- **Eingabe:** synthetische Stromkurven des Antriebs je Umstellung, Temperatur und Instandhaltungsnotizen.
- **Verarbeitung:** Azure Machine Learning vergleicht die Kurvenformen bei ähnlicher Temperatur und mit dem jüngsten Verlauf. Ein Agent mit begrenzten Werkzeugen verknüpft die Abweichung mit Notizen und Wetter. In einem Fall erklärt Frost die Abweichung; in einem anderen verhindert ein fehlender Sensor eine Aussage.
- **Ausgabe:** ein Befund mit Kurven und Belegen oder «nicht beurteilbar».
- **Zeigt:** Anomalieerkennung in Zeitreihen mit einer Untersuchung durch einen Agenten, das Gegenstück zu Idee 6 auf der Seite der Infrastruktur.
- **Grenzen:** keine Freigabe nach Instandhaltung und keine Sicherheitsbeurteilung. Die Technik entscheidet.

## 22. Schäden an Güterwagen

**Grundlage:** Envisioning, übertragen von [Post-Idee 8, Schadenmeldung](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#8-schadenmeldung). Bei einer fiktiven Übergabe zwischen zwei Güterverkehrsunternehmen fotografiert ein Kontrolleur einen eingedellten Wagen.

- **Eingabe:** Fotos und ein kurzer Bericht.
- **Verarbeitung:** [Azure Content Understanding](https://learn.microsoft.com/en-us/azure/ai-services/content-understanding/overview) ordnet die Fotos den nötigen Ansichten zu, etwa beiden Seiten, den Drehgestellen und den Beschriftungen. Es markiert unscharfe oder fehlende Ansichten und entwirft eine Anfrage dafür.
- **Ausgabe:** eine Vollständigkeitsprüfung und ein Entwurf der Nachfrage.
- **Zeigt:** multimodale Inhaltsextraktion. Passt mit den Ideen 5 und 15 zur Geschichte «Güterverkehr».
- **Grenzen:** keine Beurteilung von Haftung, Schadenursache oder Betriebstauglichkeit.

## 23. Training für den Kundenkontakt

**Grundlage:** Envisioning, übertragen von [Post-Idee 10, Training in Partnerfilialen](https://github.com/MSFT-CH-CAI-Dev-Projects/azure-ai-hub-swiss-postal-services/blob/main/workshops/2026-12-22-swiss-postal-ai/opportunities.de.md#10-training-in-partnerfilialen) und der Avatar-Arbeit in den früheren Sprachprojekten. Eine neue Zugbegleiterin übt auf Französisch ein Gespräch mit einem verärgerten Reisenden während einer Störung.

- **Eingabe:** ein fiktives Szenario, das geltende Verfahren und die gesprochenen Antworten der Person in Ausbildung.
- **Verarbeitung:** Voice Live spielt den Reisenden, auf Wunsch als [Text-to-Speech-Avatar](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/text-to-speech-avatar/what-is-text-to-speech-avatar). Azure AI Search liefert das Verfahren. Danach stellt das Modell Zitate aus dem Gespräch neben die Schritte des Verfahrens.
- **Ausgabe:** ein Feedback, das die Ausbildnerin oder der Ausbildner verwerfen kann.
- **Zeigt:** Sprache-zu-Sprache in Echtzeit mit Avatar und Feedback mit Quellenbezug.
- **Grenzen:** keine Bewertung, kein Profiling und keine Personalentscheide über Mitarbeitende.

## 24. Ausflugsassistent

**Grundlage:** Envisioning, aus einem Kandidaten im Plan des früheren Prototyps zu Streckensperren. Ein Gast fragt auf Englisch nach einem Tagesausflug mit Zug, Schiff und Seilbahn ab einem fiktiven Ort, mit Hund.

- **Eingabe:** die Frage sowie fiktive Fahrpläne, Angebote und Reisebestimmungen.
- **Verarbeitung:** Ein Agent in [Copilot Studio](https://learn.microsoft.com/en-us/microsoft-copilot-studio/fundamentals-what-is-copilot-studio) antwortet aus freigegebenem Wissen. Nur für einen komplexen Planungsschritt ruft er einen Foundry-Agenten auf.
- **Ausgabe:** ein Vorschlag für den Ausflug mit Quellen und Preishinweisen.
- **Zeigt:** die Wahl des richtigen Werkzeugs. Ein Low-Code-Assistent kann genügen, und beide Plattformen arbeiten zusammen.
- **Grenzen:** keine Buchung, keine Zahlung und keine echten Fahrpläne.

## 25. Daten bleiben im Depot

**Grundlage:** Envisioning, aus der optionalen hybriden Variante des früheren Agenten für Telemetrie-Untersuchungen. Detaillierte Fahrzeugdiagnosen dürfen das Netz eines fiktiven Depots nicht verlassen, doch ein Untersuchungsagent in der Cloud braucht eine begrenzte Prüfung.

- **Eingabe:** eingeschränkte synthetische Rohdaten auf einer Maschine mit der Bezeichnung «simuliert vor Ort» sowie für die Cloud freigegebene Zusammenfassungen.
- **Verarbeitung:** Ein lokaler Agent mit [Foundry Local](https://learn.microsoft.com/en-us/azure/foundry-local/what-is-foundry-local) führt numerische Werkzeuge aus und gibt nur ein schemageprüftes Belegpaket zurück. Der Agent in der Cloud verbindet es mit der Flottenhistorie.
- **Ausgabe:** ein Befund, der zeigt, welche Daten zurückgehalten wurden und weshalb.
- **Zeigt:** hybride Agenten an der Edge und in der Cloud, mit Datengrenzen im Code statt im Prompt. Erweitert die Ideen 6 und 10.
- **Grenzen:** Eine virtuelle Maschine in Azure zeigt nur das Muster. Sie belegt weder physische Datenhaltung vor Ort noch Compliance.
