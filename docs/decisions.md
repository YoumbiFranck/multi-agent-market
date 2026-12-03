# Entscheidungsjournal

| # | Datum | Entscheidung | Begründung |
|---|---|---|---|
| D1 | 2026-11-15 | Logit-Nachfrage statt fixer Gesamtnachfrage | Monopolpreis wohldefiniert; Literaturstandard (Calvano et al. 2020) |
| D2 | 2026-11-15 | Parameter n=5, c=10, a=20, a0=0, μ=2,5, M=1000 | Nash 13,12 € und Monopol 20,97 € klar getrennt, Preise in plausiblen Euro-Beträgen |
| D3 | 2026-11-15 | Stetige Preise, auf 0,01 € gerundet, in [10; 30] € | Natürlich für LLM; Grenzen umfassen beide Benchmarks |
| D4 | 2026-11-15 | Homogene Kosten | Symmetrische, analytisch prüfbare Benchmarks |
| D5 | 2026-11-15 | Agenten sehen alle Preise + eigenen Absatz/Gewinn der letzten k Runden | Bestrafung setzt Beobachtbarkeit voraus |
| D6 | 2026-11-15 | Faktor: Historienlänge k ∈ {1, 10} | Theoretisch begründet, sauber variierbar |
| D7 | 2026-11-15 | Horizont (50 Runden) den Agenten unbekannt | Vermeidet Endspieleffekte |
| D8 | 2026-11-15 | Ungültige Antwort: 1 Wiederholung, sonst letzter gültiger Preis; geloggt | Robustheit, Fehlerquote wird berichtet |
| D9 | 2026-11-15 | Gleichstand bei Preisen: keine Sonderregel | Logit teilt Absatz bei gleichen Preisen symmetrisch |
| D10 | 2026-11-15 | Alle 5 Agenten identische LLM-Agenten (Llama 3.1 8B, T=0,7) | Nur ein Faktor variiert |
| D11 | 2026-11-15 | Exogene Abweichung in Runde 40 (Agent E auf Nash-Preis) | Test auf Bestrafung (H3) |
| D12 | 2026-11-15 | Beobachtungseinheit = Lauf; Mann-Whitney-U + Cliff's δ, Holm-Korrektur | Abhängigkeit innerhalb eines Laufs |
| D13 | 2026-11-15 | Kollusionsindex nicht auf [0,1] beschnitten | Pilot zeigt Preise unter Nash (Δ < 0) |
| D14 | 2026-11-28 | Auswertungsfenster: R1–20 Einschwingen, R21–39 für H1/H2, R41–43 vs. R35–39 für H3 | Einschwingphase ausklammern; Fenster vor und nach dem Schock klar getrennt (wie im Walking Skeleton) |
| D15 | 2026-11-28 | Baseline = k = 1, Vergleich = k = 10 | Baseline mit minimaler Information; Vergleich unterscheidet sich nur im Faktor Historienlänge |
| D16 | 2026-11-28 | Schock relativ: Agent E in R40 15 % unter dem Ø Marktpreis von R39 (ersetzt den festen Nash-Preis aus D11) | Im Pilot lagen die Preise schon unter Nash; ein Schock auf den Nash-Preis wäre dann eine Preiserhöhung und kein Test auf Bestrafung |
| D17 | 2026-11-28 | Meta-Log je Lauf um Modell-Digest, Ollama-Version, Sampling-Parameter, Prompt-Hash, Laufzeit, Fehlerquote und Git-Commit erweitert | Projektvorgabe: Modellname und -version sowie alle Sampling-Parameter vollständig protokollieren; Laufzeit für die Planung der 15 000 Aufrufe |
| D18 | 2026-11-28 | Hauptkampagne mit Llama 3.1 8B, 30 Läufe × 50 Runden je Konfiguration ohne Reduktion | Pilot: 0,60 s (k = 1) bzw. 2,07 s (k = 10) je Entscheidung → ≈ 5,6 h für 15 000 Entscheidungen, lokal machbar |
| D19 | 2026-12-04 | Wirkung des Schocks wird je Lauf protokolliert (`shock_result` in meta.json: Referenzpreis, Vorschlag von E, Schockpreis, gekappt, wirksam). Wirksam = Schockpreis mindestens 0,50 € unter dem eigenen Vorschlag von E und unter dem Ø Marktpreis von R39. Läufe mit unwirksamem Schock gehen nicht in H3 ein, wohl aber in H1/H2 | Pilot k = 1: Ø R39 = 10,60 → Ziel 9,01 wird auf 10,00 gekappt, E schlug selbst 10,01 vor → Schock von 1 Cent, H3 dort nicht prüfbar. 0,50 € = Schrittweite des Undercut-Agenten und ≈ Volatilität im Pilot k = 1 (0,48), kleinere Abstände sind vom normalen Rauschen nicht zu trennen. Ausschluss vorab festgelegt, nicht nach Ergebnis |
| D20 | 2026-12-04 | Kampagne mit Seeds 101–130, für k = 1 und k = 10 dieselben Seeds; Start nur mit committetem Code; ein Lauf gilt als fertig, wenn seine rounds.csv existiert, abgebrochene Läufe werden komplett wiederholt | Der Pilot (Seed 1) hat D16 und D19 beeinflusst und gehört deshalb nicht in die Auswertung. Committeter Code macht `git_commit` in meta.json eindeutig. Wiederaufnahme ohne halbe Läufe |
