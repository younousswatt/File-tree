import argparse
import os
import stat
import sys
def get_symbols(ascii_only):
    """Retourne (branche, dernière branche, barre verticale, espace)."""
    if not ascii_only:
        try:
            "├── └── │".encode(sys.stdout.encoding or "ascii")
            return "├── ", "└── ", "│   ", "    "
        except (UnicodeEncodeError, LookupError):
            pass  # console qui ne gère pas l'Unicode -> repli sur l'ASCII
    return "|-- ", "`-- ", "|   ", "    "


def colorize(text, code, enabled):
    return f"\033[{code}m{text}\033[0m" if enabled else text


def use_color(no_color_flag):
    if no_color_flag or os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if os.name == "nt":
        os.system("")  # active les séquences ANSI dans le terminal Windows 10+
    return True

def is_hidden(entry):
    if entry.name.startswith("."):
        return True
    if os.name == "nt":
        try:
            attrs = entry.stat(follow_symlinks=False).st_file_attributes
            return bool(attrs & stat.FILE_ATTRIBUTE_HIDDEN)
        except (OSError, AttributeError):
            return False
    return False


def is_link(entry):
    """Lien symbolique ou jonction Windows (pour éviter les boucles infinies)."""
    if entry.is_symlink():
        return True
    is_junction = getattr(entry, "is_junction", None)  # Python 3.12+
    return bool(is_junction and is_junction())


def walk(path, prefix, depth, opts, symbols, counts, color):
    if opts.level is not None and depth > opts.level:
        return

    branch, last, pipe, space = symbols

    try:
        with os.scandir(path) as it:
            entries = list(it)
    except PermissionError:
        print(f"{prefix}{last}[accès refusé]")
        return
    except OSError as err:
        print(f"{prefix}{last}[erreur : {err.strerror}]")
        return

    if not opts.all:
        entries = [e for e in entries if not is_hidden(e)]
    if opts.dirs_only:
        entries = [e for e in entries if e.is_dir(follow_symlinks=False)]

    # Dossiers d'abord, puis tri alphabétique insensible à la casse
    entries.sort(key=lambda e: (not e.is_dir(follow_symlinks=False), e.name.lower()))

    for i, entry in enumerate(entries):
        is_last = i == len(entries) - 1
        connector = last if is_last else branch

        link = is_link(entry)
        is_dir = entry.is_dir(follow_symlinks=False)

        name = entry.name
        if is_dir:
            name = colorize(name, "1;34", color)  # bleu gras
        elif link:
            name = colorize(name, "36", color)  # cyan
        if link:
            try:
                name += f" -> {os.readlink(entry.path)}"
            except OSError:
                pass

        print(f"{prefix}{connector}{name}")

        if is_dir and not link:
            counts["dirs"] += 1
            walk(
                entry.path,
                prefix + (space if is_last else pipe),
                depth + 1,
                opts,
                symbols,
                counts,
                color,
            )
        elif not is_dir:
            counts["files"] += 1
def main():
    parser = argparse.ArgumentParser(
        description="Affiche l'arborescence d'un dossier (comme la commande tree)."
    )
    parser.add_argument("path", nargs="?", default=".", help="dossier à afficher (défaut : .)")
    parser.add_argument("-L", "--level", type=int, metavar="N", help="profondeur maximale")
    parser.add_argument("-a", "--all", action="store_true", help="inclure les fichiers cachés")
    parser.add_argument("-d", "--dirs-only", action="store_true", help="dossiers uniquement")
    parser.add_argument("--ascii", action="store_true", help="utiliser des symboles ASCII")
    parser.add_argument("--no-color", action="store_true", help="désactiver les couleurs")
    opts = parser.parse_args()

    if opts.level is not None and opts.level < 1:
        parser.error("--level doit être >= 1")

    root = opts.path
    if not os.path.isdir(root):
        print(f"Erreur : '{root}' n'est pas un dossier valide.", file=sys.stderr)
        return 1

    color = use_color(opts.no_color)
    symbols = get_symbols(opts.ascii)
    counts = {"dirs": 0, "files": 0}

    print(colorize(root, "1;34", color))
    walk(root, "", 1, opts, symbols, counts, color)

    d, f = counts["dirs"], counts["files"]
    summary = f"\n{d} dossier{'s' if d > 1 else ''}"
    if not opts.dirs_only:
        summary += f", {f} fichier{'s' if f > 1 else ''}"
    print(summary)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except BrokenPipeError:  
        sys.exit(0)
