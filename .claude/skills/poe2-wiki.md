---
name: poe2-wiki
description: Cerca informazioni sulla wiki ufficiale di Path of Exile 2 (poe2wiki.net). Usa questa skill quando l'utente chiede dettagli su meccaniche, uniques, gemme, boss, Spirit, Ward o qualsiasi altro aspetto di PoE 2 che non trovi nei dati locali di PoB2.
user_invocable: true
---

# PoE 2 Wiki Lookup

Cerca informazioni su **Path of Exile 2** usando la wiki ufficiale della community: `poe2wiki.net`.

## Istruzioni

1. Costruisci la query di ricerca in base alla richiesta dell'utente.
2. Usa `WebSearch` con `allowed_domains: ["www.poe2wiki.net"]` per trovare le pagine rilevanti.
3. Se serve il contenuto completo di una pagina, usa `WebFetch` sull'URL trovato per estrarre i dettagli.
4. Rispondi nella lingua dell'utente, citando la fonte con un link alla pagina wiki.

## Esempi di utilizzo

- `/poe2-wiki Spirit` — cerca come funziona la meccanica Spirit in PoE 2.
- `/poe2-wiki Stormweaver` — cerca l'ascendancy della Sorceress.
- `/poe2-wiki Ward` — cerca la meccanica Ward e come si scala.

## Note

- La wiki di PoE 2 e' `www.poe2wiki.net` (separata da quella di PoE 1).
- Per PoE 1 usa la skill `/poe-wiki`.
- Dopo la risposta, includi sempre il link alla pagina sorgente.
