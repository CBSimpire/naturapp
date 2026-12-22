# Natur og nytt – for farfar og farmor

En enkel nettside med dagens fugl, vær og soltider for Malm, fugler som er sett i nærheten, nyheter fra NRK Trøndelag og en hilsen fra familien.
GitHub henter nye data hver time, helt automatisk.

## Slik setter du det opp (ca. 15 minutter, enklest på PC)

1. **Lag en konto** på github.com om du ikke har en.
2. **Lag et nytt repository:** trykk **+** øverst til høyre og velg **New repository**. Kall det `naturapp`, velg **Public** og trykk **Create repository**.
3. **Last opp filene:** pakk ut zip-filen. Trykk **uploading an existing file** og dra inn alt *unntatt* mappen `.github`: `index.html`, `config.json`, `manifest.json`, `ikon.png`, `README.md` og mappene `data` og `scripts`. Trykk **Commit changes**.
4. **Legg inn den automatiske oppdateringen.** Mappen `.github` er skjult på mange maskiner, så den legges inn for hånd:
   - Trykk **Add file → Create new file**.
   - Skriv dette som filnavn: `.github/workflows/oppdater.yml`
   - Lim inn innholdet fra filen med samme navn i zip-filen, og trykk **Commit changes**.
5. **Slå på nettsiden:** gå til **Settings → Pages**. Under **Source** velger du **GitHub Actions**.
6. **Tilpass `config.json`** (trykk på filen og deretter blyanten):
   - `kontakt_for_met`: bytt `DITT-BRUKERNAVN` med GitHub-brukernavnet ditt. MET (Yr) krever at de som henter vær oppgir hvem de er.
   - `hilsen`: skriv en hilsen til farfar og farmor.
   - `nedtelling`: dato (ÅÅÅÅ-MM-DD) og tekst. Fjern datoen hvis dere ikke vil ha nedtelling.
7. **Start første kjøring:** gå til **Actions**, velg **Oppdater og publiser** og trykk **Run workflow**. Etter et par minutter ligger siden på
   `https://DITT-BRUKERNAVN.github.io/naturapp/`
8. **På iPad eller telefon:** åpne adressen i Safari, trykk **Del** (firkanten med pil) og så **Legg til på Hjem-skjerm**. Da får de et eget ikon som en app.

## Valgfritt: fuglesang

Knappen «Hør sangen» vises når appen har en nøkkel til xeno-canto.org:
1. Lag en gratis konto på xeno-canto.org og hent API-nøkkelen fra kontosiden din.
2. Gå til **Settings → Secrets and variables → Actions → New repository secret** i GitHub.
3. Navn: `XENO_CANTO_KEY`. Verdi: nøkkelen. Lagre.

## Godt å vite

- **Bytte sted:** endre `sted`, `lat` og `lon` i `config.json`.
- **Flere fugler:** legg til i `data/fugler.json`. `mnd` er månedene fuglen vises i.
- **Fuglefunnene** kommer fra Artsobservasjoner via GBIF og kan ligge noen dager etter.
- **Pause:** GitHub stopper automatiske kjøringer hvis det ikke har skjedd noe i repoet på 60 dager. Du får en e-post, og da holder det å trykke **Enable** under Actions (eller endre hilsenen, det er jo koselig uansett).
- Data: vær og sol fra MET Norge (Yr), fugler fra Artsdatabanken/GBIF, bilder fra Wikipedia, lyd fra xeno-canto, nyheter fra NRK.
