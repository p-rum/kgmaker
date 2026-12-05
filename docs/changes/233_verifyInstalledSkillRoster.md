# Opravit ověření instalovaných skillů

Výchozí revize `1c4dcd7421aa8f53d422058d000538f46819e506` navazuje na sloučení T059. [PR #216](https://github.com/p-rum/kgmaker/pull/216)

## T059-S02 / T059-AC01 a T059-AC02

Společný test čisté instalace po sloučení očekával osm vstupů. Katalog i uživatelský návod obsahují devět podporovaných skillů. `tests/test_skills.py` teď vyžaduje všech devět konkrétních vstupních cest a dál ověřuje instalovaný obsah, výpis příkazu a lokální Markdown odkazy. `kgmaker init` a `kgmaker upgrade` dál používají stávající katalog a šablony. Příklad ověření je `kgmaker init --root /cesta/k/novemu/projektu`.

- Na výchozí revizi selhal `test_init_installs_complete_skills_and_local_references` na porovnání 9 s 8. Běh měl 1 FAIL a raw exit 1.
- Na opraveném zdroji prošlo `python -m pytest -q tests/test_skills.py tests/test_installation.py tests/test_installation_distribution.py` s 87 PASS, 0 SKIP a raw exit 0. Prošel skutečný offline build a životní cyklus instalovaného wheelu. Všechny čtyři spravované soubory T059 mají stejný obsah jako jejich Python šablony.
- Sada `python -m pytest -q tests/test_skills.py tests/test_completion.py tests/test_completion_handoff.py` po opravě vykázala 72 PASS, 0 SKIP a raw exit 0.
- Hostitelský scénář T059-AC03, úplná projektová sada a nezávislé review opravy mají v tomto zdrojovém ověření stav `NOT_RUN`.

Úprava inventáře a stavové matice vymezuje ověřený instalační rozsah. Návod už popisuje devět skillů a odpovídající příkazy. Zadání a CLI kontrakt zůstávají platné. [Uživatelský návod](../agent-skills.md)
