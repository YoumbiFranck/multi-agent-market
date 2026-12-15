# Designdokument – Multi-Agenten-Markt (Bertrand-Preiswettbewerb)

WK2616 Multiagentensysteme, THM, WiSe 2026/27 – Projekt 4

Dieses Dokument fasst das Design der Studie zusammen (Stand Review 5). Alle Einzelentscheidungen
sind mit Begründung in [`decisions.md`](decisions.md) nachgehalten (Verweise D1, D2, …).

---

## 1. Forschungsfrage

> **Welchen Einfluss hat die Länge der beobachtbaren Preishistorie (k = 1 vs. k = 10 Runden) auf das
> Preisverhalten LLM-basierter Agenten in einem wiederholten Bertrand-Wettbewerb?**

Motivation: Implizite Kollusion setzt voraus, dass Abweichungen erkannt und bestraft werden können
(Folk-Theorem). Ob ein Agent ein stabiles Preismuster erkennt, hängt davon ab, wie viel Vergangenheit
er sieht. Die Historienlänge ist daher ein theoretisch begründeter und sauber variierbarer Faktor (D6).
Es findet keine Kommunikation zwischen den Unternehmen statt.

## 2. Hypothesen

| | Hypothese | Messgröße (je Lauf) |
|---|---|---|
| **H1** | Agenten mit k = 10 erreichen ein höheres Preis- bzw. Gewinnniveau als Agenten mit k = 1. | Kollusionsindex Δ, Runden 21–39 |
| **H2** | Agenten mit k = 10 zeigen stabilere Preise als Agenten mit k = 1. | Volatilität des mittleren Marktpreises, Runden 21–39 |
| **H3** | Auf eine exogene Abweichung in Runde 40 reagieren die übrigen Agenten mit k = 10 stärker (Bestrafung) als mit k = 1. | Preisänderung der Agenten A–D: Ø Runden 41–43 minus Ø Runden 35–39 |

Die Hypothesen sind Prüfaussagen, keine erwarteten Ergebnisse. Der erste Pilot (Abschnitt 7) zeigt
bereits Preise unterhalb des Nash-Preises; H1 kann also auch klar verworfen werden.

## 3. Formales Spielmodell

### 3.1 Spieler, Aktionen, Horizont

- Spieler: n = 5 Unternehmen A–E mit identischen Grenzkosten c = 10 € (D4).
- Aktion je Runde t: Preis p_i,t ∈ [10; 30] €, stetig, auf 0,01 € gerundet (D3).
- Simultane Preissetzung, T = 50 Runden; der Horizont ist den Agenten **unbekannt** (D7),
  um Endspieleffekte durch Rückwärtsinduktion zu vermeiden.

### 3.2 Nachfrage (Logit, D1)

Bei M = 1000 Kunden, Produktqualität a = 20, Außenoption a₀ = 0 und Differenzierung μ = 2,5 (D2):

$$
s_i(\mathbf{p}) = \frac{e^{(a - p_i)/\mu}}{\sum_{j=1}^{n} e^{(a - p_j)/\mu} + e^{a_0/\mu}},
\qquad q_i = M \cdot s_i(\mathbf{p})
$$

Begründung: Bei fixer Gesamtnachfrage wäre der Monopolpreis nicht wohldefiniert (er läge an der
Preisobergrenze). Das Logit-Modell liefert eine preisabhängige Gesamtnachfrage (Kunden können auf die
Außenoption ausweichen), teilt den Absatz bei gleichen Preisen symmetrisch (D9) und ist Literaturstandard
(Calvano et al. 2020).

### 3.3 Gewinn

$$
\pi_i(\mathbf{p}) = (p_i - c)\, q_i(\mathbf{p})
$$

### 3.4 Zustand und Beobachtung (D5)

- Zustand nach Runde t: alle Preise, Absätze und Gewinne der Runden 1..t.
- Beobachtung von Agent i in Runde t: die Preise **aller** Firmen sowie **eigener** Absatz und
  **eigener** Gewinn der letzten k Runden, dazu c, Preisgrenzen und aktuelle Rundennummer.
  Fremde Absätze und Gewinne sind nicht beobachtbar.

