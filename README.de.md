# E-Commerce-Bewertungsanalyse: Lass die Sterne nicht für den Kunden sprechen

![Eine Vier-Sterne-Bewertung kann Lob und eine Beschwerde enthalten, die Meinungen müssen getrennt werden](assets/hero-v2-en.png)

KI zerlegt jede Bewertung in einzelne Meinungen, behält den Originalwortlaut als Beleg und macht daraus Entscheidungen für Einkauf, Iteration und Produktentwicklung.

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | **Deutsch**

[Anwendung](#anwendung) | [Methode](#methode) | [Qualitätsmaßstab](#qualitätsmaßstab) | [Datenquellen](#datenquellen)

## Kommt dir das bekannt vor?

| Üblicher Weg | Was schiefgeht | Was du damit entscheidest |
|---|---|---|
| Nur 1–2 Sterne lesen | Beschwerden in 4–5 Sternen bleiben unsichtbar | Frühe Defekte bleiben liegen |
| Der ganzen Bewertung eine Stimmung geben | Lob und Beschwerde heben sich zu „neutral“ auf | Verkaufsargument und Defekt verschwinden beide |
| Wortwolken und Keyword-Zähler | „Dichtet“ und „läuft aus“ zählen beide als „auslaufen“ | Das Problem wird übertrieben oder falsch gelesen |
| Versand und Support in Produktfehler mischen | Die Ursache stimmt nicht | Du änderst das Falsche |
| Das Modell nur zusammenfassen lassen | Du kannst es nicht prüfen, und es lässt etwas weg oder erfindet es | Dem Schluss traust du nicht |
| Nur nach Erwähnungen sortieren | Ein seltenes Sicherheitsproblem rutscht nach unten | Das Risiko bleibt liegen |
| Einmal analysieren und aufhören | Du siehst nicht, ob die Überarbeitung geholfen hat | Die Iteration hat keinen Kreis |

## Ein Beispiel

★★★★☆ „Hält den ganzen Tag warm. Die Farbe gefällt mir. Nach einer Woche hat der Deckel aber geleckt und die Laptoptasche durchnässt.“

Nach Sternen ist das positiv. Nach Meinungen sieht es so aus:

| Beleg aus der Bewertung | Aspekt | Richtung | Art | Folgen | Nächster Schritt |
|---|---|---|---|---|---|
| Hält den ganzen Tag warm | Isolierung | positiv | Stärke | keine | Behalten und als Verkaufsargument nutzen |
| Die Farbe gefällt mir | Optik | positiv | Stärke | keine | Behalten |
| Nach einer Woche hat der Deckel aber geleckt und die Laptoptasche durchnässt. | Deckeldichtung | negativ | Defekt | Funktionsausfall, Sachschaden | Dichtung prüfen und einen Dauertest fahren |

## Ablauf

```mermaid
flowchart LR
A[Bewertungen] --> B[Bereinigen und Deduplizieren] --> C[KI trennt Meinungen] --> D{Beleg prüfen}
D -->|bestanden| E[Auf die Aspektliste]
D -->|Fehler oder unsicher| H[Prüfwarteschlange]
H --> E
E --> F[Aggregieren] --> G[Sourcing / Iteration / PRD] --> I[Überarbeitung im Blick] --> A
```

## Was anders ist

| | Sterne oder Stimmung der ganzen Bewertung | Dieses Repository |
|---|---|---|
| Einheit | Eine Bewertung | Eine Meinung |
| Lob und Beschwerde gemischt | Hebt sich leicht auf | Getrennt erfasst, nie gemittelt |
| Nachprüfbar | Nur eine Zahl | Jeder Schluss zeigt auf den Originaltext und die reviewId |
| Qualität | Selten beschrieben | Öffentlicher Annotationsleitfaden und Auswertungsskript |
| Ausgabe | Stimmungsreport | Pain-Point-Reihenfolge, Sourcing-Blatt, PRD |
| Daten | An eine Quelle gebunden | Eigene CSV oder eine API |

Aspektanalysen gibt es auch in kommerziellen Tools. Hier liegen die Regeln offen, das Ergebnis lässt sich prüfen, und Kategorie wie Modell kannst du austauschen.

## Methode

### 1. Meinungseinheit

Jede Meinung hält diese Felder fest:

| Feld | Inhalt |
|---|---|
| evidence | Ein zusammenhängendes Stück des Originals. Nicht umformulieren |
| start / end | Position im Analysetext. Beginn bei 0, end exklusiv, gezählt in Unicode-Codepunkten |
| aspect | Zwei Ebenen, zum Beispiel `構造/密封` |
| polarity | positiv, negativ, neutral, unsicher |
| intensity | 1–3. Das ist die Schärfe der Formulierung, nicht der Schweregrad |
| type | Stärke, Defekt, unerfülltes Bedürfnis, Erwartungslücke, Logistik oder Service, Vorschlag, sonstiges. Pflichtfeld, keine leeren Werte. Ein reines Verkaufsargument ist „Stärke“. Eine neutrale Aussage, die nirgends sonst hinpasst, ist „sonstiges“. Eine Sorge oder Hypothese, die noch nicht eingetreten ist und in keine genauere Art fällt, ist ebenfalls „sonstiges“ |
| consequences | Ein Array. Erlaubt: keine, Unannehmlichkeit, Funktionsausfall, Retoure, Sachschaden, Sicherheit. „Keine“ steht nicht neben einem anderen Wert |
| context | Feste Schlüssel: scenario, usageDuration, variant, condition, comparisonTarget. Steht es nicht im Text, null. Nicht raten. variant darf aus den Metadaten der Bewertung kommen |
| experienced | Selbst erlebt, Sorge oder Hypothese, oder von jemand anderem berichtet |
| confidence | hoch, mittel, niedrig |

Der gemeinsame Bewertungssatz hat zusätzlich ein optionales Feld `variant` für Varianten aus den Quellmetadaten, etwa Farbe, Größe oder Modell.

### 2. Schwierige Fälle

| Fall | Beispiel | So labelst du |
|---|---|---|
| Gegensatz | Sieht gut aus, ist aber schwer | Zwei Meinungen. Ernst gemeintes Lob plus Beschwerde ist ebenfalls zwei |
| Wechsel über die Zeit | Am Anfang gut, nach einem Monat kaputt | Den Zeitpunkt festhalten. Haltbarkeit ist eine eigene Meinung |
| Verneinung | Läuft überhaupt nicht aus | Die Dichtung ist positiv |
| Sarkasmus | Toll, nach zwei Tagen gebrochen | Eine negative Meinung. Wenn du Sarkasmus nicht sicher erkennst, confidence niedrig setzen und in die Prüfwarteschlange |
| Bedingung | Mit kaltem Wasser in Ordnung, mit heißem läuft es aus | Den Auslöser festhalten |
| Vergleich | Leichter als die letzte Marke | Das Vergleichsobjekt festhalten |
| Hypothese | Ich habe Sorge, dass der Lack später abblättert | Behalten, aber nicht in die negative Erwähnungsrate und nicht in die Defekthäufigkeit. Betrifft es die Sicherheit, zur menschlichen Prüfung |
| Sterne und Text widersprechen sich | 1 Stern: die Tasse ist gut, der Versand war langsam | Produkt positiv, Logistik negativ |
| Andere Sprachen | Koreanisches Original | Den Originalbeleg behalten. Eine Übersetzung getrennt speichern |

Beschreibt derselbe Satz auch etwas, das schon passiert ist, ist dieser Teil eine eigene Meinung aus eigener Erfahrung.

### 3. Aggregation

- Positive und negative Erwähnungsrate je Aspekt getrennt ausweisen. Nicht voneinander abziehen.
- Sagt eine Bewertung dasselbe zum selben Aspekt in derselben Richtung mehrfach, zählt es einmal.
- Alle Sterne zählen mit. Ziehst du eine Stichprobe nach Sternen, gewichtest du sie auf die echte Sternverteilung zurück.
- Sorgen, Hypothesen und berichtete Erfahrungen bleiben in den Daten, zählen aber nicht zur negativen Erwähnungsrate und nicht zur Defekthäufigkeit.
- Bei zu kleiner Stichprobe markierst du den Schluss mit „证据不足“ (zu wenig Belege).

### 4. Priorität der Pain Points

P = 100 × (0.4F + 0.3S/5 + 0.2G + 0.1E/5)

F ist die negative Erwähnungsrate dieses Pain Points geteilt durch den höchsten Wert in diesem Lauf. S ist der Schweregrad, 1–5. G ist der Anteil der Wettbewerber mit demselben Pain Point. E ist, wie leicht sich das beheben lässt, 1–5. Die Gewichte dürfen sich ändern. Ein Sicherheitsthema wird extra hochgestuft und rutscht durch die Rangliste nicht nach unten.

Voreingestellte Punkte für S:

| Folge | Punkte |
|---|---|
| keine | 1 |
| Unannehmlichkeit | 2 |
| Funktionsausfall | 3 |
| Retoure | 4 |
| Sachschaden | 4 |
| Sicherheit | 5 |

Das S einer Meinung ist der höchste Punkt unter ihren Folgen. Das S eines Pain Points ist der höchste Wert unter den geprüften Meinungen aus eigener Erfahrung. Die Anzahl dieser Meinungen gibst du mit an. Die Punktetabelle lässt sich je Kategorie einstellen.

### 5. Vom Befund zur Aktion

| Situation | So entscheidest du |
|---|---|
| Sourcing | Erst eine Chance, wenn mehrere Wettbewerber das Problem haben, die Folge schwer ist und die Lieferkette es lösen kann |
| Iteration | Zuerst ein Problem, das nur dein Produkt hat und zuletzt zunimmt |
| Produktentwicklung | Jede Anforderung nennt Beleg, Abnahmetest und die Wirkung auf die Kosten |
| Listing | Ist es eine Erwartungslücke, zuerst die Beschreibung ändern |

Bewertungen reichen nicht. Nachfrage, Marge, Compliance und Patente prüfst du extra.

## Qualitätsmaßstab

Das sind die Ziele, bevor ein voller Auswertungssatz veröffentlicht wird. Die Spalte „Gemessen“ bleibt **待测**. Das heißt noch nicht gemessen, und genau so steht es in der Ausgabe. `eval/run_eval.py` macht aus den 223 Zeilen weder Cohen’s κ, noch Aspekt-F1, noch die Genauigkeit der Richtung bei gemischten Bewertungen, noch den Safety-Recall. Eine Modellvorhersage für jede Zeile gibt es nicht.

| Kennzahl | Ziel | Gemessen |
|---|---|---|
| Der Beleg steht im Originaltext | 100% | 待测 |
| Übereinstimmung der Annotatoren (Cohen’s κ) | ≥ 0.70 | 待测 |
| Aspekt-F1 | ≥ 0.80 | 待测 |
| Richtung bei gemischten Bewertungen | ≥ 0.85 | 待测 |
| Recall bei Sicherheit | ≥ 0.95 | 待测 |

Die Annotationstabelle hat 223 synthetische Bewertungen. Annotator A, Annotator B und das entschiedene Gold sind auf allen 223 Zeilen gefüllt. Mindestens die Hälfte sind schwierige Fälle. Cohen’s κ ist nicht berechnet. Der Owner dieses Repositorys hat extract-v0.1 auf H01-H20 mit Gemini 4 Neon und Claude Sonnet 5.5 laufen lassen und verify-v0.1 auf H15, H16 und H20 mit Gemini Neon und dem maßgeblichen Claude-Verify (t58). Diese beiden Prompts liefen nicht über die ganzen 223 Zeilen. Ein eigener Vergleich in `eval/results.md` betrifft nur diese Extraktion und diese drei Verify-Läufe.

## Anwendung

Such dir den Weg aus, den du brauchst: Sample abspielen, eigene CSV analysieren oder von Hand labeln. Welche schwierigen Fälle ein Modell schon gesehen hat und warum die ganze Tabelle noch 待测 ist, steht im [Qualitätsmaßstab](#qualitätsmaßstab).

Der Befehl bleibt `python -m playbook`. `playbook` ist der Name des Python-Pakets.

### Beispiel ohne API-Key

Im Stammverzeichnis des Repository installieren und starten. Der Lauf spielt ein gespeichertes Ergebnis ab. Er ruft kein Modell auf und liest keinen Schlüssel.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m playbook demo
```

`python -m playbook demo` liest `samples/reviews.csv` und `samples/replay_cache.json`. Die erste Zeile des Berichts ist **REPLAY / 回放**. Dort steht, dass es eine Wiedergabe des Caches auf den Beispieldaten ist und kein Modell aufgerufen wurde. Modellaufrufe: 0. Der Tokenverbrauch dieses Laufs ist nicht erfasst. Liegen G (Anteil der Wettbewerber) und E (wie leicht sich das beheben lässt) nicht vor, steht die Pain-Point-Priorität P auf **待测**.

### Eigene Bewertungs-CSV

Die Datei bleibt lokal. Die Spalten sind dieselben wie in `samples/reviews.csv`:

`platform`, `productId`, `reviewId`, `star`, `date`, `title`, `content`, `purchased`, `variant`

Im Kopf müssen `platform`, `productId`, `reviewId` und `content` stehen. `platform`, `productId` und `reviewId` dürfen nicht leer sein. `star` ist 1 bis 5, oder du lässt das Feld leer. `date`, `title`, `purchased` und `variant` dürfen ebenfalls leer sein. Bei `purchased` bedeuten `true`, `yes` und `1` gekauft, `false`, `no` und `0` nicht gekauft. Jeder andere Text gilt als nicht angegeben. Es ist nur ein lokaler Pfad erlaubt. Dieses Repository lädt kein Amazon-HTML.

Kopiere `.env.example` im Stammverzeichnis nach `.env` und trag ein Cloud- oder lokales Modell ein, das zur OpenAI-API passt:

- `PLAYBOOK_API_KEY`
- `PLAYBOOK_API_BASE`
- `PLAYBOOK_MODEL_EXTRACT`
- `PLAYBOOK_MODEL_VERIFY`

Ohne die ersten drei startet die Analyse nicht. Ist `PLAYBOOK_MODEL_VERIFY` leer, nutzt die Prüfung das Extraktionsmodell. Das Programm liest `.env` aus dem Stammverzeichnis. Steht dieselbe Variable schon in der Umgebung, gilt der Wert aus der Umgebung. Schlüssel bleiben in der Umgebung. Nicht in den Code schreiben und `.env` nicht committen.

Dollar-Obergrenze und Token-Obergrenze in `.env.example` kannst du leer lassen. Die Beispieldatei setzt keinen Tokenpreis. Ist `PLAYBOOK_COST_CAP_USD` gesetzt und die Preise nicht, bricht der Lauf ab, statt einen Preis zu raten.

```bash
python -m playbook analyze --csv path/to/reviews.csv
```

`--category` kannst du weglassen. Der Default ist `drinkware_tumbler`, und das ist derzeit auch die einzige Kategorie in `templates/taxonomy.yaml`. Der Bericht beginnt mit **LIVE / 实时分析**. Das heißt: ein konfiguriertes Modell wurde aufgerufen.

### Ohne Code

Teile wenige Bewertungen mit `templates/labeling_prompt.md` von Hand und rechne die Priorität mit `templates/scoring_sheet.md`. Für einen kleinen Stapel reichen diese beiden Dateien. Installation und die Befehle oben brauchst du dafür nicht.

### Tests und das Auswertungsskript

Die drei Wege oben hängen nicht an den Tests. Wenn du den Code lokal prüfen willst, installierst du die Dev-Abhängigkeit:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python eval/run_eval.py
```

Was das Auswertungsskript abdeckt, steht im [Qualitätsmaßstab](#qualitätsmaßstab).

### Dateien

- [English](README.md)
- [简体中文](README.zh-CN.md)
- [日本語](README.ja.md)
- [Annotationsleitfaden](docs/standard/annotation-guide.md)
- [Schema der Meinung](schema/opinion_unit.schema.json)
- [Schema der Bewertung](schema/review.schema.json)
- [Aspektliste](templates/taxonomy.yaml)
- [Anleitung zum Labeln von Hand](templates/labeling_prompt.md)
- [Bewertungsbogen](templates/scoring_sheet.md)
- [Extraktionsprompt](prompts/extract.md) (`extract-v0.1`, Owner-Lauf auf H01-H20)
- [Verify-Prompt](prompts/verify.md) (`verify-v0.1`, Owner-Lauf auf H15, H16, H20)
- [Annotationstabelle](eval/annotation_sheet.csv) (synthetisch; A 223/223, B 223/223, entschieden 223/223)
- [Entschiedene Arbeitsmappe](eval/annotation_sheet.xlsx) (标注表, 怎么填金标, 裁定说明)
- [So wird annotiert](eval/annotation_sheet.md)
- [Modellausgaben des Owners](eval/model_outputs/README.md)
- [Auswertungsskript](eval/run_eval.py)
- [Ergebnisse](eval/results.md) (Kennzahlen der ganzen Tabelle bleiben 待测; H01-H20 und die drei Verify-Bewertungen werden getrennt verglichen)
- [Entwürfe der 20 schwierigen Fälle](eval/hard_examples_20_extractions.md)

## Datenquellen

Du kannst deine eigene CSV importieren. Für Live-Daten stellt der Maintainer dieses Repositorys, Pangolinfo, APIs für E-Commerce-Bewertungen bereit. Amazon-Bewertungen laufen über die separate Amazon Review API. TikTok Shop, Walmart, Costco, Best Buy, Sam’s Club, Target und Naver Shopping laufen über die reviewCollection API. TikTok Shop liefert nur 5 Bewertungen je Produkt und taugt deshalb nicht für eine Häufigkeitsstatistik.

Die Produktseite ist die [reviewCollection API](https://www.pangolinfo.com/review-collection-api/). Ein Pangolinfo-API-Key liefert für diese sieben Plattformen Produktbewertungen und Produktdetails, einschließlich der Bewertungsübersicht. Bewertungen und Übersicht (Durchschnitt, Anzahl, Sterneverteilung) kommen in derselben Antwort. Abgerechnet wird jede tatsächlich zurückgegebene, deduplizierte Bewertung mit 0,8 Punkten. Ein gültiges leeres Ergebnis ist 0 Punkte. Der Text bleibt in der Originalsprache der Plattform. Naver Shopping ist Koreanisch und bleibt unübersetzt. Du holst die Daten je Produkt, ohne Verkäuferkonto.

Leg ein kostenloses Konto an. Keine Kreditkarte und kein Verkaufsgespräch. Nach der Registrierung kopierst du den API-Key aus der Konsole. Im kostenlosen Kontingent sind 60 Credits pro Monat.

- [Englisch](https://tool.pangolinfo.com/#/en/system/login?mode=register)
- [Chinesisch](https://tool.pangolinfo.com/#/system/login?mode=register)

Die Antwortfelder sind `code`, `message`, `pointCost` und `data`. Der Pfad ist je Plattform ein anderer. Das Beispiel unten holt Target-Bewertungen. Die anderen Plattformen haben eigene Pfade. Überblick: [reviewCollection API Dokumentation](https://docs.pangolinfo.com/en-api-reference/reviewCollection/overview)

```bash
curl --request POST \
  --url https://scrapeapi.pangolinfo.com/api/v1/ecommerce/target/reviews \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{ "productId": "94409105", "page": 1, "pageSize": 50, "includeNative": true }'
```

`python -m playbook analyze --csv` liest nur eine lokale CSV und ruft Pangolinfo nicht auf. `PLAYBOOK_API_KEY` ist der Modellschlüssel für diese Analyse. Der Bearer-Token in der Anfrage oben ist der Pangolinfo-Daten-API-Key. Die geholten Bewertungen schreibst du in eine CSV mit denselben Spalten wie `samples/reviews.csv` und startest danach analyze.

## Grenzen

- Bewertungen sind eine selbst gewählte Stichprobe. Eine Erwähnungsrate ist keine Ausfallrate.
- KI irrt. Sarkasmus und nur angedeutete Beschwerden brauchen besonders einen zweiten Blick.
- Diese Methode erkennt nicht jede gefälschte Bewertung.

## Fragen

Warum nicht einfach die Sterne nehmen? Ein Stern ist ein Gesamturteil. Er sagt nicht, welches Teil gut ist und welches schlecht.

Geht das ohne Code? Ja. Nimm den Weg ohne Code unter [Anwendung](#anwendung): `templates/labeling_prompt.md` und `templates/scoring_sheet.md`.

Was ändert sich bei einer anderen Kategorie? Die Aspektliste und die Definitionen zum Schweregrad. Danach ziehst du neu und wertest neu aus.
