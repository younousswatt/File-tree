# tree.py

[![Python](https://img.shields.io/badge/python-3.6%2B-blue.svg)](https://www.python.org/)
![Plateformes](https://img.shields.io/badge/plateformes-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![Dépendances](https://img.shields.io/badge/d%C3%A9pendances-aucune-brightgreen)
![Licence](https://img.shields.io/badge/licence-MIT-green)

Une implémentation de la commande `tree` en **un seul fichier Python**, qui affiche l'arborescence d'un dossier de la même façon sur **Windows**, **Linux** et **macOS**. Aucune bibliothèque externe : uniquement la bibliothèque standard.

```
mon-projet
├── docs
│   └── guide.txt
├── src
│   ├── utils
│   │   └── helpers.py
│   └── main.py
├── lien -> src
└── README.md

3 dossiers, 4 fichiers
```

## Sommaire

- [Pourquoi ce projet](#pourquoi-ce-projet)
- [Fonctionnalités](#fonctionnalités)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [L'utiliser comme une vraie commande `tree`](#lutiliser-comme-une-vraie-commande-tree)
- [Comment ça marche](#comment-ça-marche)
- [Limites connues](#limites-connues)
- [Pistes d'amélioration](#pistes-damélioration)
- [Contribuer](#contribuer)
- [Licence](#licence)

## Pourquoi ce projet

La commande `tree` n'est pas installée par défaut sur toutes les distributions Linux, et la version de Windows est limitée (pas de limite de profondeur, pas de couleurs, pas de gestion des fichiers cachés). `tree.py` offre un comportement identique partout, avec un seul fichier à copier.

C'est aussi un bon exemple pour apprendre le parcours récursif d'une arborescence en Python.

## Fonctionnalités

- Affichage récursif des dossiers et sous-dossiers
- Dossiers listés en premier, puis tri alphabétique insensible à la casse
- Limitation de la profondeur avec `-L`
- Fichiers cachés en option avec `-a`, y compris ceux de Windows
- Mode « dossiers uniquement » avec `-d`
- Liens symboliques affichés avec leur cible, jamais suivis (pas de boucle infinie)
- Dossiers inaccessibles signalés par `[accès refusé]` au lieu de faire planter le programme
- Couleurs automatiques dans un terminal (dossiers en bleu, liens en cyan)
- Repli automatique en ASCII si la console ne gère pas l'Unicode
- Compteur final de dossiers et de fichiers

## Installation

Prérequis : **Python 3.6 ou plus récent**.

```bash
git clone https://github.com/VOTRE-UTILISATEUR/tree.py.git
cd tree.py
python tree.py --help
```

Le programme tient dans un seul fichier : tu peux aussi simplement télécharger `tree.py` et le placer où tu veux.

## Utilisation

```bash
python tree.py [dossier] [options]
```

Sans argument, le programme affiche le dossier courant.

| Option | Description |
| --- | --- |
| `dossier` | Dossier à afficher (par défaut : `.`) |
| `-L N`, `--level N` | Profondeur maximale (`N` >= 1) |
| `-a`, `--all` | Inclure les fichiers et dossiers cachés |
| `-d`, `--dirs-only` | Afficher uniquement les dossiers |
| `--ascii` | Utiliser des symboles ASCII (`\|--`, `` `-- ``) au lieu de `├──` |
| `--no-color` | Désactiver les couleurs |
| `-h`, `--help` | Afficher l'aide |

### Exemples

```bash
python tree.py                       # dossier courant
python tree.py /home/yunus           # un dossier précis (Linux)
python tree.py C:\Users\Yunus        # un dossier précis (Windows)
python tree.py -L 2                  # 2 niveaux maximum
python tree.py -a                    # avec les fichiers cachés
python tree.py -d -L 3               # dossiers uniquement, 3 niveaux
python tree.py --ascii > arbre.txt   # sauvegarder en texte simple
```

## L'utiliser comme une vraie commande `tree`

### Linux / macOS

```bash
chmod +x tree.py
sudo cp tree.py /usr/local/bin/tree
```

Ensuite, depuis n'importe quel dossier : `tree`, `tree -L 2`, etc.

Si la commande `tree` du système est déjà installée, nomme la tienne autrement (par exemple `ptree`).

### Windows

Windows possède déjà une commande `tree` native, qui est prioritaire. Crée un fichier `ptree.bat` dans un dossier présent dans ton `PATH` :

```bat
@python "C:\chemin\vers\tree.py" %*
```

Ensuite : `ptree`, `ptree -L 2`, etc.

## Comment ça marche

### Vue d'ensemble

```
main()
 ├── lit les arguments (argparse) et vérifie que le dossier existe
 ├── choisit les symboles (Unicode ou ASCII) et décide d'activer les couleurs
 ├── affiche la racine
 ├── walk()  <-- parcours récursif, une fois par dossier
 │     ├── scandir()  : liste le contenu du dossier
 │     ├── filtre     : cachés, dossiers seulement
 │     ├── trie       : dossiers d'abord, puis ordre alphabétique
 │     └── pour chaque entrée : affiche la ligne, puis se rappelle sur les sous-dossiers
 └── affiche le total de dossiers et de fichiers
```

### 1. Lister un dossier avec `os.scandir`

```python
with os.scandir(path) as it:
    entries = list(it)
```

`os.scandir` renvoie des objets `DirEntry`. Contrairement à `os.listdir`, chaque entrée porte déjà son type (fichier, dossier, lien), souvent sans appel système supplémentaire. C'est ce qui rend le parcours rapide, même sur de gros dossiers.

### 2. Filtrer et trier

```python
entries.sort(key=lambda e: (not e.is_dir(follow_symlinks=False), e.name.lower()))
```

La clé de tri est un tuple. `not e.is_dir()` vaut `False` (donc 0) pour un dossier et `True` (donc 1) pour un fichier : les dossiers passent donc avant les fichiers. À l'intérieur de chaque groupe, le tri se fait sur le nom en minuscules, pour que `Readme` et `readme` ne soient pas séparés.

### 3. Construire les branches avec un préfixe

C'est le coeur de l'affichage. Chaque appel à `walk` reçoit un `prefix` : le texte à écrire devant chaque ligne du niveau courant.

Pour chaque entrée, on choisit un connecteur :

- `├── ` si d'autres entrées suivent dans ce dossier
- `└── ` si c'est la dernière

Puis, pour les enfants d'un sous-dossier, on prolonge le préfixe :

- `│   ` si le dossier **n'est pas** le dernier (la branche continue plus bas)
- `    ` (4 espaces) si le dossier **est** le dernier (plus rien à relier)

```python
walk(entry.path, prefix + (space if is_last else pipe), depth + 1, ...)
```

Exemple détaillé :

```
racine
├── a          prefix = ""        connecteur "├── "   (a n'est pas le dernier)
│   └── b      prefix = "│   "    connecteur "└── "   (b est le dernier de a)
└── c          prefix = ""        connecteur "└── "   (c est le dernier)
    └── d      prefix = "    "    connecteur "└── "   (pas de barre, c est le dernier)
```

Comme `a` n'est pas le dernier, ses enfants héritent de `│   ` qui prolonge la ligne verticale. Comme `c` est le dernier, ses enfants héritent d'espaces : aucune ligne parasite ne descend sous `c`.

### 4. La récursion et la profondeur

`walk` s'appelle elle-même sur chaque sous-dossier en incrémentant `depth`. Quand l'option `-L` est donnée, la fonction s'arrête dès que `depth > level`, sans même lister le dossier : les niveaux trop profonds ne sont pas lus, ce qui économise du temps.

### 5. Ne jamais suivre les liens

```python
is_dir = entry.is_dir(follow_symlinks=False)
```

Avec `follow_symlinks=False`, un lien symbolique vers un dossier n'est pas considéré comme un dossier : il est affiché avec sa cible (`lien -> src`) mais le programme n'y descend pas. Sans cette précaution, un lien qui pointe vers un dossier parent ferait tourner le programme à l'infini.

Sur Python 3.12 et plus, les jonctions Windows sont aussi détectées via `DirEntry.is_junction()`.

### 6. Fichiers cachés : deux conventions

| Système | Règle |
| --- | --- |
| Linux / macOS | le nom commence par un point (`.git`, `.env`) |
| Windows | l'attribut `FILE_ATTRIBUTE_HIDDEN` est positionné sur le fichier |

La fonction `is_hidden` applique la règle du point partout, et ajoute la lecture de l'attribut Windows (`st_file_attributes`) quand `os.name == "nt"`.

### 7. Compatibilité Windows / Linux

| Problème | Solution dans le code |
| --- | --- |
| Console Windows qui ne sait pas afficher `├──` | On teste `"├── └── │".encode(sys.stdout.encoding)` ; en cas d'échec, repli sur `\|-- `, `` `-- `` |
| Couleurs ANSI non activées sur Windows 10+ | `os.system("")` active le mode terminal virtuel |
| Séparateurs de chemin `\` et `/` | Aucun chemin n'est découpé à la main : on passe par `os.scandir` et `entry.path` |
| Redirection vers un fichier ou un pipe | Couleurs coupées si `sys.stdout.isatty()` est faux, ou si `NO_COLOR` est défini |

### 8. Gestion des erreurs

- `PermissionError` : la ligne `[accès refusé]` est affichée à la place du contenu, le parcours continue.
- Autre `OSError` : le message système est affiché de la même façon.
- `Ctrl+C` : sortie propre avec le code 130.
- Sortie fermée par le programme qui lit (`python tree.py | head`) : `BrokenPipeError` est interceptée, sans trace d'erreur.

### 9. Le comptage

Chaque dossier rencontré incrémente `counts["dirs"]`, chaque entrée qui n'est pas un dossier incrémente `counts["files"]`. Les liens symboliques comptent donc comme des fichiers.

## Limites connues

- Les jonctions Windows ne sont détectées que sur Python 3.12 et plus. Sur les versions plus anciennes, elles peuvent être parcourues comme de vrais dossiers.
- Le parcours est récursif : Python limite la profondeur d'appels (1000 par défaut). Une arborescence de plus de ~1000 niveaux imbriqués n'est pas supportée.
- Les liens symboliques sont comptés comme des fichiers dans le total final.
- Les noms de fichiers avec des caractères non affichables par le terminal peuvent mal s'afficher.

## Pistes d'amélioration

- Afficher la taille des fichiers (`-s`)
- Filtrer par motif (`-P "*.py"`)
- Ignorer les dossiers lourds (`node_modules`, `.git`) via `--ignore`
- Export en JSON ou en Markdown
- Version itérative (avec une pile) pour supprimer la limite de récursion
- Tests automatisés avec `pytest`

## Contribuer

Les contributions sont les bienvenues.

1. Fork le dépôt
2. Crée une branche : `git checkout -b ma-fonctionnalite`
3. Commit tes changements : `git commit -m "Ajoute ma fonctionnalité"`
4. Pousse la branche : `git push origin ma-fonctionnalite`
5. Ouvre une Pull Request

## Licence

Distribué sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.