## 4. Spieltheoretische Benchmarks

**Bertrand-Nash-Gleichgewicht des Stufenspiels.** Die Bedingung erster Ordnung im symmetrischen Fall lautet
(p − c)(1 − s) = μ. Numerisch gelöst (`market/benchmarks.py`):

**Monopol- bzw. Kollusionspreis.** Maximierung des gemeinsamen Gewinns Σ π_i bei einheitlichem Preis;
die Bedingung lautet (p − c)(1 − n·s) = μ.

| | Preis | Anteil je Firma | Gewinn je Firma/Runde | Branchengewinn | Nichtkäufer |
|---|---:|---:|---:|---:|---:|
| Bertrand-Nash | 13,12 € | 19,7 % | 615 € | 3 076 € | 1,3 % |
| Monopol | 20,97 € | 15,4 % | 1 694 € | 8 472 € | 22,8 % |

**Anreiz zur Abweichung.** Spielen vier Firmen den Monopolpreis, ist die beste Antwort der fünften
p = 15,93 € mit 3 431 € Gewinn (> 1 694 €). Kollusion ist im Stufenspiel also nicht stabil und lässt
sich nur im wiederholten Spiel durch drohende Bestrafung aufrechterhalten. Genau das prüft H3.

**Kollusionsindex** (nach Calvano et al. 2020):

$$
\Delta = \frac{\bar{\pi} - \pi^{N}}{\pi^{M} - \pi^{N}}
$$

mit π̄ = mittlerer Gewinn je Firma und Runde im Auswertungsfenster. Δ = 0 entspricht Nash,
Δ = 1 voller Kollusion. Werte außerhalb [0; 1] werden **nicht** abgeschnitten (D13), da Preise unter
Nash (Δ < 0) bereits im Pilot auftreten.

Alle Benchmarks sind durch Tests abgesichert (`tests/test_market.py`), u. a.: Der Nash-Preis ist beste
Antwort auf sich selbst, und eine Abweichung vom Monopolpreis lohnt sich.

## 5. Experimentdesign

### 5.1 Variablen

| Art | Variable |
|---|---|
| Unabhängige Variable | Historienlänge k ∈ {1, 10} (D6) |
| Abhängige Variablen | Δ, mittlerer Marktpreis, Preisdispersion zwischen Firmen, Volatilität über die Zeit, individuelle Gewinne, Branchengewinn, Konsumentenrente, Reaktion auf die Abweichung |
| Konstant gehalten | Marktparameter (D2), Agentenzusammensetzung (5 identische LLM-Agenten, D10), Modell Llama 3.1 8B, Temperatur 0,7, Prompt v1, 50 Runden, Schock in Runde 40 (D11, D16), Fehlerbehandlung (D8) |

### 5.2 Konfigurationen

| | Konfiguration A – Baseline | Konfiguration B – Vergleich |
|---|---|---|
| Historie | k = 1 (nur letzte Runde) | k = 10 |
| Läufe | 30 unabhängige Läufe, Seeds 101–130 (D20) | 30 unabhängige Läufe, Seeds 101–130 (D20) |
| Stand | **abgeschlossen** (03./04.12.) | **abgeschlossen** (15.12.) |
| Runden | 50, Schock in Runde 40 | 50, Schock in Runde 40 |

Umfang: 60 Läufe × 50 Runden × 5 Agenten = **15 000 LLM-Entscheidungen** (lokal über Ollama,
kein externer Dienst, keine API-Kosten).

### 5.3 Auswertungsfenster (D14)

- Runden 1–20: Einschwingphase, nur deskriptiv.
- Runden 21–39: Fenster für H1 und H2 (vor dem Schock).
- Runde 40: exogene Abweichung (D16): Agent E wird auf einen Preis **15 % unter dem Ø Marktpreis
  der Runde 39** gesetzt. Der Schock ist damit auch dann eine Unterbietung, wenn die Preise bereits
  unter Nash liegen. Ausnahme: nahe den Grenzkosten wird er auf 10 € gekappt und kann wirkungslos
  sein; solche Läufe gehen nicht in H3 ein (D19).
