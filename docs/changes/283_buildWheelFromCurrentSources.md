# Sestavení aktuálního wheelu z úplného Git archivu

19. prosince 2026.

T053-S04 / T053-AC04. Související distribuce bez toolchainu je popsaná v
T003-S11-W01 / T003-S11-W01-AC01.
Výchozí hlavní větev pro ověření `111759b6d67461be9b018a2f2a4a872534668910`.
Prvotní reprodukce a oprava také ověřeny na
`2fda5080d2d9b5a18bbd16cb8e0075a9f11003b7`.

## Problém a změna

Úplný Git archiv obsahoval osm verzovaných souborů z výstupu setuptools v
`build/lib/kgmaker/`. Archiv nastavil stejný čas souborů zdrojové a odvozené
kopii. Sestavení wheelu převzalo šest zastaralých modulů, mezi nimi `cli.py`.
Instalace wheelu uspěla, ale jeho CLI vrátilo při příkazu `upgrade` kód 2
s chybou `invalid choice: 'upgrade'`.

Oprava odebere osm odvozených souborů ze zdrojového stromu a
přidá ukotvené pravidlo `/build/` do kořenového `.gitignore`. Čistý zdrojový
archiv obsahuje balíček z `src/kgmaker` a podklady exporterů v
`workers/build/`. Na existující pracovní kopii se starým lokálním
`build/lib` se vztahuje postup s novou kopií zdrojů. Návod, specifikace
T053 a inventáře doplňují kontrolu úplného archivu a skutečně instalovaného CLI.

## Ověření

- RED. Úplný Git archiv výchozí větve, offline sestavení pomocí
  `python -m pip wheel --no-deps --no-build-isolation --no-index` a
  offline instalace do samostatného venv. Kontrola ZIP našla šest rozdílných
  Python modulů oproti `src/kgmaker`. `cli.py` odpovídalo verzovanému
  `build/lib`. Instalovaný `upgrade` skončil kódem 2.
- GREEN. Stejný postup nad stromem s opravou. Všech 121 Python souborů ve
  wheelu odpovídá zdrojům a všech šest distribuovaných souborů exporterů
  odpovídá `workers/build/`. V izolovaném Python cíli skončily příkazy
  `init`, `scan --no-docs`, `status` a `upgrade` kódem 0. Uložený graf
  má kontext `SOURCE_ONLY`; `upgrade` zachoval jeho bajty a čas změny.
  Cíl běžel s PATH omezenou na venv.
- PASS. `python -m pytest -q tests/test_installation_distribution.py
  tests/test_installation.py`, v Cloud Environment na CPythonu 3.13,
  60 PASS / 0 SKIP. `git diff --cached --check` a kontrola pravidel
  `git check-ignore` prošly. `workers/build/` zůstává mezi sledovanými
  zdroji a fixture výstupy mají původní pravidla.
- NOT_RUN v tomto ověření. Volitelný nativní runtime/compiler build,
  Windows, živí hostitelé, úplná testová sada a GitHub Actions.

## Příklad

```bash
kgmaker_release_src=$(mktemp -d)
kgmaker_release_dist=$(mktemp -d)
git archive HEAD | tar -xf - -C "$kgmaker_release_src"
python -m pip wheel --no-deps --no-build-isolation --no-index \
  --wheel-dir "$kgmaker_release_dist" "$kgmaker_release_src"
```

[Kontrakt T053](../tasks/53_manageProjectInstallation.md) ·
[Správa instalace](../project-installation.md) ·
[Instalace mimo checkout a volitelné workery](../compiler-inspection.md#instalace-mimo-checkout).
