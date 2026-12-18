# 06 - Packaging, CI et outillage

## Constats

| ID | Gravité | Sujet | Statut |
|---|---|---|---|
| OPS-01 | Critique | Paquet importable nommé `linter` | Corrigé |
| OPS-02 | Haute | Pas de `[build-system]`, backend setuptools legacy, licence dépréciée | Corrigé |
| OPS-03 | Haute | `requires-python = ">=3.14,<3.15"` | Corrigé |
| OPS-04 | Basse | Version statique `0.1.0`, pas de `--version` | Corrigé |
| OPS-05 | Haute | Absent de PyPI malgré le job de publication | Reporté |
| OPS-06 | Haute | Flux de release beta cassé, changelog beta incorrect | Écarté |
| OPS-07 | Moyenne | Chaîne d'approvisionnement de la CI | Corrigé |
| OPS-08 | Basse | Erreurs dans `.pre-commit-config.yaml` | Corrigé |
| OPS-09 | Basse | `pyrightconfig.json` lié au devcontainer | Écarté |
| OPS-10 | Basse | Résidus de template dans `pyproject.toml` | Corrigé |
| OPS-11 | Moyenne | CI mono-version, mono-OS | Partiel |
| OPS-12 | Basse | Le workflow `action.yml` teste `@main`, pas le commit courant | Corrigé |
| OPS-13 | Basse | commitlint interdit corps et trailers | Écarté |

### OPS-01 - Nom du paquet importable [Vérifié] - Critique

**Statut : Corrigé.** `0644b5e` : paquet renommé en `src/docstring_linter/`, tests en `tests/docstring_linter/`, `[project.scripts] docstring-linter = "docstring_linter.cli:main"`, `ruff.src`, per-file-ignores, `pyrightconfig.json` et chaînes de module des tests mis à jour [Vérifié : 615 tests, groupes prek `github-src` et `github-tests` ; le wheel de `uv build` ne contient que `docstring_linter/`, `top_level.txt` vaut `docstring_linter` ; `docstring-linter --version` et `python -m docstring_linter.cli --list-rules` fonctionnent].

Le wheel installe un paquet top-level `linter` :

```text
linter/__init__.py
linter/ast_parser.py
linter/cli.py
...
docstring_linter-0.1.0.dist-info/top_level.txt
```

`linter` est un nom générique : toute autre distribution qui installe un module `linter` écrase ou est écrasée par celui-ci dans le même environnement, sans avertissement. C'est à corriger **avant** la première publication PyPI, car le renommage casse ensuite les imports des utilisateurs.

Correctif : `src/docstring_linter/`, `[project.scripts] docstring-linter = "docstring_linter.cli:main"`, et mise à jour de `pythonpath`, `pyrightconfig.json`, `ruff.src`, tests.

### OPS-02 - Build backend [Vérifié] - Haute