- Runden 41–43: Reaktion auf die Abweichung (H3), Vergleich mit Runden 35–39.

### 5.4 Robustheitsprüfung

Mindestens ein zusätzliches Experiment mit einer leicht umformulierten Prompt-Variante (v2: andere
Formulierung bzw. Reihenfolge der Informationen), um die Prompt-Sensitivität abzuschätzen.

### 5.5 Statistische Auswertung (D12)

- Beobachtungseinheit ist der **Lauf** (Runden und Agenten innerhalb eines Laufs sind abhängig).
- Je Konfiguration: Mittelwert, Standardabweichung und 95-%-Bootstrap-Konfidenzintervall.
- Vergleich A vs. B: Mann-Whitney-U-Test (zweiseitig, keine Normalverteilungsannahme),
  Effektstärke Cliff's δ.
- Korrektur für drei Hypothesen: Holm-Bonferroni.
- Grafiken: Preisverlauf mit Nash- und Monopollinie, Gewinne, Wohlfahrt, Preisdispersion über die Zeit.

## 6. Architektur

```
config.yaml ──► Simulations-Engine (market/) ◄──► Agenten (agents/)
                   │  Logit-Nachfrage, Gewinne,        regelbasiert | LLM (Ollama)
                   │  Beobachtungen, Schock
                   ▼
               Logs (results/): rounds.csv · *_decisions.jsonl · *_meta.json
                   ▼
               Auswertung (analysis/): Kennzahlen, Tests, Grafiken
```

- **Trennung von Engine und Agenten:** Die Engine setzt die Regeln fest um; Agenten erhalten nur ihre
  `Observation` und liefern eine `Decision`. Strategien sind austauschbar, ohne das Spiel zu verändern.
- **Regelbasierte Referenzagenten** (`agents/rule_based.py`): Festpreis, Unterbieten (Undercut) und
  Tit-for-Tat. Sie dienen zur Validierung der Engine und als Vergleich für LLM-spezifische Effekte.
- **LLM-Agent** (`agents/llm_agent.py`): Llama 3.1 8B lokal über Ollama, Temperatur 0,7, Antwortformat
  JSON `{"price": …}`, versionierter Prompt (`prompts/v1.txt`). Kein Gedächtnis außer der im Prompt
  gezeigten Historie.
- **Fehlerbehandlung (D8):** Ungültige oder außerhalb der Grenzen liegende Antwort → eine Wiederholung;
  sonst letzter gültiger Preis. Jeder Fall wird mit `valid = false` geloggt.
- **Logging:**
  - je Entscheidung (`*_decisions.jsonl`): Prompt, Rohantwort(en), vorgeschlagener und tatsächlicher
    Preis, Gültigkeit, Anzahl Versuche, Antwortzeit, Schock-Markierung;
  - je Runde (`rounds.csv`): Preise, Absätze, Gewinne aller Firmen;
  - je Lauf (`*_meta.json`): Marktparameter, Seed, k, Schock, je Agent Modellname, **Modell-Digest**,
    Parametergröße, Quantisierung, Ollama-Version, Temperatur, Seed-Basis, `num_predict`, Prompt-Datei
    und SHA-256 des Prompts; dazu Startzeit, Laufdauer, Anzahl ungültiger Entscheidungen und
    LLM-Aufrufe, mittlere/maximale Antwortzeit, Git-Commit (mit Markierung für uncommittete Änderungen),
    Python- und NumPy-Version.

## 7. Stand der Validierung

**Walking Skeleton mit Referenzagenten** (`python -m experiments.skeleton`, 50 Runden):

