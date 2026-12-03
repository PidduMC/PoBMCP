---
name: poe-wiki
description: Cerca informazioni sulla wiki ufficiale di Path of Exile 1 (poewiki.net). Usa questa skill quando l'utente chiede dettagli su meccaniche, uniques, gemme, boss, league o qualsiasi altro aspetto di PoE 1 che non trovi nei dati locali di PoB.
user_invocable: true
---

# PoE 1 Wiki Lookup

Cerca informazioni su **Path of Exile 1** usando la wiki ufficiale della community: `poewiki.net`.

## Istruzioni

1. Costruisci la query di ricerca in base alla richiesta dell'utente.
2. Usa `WebSearch` con `allowed_domains: ["www.poewiki.net"]` per trovare le pagine rilevanti.
3. Se serve il contenuto completo di una pagina, usa `WebFetch` sull'URL trovato per estrarre i dettagli.
4. Rispondi nella lingua dell'utente, citando la fonte con un link alla pagina wiki.

## Esempi di utilizzo

- `/poe-wiki Ashes of the Stars` — cerca l'amuleto unico e riporta i mod.
- `/poe-wiki come funziona il bleed` — cerca la meccanica bleeding.
- `/poe-wiki Vaal Pact` — cerca la keystone e spiega l'effetto.

## Note

- La wiki di PoE 1 e' `www.poewiki.net` (NON `pathofexile.fandom.com`, che e' obsoleta).
- Per PoE 2 usa la skill `/poe2-wiki`.
- Dopo la risposta, includi sempre il link alla pagina sorgente.