**Statut : Corrigé.** Licence corrigée (`3fabd8d`) : `license = "MIT"`, `license-files = ["LICENSE"]` et classifier de licence retiré, setuptools avertissant aussi que les classifiers de licence sont dépréciés [Vérifié : `uv build` sans avertissement de dépréciation, le wheel déclare `License-Expression: MIT` et embarque `LICENSE`]. `e3b37e0` : `[build-system]` déclaré avec `requires = ["uv_build>=0.11.24,<0.12"]` et `build-backend = "uv_build"`. `uv_build` plutôt que `hatchling`, car le projet est déjà piloté par uv et que la disposition `src/docstring_linter/` est celle que `uv_build` attend par défaut : aucune configuration supplémentaire. Borne basse alignée sur `[tool.uv] required-version`, borne haute sur la mineure suivante, comme le fait `uv init` [Vérifié : `uv init --lib` avec uv 0.11.32 écrit `uv_build>=0.11.32,<0.12.0`]. [Vérifié : `uv build` passe par le backend uv ; le wheel contient les mêmes fichiers `docstring_linter/` qu'avec setuptools, sans `top_level.txt`, et `entry_points.txt` déclare `docstring-linter = docstring_linter.cli:main` ; le sdist ne contient plus `setup.cfg` ni `.egg-info` ; `pip install` du dépôt, comme dans `action.yml`, et `docstring-linter --version` fonctionnent ; 615 tests, groupes prek `github-src` et `github-tests`].

`pyproject.toml` n'a pas de `[build-system]`. `uv build` retombe sur setuptools et émet :

```text
SetuptoolsDeprecationWarning: `project.license` as a TOML table is deprecated
```

Correctif :

```toml
[build-system]
requires = ["uv_build>=0.11,<0.13"]
build-backend = "uv_build"

[project]
license = "MIT"
license-files = ["LICENSE"]
```

Les bornes de `uv_build` sont à ajuster à la version réellement utilisée [Non vérifié]. `hatchling` est une alternative équivalente.

### OPS-03 - Versions Python [Vérifié] - Haute

**Statut : Corrigé.** `7a98192` : `requires-python = ">=3.13,<3.15"`, `from __future__ import annotations` dans les modules annotés de `src/` et `tests/`, ruff et pyright ciblent 3.13 [Vérifié : 615 tests et l'auto-lint passent sous 3.13.18 et 3.14.6]. `59e52a7` : borne haute retirée (`requires-python = ">=3.13"`), classifier 3.15 [Vérifié : 615 tests, pylint, ruff, vulture et l'auto-lint passent sous 3.15.2, sortie le 9 octobre 2026 selon le blog d'Astral ; un fichier en syntaxe 3.15 (`lazy import`, dépliage dans une compréhension) passe avec l'outil lancé en 3.15 et donne une erreur de syntaxe, code 2, lancé en 3.14]. Décision : 3.12 écarté (`PurePath.full_match` et `os.process_cpu_count` datent de 3.13, une réécriture du matching des chemins n'est pas justifiée). Le blocage concerne surtout l'installation dans l'environnement d'un projet (`uv add --dev`, `pip install`) : lancé en outil isolé (`uvx`, `uv tool`), uv choisit un interpréteur compatible [Vérifié : `uvx` sans `--python` sur une machine en 3.13 utilise 3.14 ; `uv add --dev` dans un projet `>=3.12` échoue].

`requires-python = ">=3.14,<3.15"`.

- **Borne haute** : bloque l'installation sur 3.15 dès sa sortie, prévue en octobre 2026 selon le calendrier PEP 790 [Non vérifié]. Plafonner `requires-python` est déconseillé car pip et uv choisissent alors d'anciennes versions ou échouent [Non vérifié].
- **Borne basse** : exclut 3.10 à 3.13, encore majoritaires. Pour un linter, c'est l'environnement de l'utilisateur qui compte (pre-commit, CI, IDE).

Pourquoi 3.14 est nécessaire aujourd'hui [Vérifié par lecture] :

1. Annotations évaluées paresseusement (PEP 649) : `LinterConfig.for_path(...) -> LinterConfig` (`config.py:308`) référence la classe dans son propre corps, et les modules de règles importent `CodeEntity`, `LintError`, `ParsedDocstring` uniquement sous `TYPE_CHECKING` (`rules/args.py:9-10`, `rules/docstring.py:9-10`, `rules/attributes.py:9-10`, `reporter.py:13-15`).
2. `PurePath.full_match` (Python 3.13+) dans `config.py:231`.

Coût de l'élargissement à 3.10+ [Déduit] : `from __future__ import annotations` en tête de chaque module, et une fonction de glob maison (`fnmatch` segment par segment, ou `glob.translate` disponible depuis 3.13). Limite inhérente et acceptable : l'outil ne peut pas parser une syntaxe plus récente que son interpréteur.

Recommandation : `requires-python = ">=3.10"` (ou `>=3.12` pour limiter l'effort), sans borne haute, avec une matrice CI (OPS-11).

### OPS-04 - Version [Vérifié] - Basse

**Statut : Corrigé.** `pyproject.toml` déclare le placeholder `0.0.0` (`6f9161d`) : la version n'est posée qu'au build de release, depuis le tag, et rien n'est commité [Vérifié : `uv version v1.2.3 --dry-run` donne `0.0.0 => 1.2.3`]. `--version` affiche la version du paquet installé (`600c401`), donc `0.0.0` hors d'un wheel de release : une version tirée de Git n'est pas retenue. Constat d'origine : `pyproject.toml` déclarait `0.1.0`, y compris au tag `v0.9.0` [Vérifié par `git show v0.9.0:pyproject.toml`].

`version = "0.1.0"` est figée ; la CI la remplace au build depuis le tag (`uv version ${{ github.ref_name }}`, `publish-release.yml`). En local et depuis Git, l'outil se déclare `0.1.0` alors que le dernier tag est `v0.9.0`. Aucun `--version`.

Correctif : `--version` via `importlib.metadata.version("docstring-linter")` ; optionnellement une version dynamique depuis Git (`hatch-vcs`, `uv-dynamic-versioning` [Non vérifié]).

### OPS-05 - PyPI [Vérifié] - Haute

**Statut : Reporté.** Cause vérifiée dans le log du job "Publish to PyPI" de `v0.9.0` : `invalid-publisher`, aucun trusted publisher déclaré sur PyPI (le projet n'existe pas, 404 sur `pypi.org/pypi/docstring-linter/json`). À faire après le lot 0 : déclarer un pending publisher (`bastgau` / `docstring-linter` / `publish-release.yml` / environnement `pypi`), liens du README déjà passés en URL complètes (DOC-06), ne pas relancer le job de `v0.9.0`.

Le job `pypi-publish` existe (trusted publishing, environnement `pypi`), 4 releases stables sont publiées sur GitHub (`v0.3.0`, `v0.4.0`, `v0.5.0`, `v0.9.0`, vérifié via l'API), mais `pip index versions docstring-linter` ne renvoie rien. Soit l'environnement `pypi` / le trusted publisher n'est pas configuré, soit le job échoue [Déduit, logs non consultés]. Le nom semble libre [Déduit].

C'est le principal frein de distribution : sans PyPI, pas de `pip install`, pas de `uvx docstring-linter`, pas de résolution de version par pre-commit hors Git.

À faire dans l'ordre : OPS-01, OPS-02, OPS-03, puis publication.

### OPS-06 - Flux de release beta [Déduit] - Haute

**Statut : Écarté.** Correctifs proposés (condition sur le job `build`, `git describe` pour le changelog beta) et refusés.

`publish-release.yml` :

```yaml
guard:
  needs: tests
  if: ${{ !contains(github.ref_name, '-') }}   # skipped for beta tags
build:
  needs: [tests, guard]                        # no if: condition
```

Selon la sémantique GitHub Actions, un job dont une dépendance est `skipped` est lui-même ignoré, sauf condition explicite (`if: ${{ !cancelled() && ... }}`) [Non vérifié ici, comportement documenté]. Pour un tag `v1.0.0-beta.1`, `guard` est ignoré, donc `build` et `github-publish` aussi : aucune pré-release n'est créée, contrairement à `RELEASE.md`. Aucune pré-release n'existe sur le dépôt [Vérifié], ce qui est cohérent mais ne prouve pas le défaut (aucun tag beta n'a été poussé [Vérifié]).

Second défaut : pour un tag beta, l'étape `last_stable` est ignorée, `PREVIOUS` est vide, et le changelog contient **tout l'historique** (`git log HEAD`) au lieu des commits depuis le tag précédent annoncés par `RELEASE.md`.

Correctif :

```yaml
build:
  needs: [tests, guard]
  if: ${{ !cancelled() && needs.tests.result == 'success' && contains(fromJSON('["success", "skipped"]'), needs.guard.result) }}
```

Et pour le changelog beta, prendre le tag précédent quel qu'il soit : `git describe --tags --abbrev=0 HEAD^`.

### OPS-07 - Chaîne d'approvisionnement [Vérifié] - Moyenne

**Statut : Corrigé.** `649cff4` (secrets et `permissions`), `e279d73` (archive dotenv-linter vérifiée par sha256 en CI, installateur épinglé dans `scripts/install.sh`), `190b2a4` (30 actions épinglées par SHA). Exécuté sur un runner GitHub : run `47519559900` de `ci.yml` sur `b1801d6`, jobs Lint, Tests et Build en succès [Vérifié par l'API GitHub].

- `lint.yml` et `scripts/install.sh` exécutent `curl -sSfL https://raw.githubusercontent.com/dotenv-linter/dotenv-linter/master/install.sh | sudo sh` : script récupéré depuis une branche mobile et exécuté en root. Le binaire est épinglé (`v4.0.0`), pas l'installeur. Épingler l'URL sur un tag ou un SHA, ou utiliser une action dédiée.
- Actions épinglées par tag majeur (`actions/checkout@v7`, ...) et non par SHA. Dependabot est configuré pour `github-actions`, ce qui rend l'épinglage par SHA peu coûteux à maintenir.
- `tests: secrets: inherit` (`ci.yml`, `publish-release.yml`) transmet tous les secrets alors que seul `CODECOV_TOKEN` est utilisé. Déclarer `secrets: CODECOV_TOKEN: ${{ secrets.CODECOV_TOKEN }}`.
- Pas de `permissions:` au niveau de `ci.yml` (défaut du dépôt appliqué) [Déduit].

### OPS-08 - `.pre-commit-config.yaml` [Vérifié] - Basse

**Statut : Corrigé.** `df890b2` : `groups: [local]` et `files: ^src/`. `ec8445a` : commentaires de section en anglais.

- Hook `mixed-line-ending` : `groups: [locals]` au lieu de `[local]`, il ne s'exécute donc jamais dans le groupe `local`.
- Hook `pyright-src` : pas de filtre `files: ^src/`, contrairement aux autres hooks "src" ; il reçoit aussi les fichiers de `tests/` quand ils sont modifiés.
- Commentaires de sections en français (le reste du dépôt est en anglais).

### OPS-09 - `pyrightconfig.json` [Vérifié] - Basse

**Statut : Écarté.** `16f6a59`. Chemin du devcontainer conservé (choix du projet).

`"venv": "/workspaces/docstring-linter/.venv"` est un chemin du devcontainer. Ailleurs, pyright affiche `venv /workspaces/docstring-linter/.venv subdirectory not found`. Remplacer par `"venvPath": "."`, `"venv": ".venv"`.

### OPS-10 - Résidus dans `pyproject.toml` [Vérifié] - Basse

**Statut : Corrigé.** Sections sqlfluff supprimées (`df890b2`). Décisions : `line-length = 200` conservé ; groupes `github-src`/`github-tests` conservés, car Dependabot met à jour les trois groupes en un commit (vérifié sur `0957240`) et `uv lock` refuse deux versions différentes d'un même outil entre groupes (vérifié sur une copie).

- `[tool.sqlfluff.core]` et `[tool.sqlfluff.indentation]` (dialecte `mariadb`) : sans rapport avec le projet.
- `[tool.pylint.format] max-module-lines = 1100` et `line-length = 200` : choix assumé, mais 200 colonnes réduit la lisibilité en revue et masque BUG-14 dans les docstrings du projet.
- Groupes `github-src` et `github-tests` qui dupliquent les versions de `dev` : trois endroits à mettre à jour par bump (visible dans l'historique des commits Dependabot).

### OPS-11 - Matrice CI [Vérifié] - Moyenne

**Statut : Partiel.** `59e52a7`, `b67e1d5` : `tests.yml` lance d'abord lints et tests sur la version de dev (`vars.PYTHON_VERSION`), avec l'envoi de la couverture, puis, si ce job passe, les tests seuls sur 3.13 et 3.15 (`fail-fast: false`, `UV_PYTHON` fixé par job) ; un job `Check results` (`b954abb`) résume le tout pour garder un nom de check stable. Job Windows écarté.

Une seule version Python (`vars.PYTHON_VERSION`), un seul OS (`ubuntu-latest`). Après OPS-03, ajouter une matrice de versions et au moins un job Windows : le code manipule des chemins (`Path.match`, `full_match`, `Path.resolve()` dans le format `traceback`) dont le comportement diffère selon les séparateurs [Déduit].

### OPS-12 - Test de l'action [Vérifié] - Basse

**Statut : Corrigé.** `41181d3`. Le workflow utilise `uses: ./` et teste donc le commit courant.

`.github/workflows/action.yml` utilise `bastgau/docstring-linter@main`, donc la version déjà poussée sur `main`, pas le commit testé. `uses: ./` testerait le code de la PR ou du push courant.

### OPS-13 - commitlint [Vérifié] - Basse

**Statut : Écarté.** Règle conservée ; les commits de la branche ont été réécrits sans corps ni trailers.

`.commitlintrc.mjs` impose `body-empty: always` et `footer-empty: always`. Cela interdit d'expliquer le "pourquoi" d'un changement dans le commit et bloque les trailers standards (`Co-authored-by`, `Signed-off-by` hors Dependabot, `Fixes #N`). Choix de projet, mais coûteux pour la traçabilité : à rediscuter.

## Points positifs

- Pipeline structuré en workflows réutilisables (`lint`, `tests`, `build`, `action`).
- Verrouillage des dépendances (`uv.lock`) et hook `uv lock --check`.
- Dependabot pour `uv` et `github-actions`.
- Publication PyPI prévue en trusted publishing (pas de token stocké).
- Garde "release stable uniquement depuis `main`".
- Hooks de sécurité locaux (`detect-private-key`, fichiers interdits).