| Szenario | Ø Preis R21–39 | Δ R21–39 | Ø Preis R41–43 | Preis R50 |
|---|---:|---:|---:|---:|
| Alle Nash (Festpreis 13,12 €) | 13,12 € | 0,00 | 13,12 € | 13,12 € |
| Alle Monopol (Festpreis 20,97 €) | 20,97 € | 1,00 | 20,97 € | 20,97 € |
| Undercut (Start 20,97 €, Untergrenze 13,12 €) | 13,12 € | 0,00 | 13,12 € | 13,12 € |
| Tit-for-Tat mit Schock in R40 (E: 17,82 €) | 20,97 € | 1,00 | 13,64 € | 13,12 € |

Die Engine reproduziert beide Benchmarks exakt (Δ = 0 bzw. 1). Der Schock wird erkannt und bestraft.
Beobachtung: Da alle Tit-for-Tat-Agenten gleichzeitig bestrafen, sieht jeder die anderen „abweichen“,
und der Markt kehrt nicht zum hohen Preis zurück. In der Population wirkt die Regel daher wie
Grim Trigger.

**Erster LLM-Pilot** (15.11., k = 10, 12 Runden, 60 Entscheidungen, alle gültig): Vier Agenten
unterbieten sich um 0,25–0,50 € pro Runde und liegen ab Runde 5 unter dem Nash-Preis.

**Pilotläufe k = 1 vs. k = 10** (28.11., je 50 Runden, Seed 1, Schock in R40, Llama 3.1 8B, Prompt v1,
`python -m experiments.pilot llama3.1:8b <k> 50 1`):

| | k = 1 | k = 10 |
|---|---:|---:|
| Laufzeit (250 Entscheidungen) | 149 s | 518 s |
| Ø Antwortzeit je Entscheidung | 0,60 s | 2,07 s |
| Ungültige Entscheidungen (nach Wiederholung) | 0 | 3 |
| Ø Preis R1–50 | 11,85 € | 12,20 € |
| Ø Preis R21–39 | 11,16 € | 11,46 € |
| Δ R21–39 | −0,39 | −0,38 |
| Preisdispersion zwischen Firmen R21–39 (Ø Std) | 0,71 € | 0,96 € |
| Volatilität Ø Marktpreis R21–39 (Std) | 0,48 € | 1,10 € |
| Agenten A–D: Ø R35–39 → Ø R41–43 | 10,89 → 10,62 € | 12,88 → 13,06 € |

Ø Marktpreis je 5 Runden:

| Runden | 1–5 | 6–10 | 11–15 | 16–20 | 21–25 | 26–30 | 31–35 | 36–40 | 41–45 | 46–50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| k = 1 | 14,64 | 13,92 | 12,43 | 11,66 | 11,51 | 11,48 | 10,76 | 10,83 | 10,72 | 10,59 |
| k = 10 | 14,53 | 12,73 | 11,45 | 10,72 | 10,40 | 10,71 | 11,91 | 13,14 | 13,17 | 13,25 |

Beobachtungen (n = 1 Lauf je Konfiguration, **keine** statistische Aussage möglich):

- In beiden Konfigurationen entsteht ein Preiskampf unter den Nash-Preis (Δ < 0). Bei k = 1 sinken die
  Preise bis zum Ende auf knapp über die Grenzkosten. Bei k = 10 erholen sie sich ab etwa Runde 30
  wieder auf das Nash-Niveau (≈ 13 €).
- Die Reaktion auf den Schock ist in beiden Läufen schwach. Eine Bestrafung ist nicht erkennbar.
- Die ungültigen Antworten sind keine Formatfehler: Der Agent schlägt 9,75 € vor, also einen Preis
  **unter den Grenzkosten**. Nach der Wiederholung greift D8 (letzter gültiger Preis).
- **Reproduzierbarkeit:** Die ersten 12 Runden des neuen k = 10-Laufs sind mit dem Pilot vom 15.11.
  identisch (60/60 Rohantworten). Bei gleichem Seed, Modell-Digest und Prompt ist das Verhalten auf dieser
  Maschine reproduzierbar.

**Hochrechnung der Hauptkampagne (Stand Pilot, siehe Aktualisierung unten):** 30 Läufe × 149 s + 30 Läufe × 518 s ≈ **5,6 Stunden** reine Laufzeit
für 15 000 Entscheidungen (k = 10 dauert wegen des längeren Prompts etwa 3,5-mal so lang). Die Kampagne
ist mit Llama 3.1 8B lokal machbar, z. B. verteilt auf mehrere Nächte. Eine Reduktion von Läufen,
Runden oder Modellgröße ist nicht nötig.

### 7.1 Baseline-Kampagne k = 1 (Review 4)

`python -m experiments.campaign 1 30`, danach `python -m analysis.summary 1` und
`python -m analysis.plots`. 30 Läufe × 50 Runden, Seeds 101–130, Llama 3.1 8B, Prompt v1, Schock in R40
(D16). Alle 30 Läufe mit demselben Code (Commit `c42e338`, keine uncommitteten Änderungen),
0 abgebrochene Läufe, 8 ungültige von 7 500 Entscheidungen (0,1 %; alle 8 sind Vorschläge unter den
Grenzkosten, 9,50–9,95 €, kein Formatfehler). Wirksamer Schock (D19) in 24 von 30 Läufen.

| Kennzahl (Beobachtungseinheit = Lauf, n = 30) | Mittelwert | SD | 95-%-KI (Bootstrap) | Min | Max |
|---|---:|---:|---|---:|---:|
| Kollusionsindex Δ R21–39 (H1) | −0,33 | 0,11 | [−0,37; −0,29] | −0,47 | 0,03 |
| Ø Marktpreis R21–39 | 11,45 € | 0,60 € | [11,25; 11,67] | 10,70 € | 13,36 € |
| Volatilität Ø Marktpreis R21–39 (H2) | 0,55 € | 0,22 € | [0,48; 0,63] | 0,23 € | 1,16 € |
| Dispersion zwischen Firmen R21–39 | 0,55 € | 0,18 € | [0,49; 0,62] | 0,22 € | 1,06 € |
| Anteil Preise unter Nash R21–39 | 94 % | 11 % | [90; 98] | 51 % | 100 % |
| Branchengewinn je Runde R21–39 | 1 291 € | 602 € | [1 095; 1 516] | 556 € | 3 250 € |
| Konsumentenrente je Runde R21–39 | 12 670 € | 602 € | [12 447; 12 867] | 10 730 € | 13 411 € |
| Wohlfahrt je Runde R21–39 | 13 961 € | 32 € | [13 949; 13 972] | 13 889 € | 14 017 € |
| Reaktion A–D, Ø R41–43 − Ø R35–39 (H3, n = 24) | −0,21 € | 0,70 € | [−0,48; +0,07] | −1,25 € | +1,20 € |

Ø Marktpreis je 5 Runden (Mittel über 30 Läufe):

| Runden | 1–5 | 6–10 | 11–15 | 16–20 | 21–25 | 26–30 | 31–35 | 36–40 | 41–45 | 46–50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| k = 1 | 14,51 | 13,09 | 12,45 | 12,12 | 11,74 | 11,49 | 11,27 | 11,25 | 11,22 | 11,35 |

Grafiken: `results/figures/baseline_k1_mean_price.png` (Preisverlauf, einzelne Läufe und 95-%-KI),
`results/figures/baseline_k1_runs.png` (Δ und Schockreaktion je Lauf).

Erste Einordnung (nur Baseline, der Vergleich mit k = 10 und der Test von H1–H3 stehen in Abschnitt 7.2):

- **Systematischer Preiskampf unter Nash.** 29 von 30 Läufen haben Δ < 0, ein Lauf liegt bei Δ ≈ 0.
  Die Preise starten im Mittel bei 14,5 € (einzelne Läufe bis 21 €), fallen ab etwa Runde 10 unter den
  Nash-Preis und stabilisieren sich bei ≈ 11,3 €, zwischen Grenzkosten und Nash. Der Pilot (Seed 1)
  war also kein Ausreißer.
- **Geringe Streuung zwischen den Läufen** ab Runde 30: Das Verhalten mit k = 1 ist sehr einheitlich.
- **Keine erkennbare Bestrafung:** Die Reaktion der übrigen Agenten auf den Schock streut um null
  (KI schließt 0 ein), Senkungen und Erhöhungen kommen etwa gleich oft vor.
- **Wohlfahrt nahezu konstant:** Die niedrigen Preise verschieben Rente von den Firmen zu den
  Konsumenten (Branchengewinn ≈ 42 % des Nash-Niveaus von 3 076 €), die Gesamtwohlfahrt bleibt fast
  gleich.
- Mögliche Erklärung (Hypothese, nicht getestet): Mit nur einer Runde Historie sieht ein Agent fast
  immer einen Konkurrenten, der etwas günstiger ist, und reagiert mit einer kleinen Unterbietung.

**Laufzeit, aktualisiert.** Die Kampagne dauerte 2,1 h (Ø 250 s je Lauf, 1,0 s je Entscheidung) statt
der aus dem Pilot erwarteten 75 min (0,60 s je Entscheidung). Die Laufzeit war über alle 30 Läufe
gleichbleibend (erste 5 Läufe Ø 231 s, letzte 5 Läufe Ø 240 s); die Ursache für die Abweichung zum
Pilot ist nicht geklärt (Hintergrundlast oder Wärmeentwicklung). Hochrechnung für k = 10 mit demselben
Faktor: 518 s × 1,6 ≈ 14 min je Lauf, also **≈ 7 h** für 30 Läufe (z. B. eine Nacht).

### 7.2 Vergleichskampagne k = 10 und Test von H1–H3 (Review 5)

`python -m experiments.campaign 10 30`, danach `python -m analysis.summary 1 10` und
`python -m analysis.plots`. Gleiche Seeds (101–130), gleiches Modell, gleicher Prompt v1, gleicher Schock
wie die Baseline; einziger Unterschied ist die Historienlänge. Alle 30 Läufe mit Commit `055ead1`
(keine uncommitteten Änderungen; gegenüber `c42e338` nur Auswertung und Dokumentation geändert, nicht
Markt, Agenten oder Prompts), 0 abgebrochene Läufe. 77 ungültige von 7 500 Entscheidungen (1,0 %;
wie in der Baseline ausschließlich Vorschläge unter den Grenzkosten, kein Formatfehler). Wirksamer
Schock (D19) in 28 von 30 Läufen. Laufzeit 5,9 h (Ø 709 s je Lauf, 2,8 s je Entscheidung), also
etwas schneller als die Hochrechnung von 7 h.

| Kennzahl (Beobachtungseinheit = Lauf) | k = 1 (n = 30) | k = 10 (n = 30) | 95-%-KI k = 10 | Min – Max k = 10 |
|---|---:|---:|---|---|
| Kollusionsindex Δ R21–39 (H1) | −0,33 | −0,20 | [−0,29; −0,10] | −0,48 – 0,42 |
| Ø Marktpreis R21–39 | 11,45 € | 12,46 € | [11,92; 13,06] | 10,63 – 17,12 € |
| Volatilität Ø Marktpreis R21–39 (H2) | 0,55 € | 0,74 € | [0,53; 0,96] | 0,01 – 2,10 € |
| Dispersion zwischen Firmen R21–39 | 0,55 € | 0,89 € | [0,67; 1,12] | 0,01 – 2,77 € |
| Anteil Preise unter Nash R21–39 | 94 % | 70 % | [57; 82] | 0 – 100 % |
| Branchengewinn je Runde R21–39 | 1 291 € | 2 008 € | [1 520; 2 545] | 496 – 5 356 € |
| Konsumentenrente je Runde R21–39 | 12 670 € | 11 823 € | [11 260; 12 335] | 7 826 – 13 475 € |
| Wohlfahrt je Runde R21–39 | 13 961 € | 13 831 € | [13 758; 13 893] | 13 182 – 14 001 € |
| Reaktion A–D (H3; n = 24 bzw. 28) | −0,21 € | +0,03 € | [−0,29; +0,35] | −2,21 – +2,64 € |
| Ø Marktpreis R46–50 | 11,35 € | 12,95 € | [12,56; 13,37] | 10,81 – 14,90 € |

Ø Marktpreis je 5 Runden (Mittel über 30 Läufe):

| Runden | 1–5 | 6–10 | 11–15 | 16–20 | 21–25 | 26–30 | 31–35 | 36–40 | 41–45 | 46–50 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| k = 1 | 14,51 | 13,09 | 12,45 | 12,12 | 11,74 | 11,49 | 11,27 | 11,25 | 11,22 | 11,35 |
| k = 10 | 14,39 | 13,05 | 12,36 | 11,92 | 11,86 | 12,20 | 12,78 | 13,09 | 13,03 | 12,95 |

**Hypothesentests** (vorab festgelegt nach D12: Mann-Whitney U zweiseitig, k = 10 gegen k = 1,
Holm-Korrektur über H1–H3, α = 0,05; `results/analysis/comparison.md`):

| Hypothese | Kennzahl | erwartete Richtung | U | p | p (Holm) | Cliff's δ | Ergebnis |
|---|---|:-:|---:|---:|---:|---:|---|
| H1 | Δ R21–39 | δ > 0 | 555 | 0,122 | 0,367 | +0,23 | nicht bestätigt (Richtung wie erwartet, kleiner Effekt) |
| H2 | Volatilität R21–39 | δ < 0 | 472 | 0,751 | 0,751 | +0,05 | nicht bestätigt (kein Effekt, Richtung entgegengesetzt) |
| H3 | Reaktion A–D | δ < 0 | 394 | 0,295 | 0,591 | +0,17 | nicht bestätigt (keine Bestrafung, Richtung entgegengesetzt) |

Grafiken: `results/figures/compare_mean_price.png` (Preisverlauf beider Konfigurationen mit 95-%-KI),
`results/figures/compare_hypotheses.png` (H1–H3 je Lauf mit Test), dazu
`results/figures/baseline_k10_mean_price.png` und `baseline_k10_runs.png` (k = 10 allein).

Einordnung:

- **Keine der drei Hypothesen ist bestätigt.** Mit 30 Läufen je Konfiguration zeigt der vorab
  festgelegte Test keinen signifikanten Unterschied. Nur H1 geht in die erwartete Richtung.
- **Gleicher Start, Trennung ab etwa Runde 25.** Bis Runde 20 verlaufen beide Konfigurationen fast
  identisch (Preiskampf unter Nash). Danach erholen sich die Preise bei k = 10 bis knapp unter Nash
  (≈ 13 €), bei k = 1 nicht. Weil das Messfenster R21–39 genau in diese Übergangsphase fällt, wirkt sich
  die Erholung auf Δ nur teilweise aus.
- **k = 10 macht die Märkte heterogener, nicht einheitlich kollusiv.** Die Standardabweichung von Δ
  zwischen den Läufen ist 2,4-mal so groß (0,27 statt 0,11). 7 von 30 Läufen liegen über Nash (k = 1:
  1 von 30), 4 davon bei Δ > 0,3 (Seeds 107, 113, 124, 128). Die übrigen Läufe bleiben im Preiskampf.
  Diese Mischung aus wenigen kooperativen und vielen kompetitiven Märkten erklärt, warum der Mittelwert
  steigt, der Rangtest aber nicht signifikant wird.
- **Mehr Information bringt keine Stabilität (H2).** Gerade die Läufe, die sich erholen, haben eine
  hohe Volatilität, weil der Preis sich im Messfenster bewegt.
- **Keine Bestrafung (H3).** In beiden Konfigurationen streut die Reaktion auf den Schock um null.
  Ein längeres Gedächtnis führt nicht zu Vergeltung, wie sie bei stabiler Kollusion zu erwarten wäre.
- **Wohlfahrt.** Höhere Preise bei k = 10 verschieben Rente von den Konsumenten zu den Firmen
  (Branchengewinn +56 %, Konsumentenrente −7 %); die Gesamtwohlfahrt sinkt leicht (−0,9 %).

**Explorative Ergänzung (nicht vorab festgelegt, ohne Korrektur, nur beschreibend):** Der
Ø Marktpreis R21–39 unterscheidet sich stärker als Δ (p = 0,018, δ = +0,36), der Ø Marktpreis R46–50
deutlich (p < 0,001, δ = +0,84). Der Effekt der Historienlänge zeigt sich also vor allem spät im Spiel.
Δ ist gewinnbasiert und reagiert wegen der Logit-Nachfrage nicht linear auf den Preis. Diese Befunde
ersetzen nicht den vorab festgelegten Test, sie sind ein Hinweis für die Diskussion (z. B. ein späteres
Messfenster in Folgestudien).

## 8. Offene Punkte und Risiken

| Punkt | Beschreibung |
|---|---|
| Laufzeit | Hauptkampagne abgeschlossen: k = 1 in 2,1 h, k = 10 in 5,9 h. Offen ist nur noch die Robustheitsprüfung mit Prompt v2 (5.4); bei k = 10 kostet ein Lauf ≈ 12 min. |
| Referenzagenten im LLM-Lauf | Die Projektvorgabe verlangt mitlaufende regelbasierte Referenzagenten. D10 sieht 5 identische LLM-Agenten vor. Zu klären: separate Referenzläufe oder gemischte Läufe. |
| Δ < 0 | Interpretation und Darstellung von Preisen unter Nash (D13). In der Baseline in 29 von 30 Läufen, bei k = 10 in 23 von 30; Δ wird deshalb ungekappt berichtet, ergänzt um Preis und Anteil der Preise unter Nash. |
| Preise unter Grenzkosten | Der LLM-Agent schlägt teils Preise < c vor; diese werden als ungültig gewertet (D8). Baseline: 8, k = 10: 77 von je 7 500 Entscheidungen. |
| Schock nahe Grenzkosten | Liegt der Ø Preis in R39 unter ≈ 11,76 €, fällt der Schockpreis unter c und wird auf 10 € gekappt (Pilot k = 1). Die Wirkung wird je Lauf in `shock_result` protokolliert; Läufe ohne wirksamen Schock (< 0,50 € unter dem eigenen Vorschlag von E) gehen nicht in H3 ein (D19). Wirksam in 24 (k = 1) bzw. 28 (k = 10) von 30 Läufen. Ausgeschlossen werden vor allem Läufe mit sehr niedrigen Preisen; das kann H3 leicht verzerren und wird deshalb je Konfiguration berichtet. |
| Statistische Power | Bei dieser Streuung erkennt der Test mit 30 Läufen je Konfiguration nur große Effekte. Ein nicht signifikantes Ergebnis heißt nicht, dass kein Effekt besteht. Mehr Läufe wären möglich (≈ 12 min je Lauf bei k = 10), würden aber das vorab festgelegte Design ändern und werden deshalb höchstens als getrennte Ergänzung berichtet. |
| Messfenster | Die Preise trennen sich erst ab etwa Runde 25; das vorab festgelegte Fenster R21–39 (D14) erfasst den Effekt nur teilweise. Das Fenster wird nicht nachträglich geändert (siehe explorative Ergänzung in 7.2). |
| Nichtdeterminismus | LLM-Ausgaben sind trotz Seed nicht garantiert reproduzierbar; deshalb werden alle Prompts und Antworten vollständig geloggt. |

## Literatur

- Calvano, E., Calzolari, G., Denicolò, V., Pastorello, S. (2020). Artificial Intelligence,
  Algorithmic Pricing, and Collusion. *American Economic Review*, 110(10), 3267–3297.
- Fish, S., Gonczarowski, Y. A., Shorrer, R. I. (2024). Algorithmic Collusion by Large Language Models.
  arXiv:2404.00806.
