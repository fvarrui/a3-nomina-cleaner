import argparse
import sys
from pathlib import Path
import shutil


def is_repeated_dir(path: Path, root: Path) -> bool:
    """
    Devuelve True si el nombre del directorio `path` ya aparece en su ruta
    relativa respecto a `root`. Por ejemplo, para raíz `/a`:
    - `/a/docs/x/docs/y` -> `docs` está repetido
    - `/a/a` NO cuenta (la repetición se evalúa solo respecto a los ancestros)
    """
    try:
        rel = path.relative_to(root)
    except Exception:
        # Si no es relativo a root (no debería ocurrir), considerar ruta completa
        rel = path

    parts = rel.parts
    if not parts:
        return False

    name = parts[-1]
    ancestors = parts[:-1]
    return name in ancestors


def scan_and_cleanup(root: Path, test_mode: bool) -> int:
    """Recorre `root` en profundidad. Si encuentra un directorio cuya ruta
    contiene su propio nombre previamente, lo elimina (o lo reporta en test).

    Devuelve el número de directorios marcados (eliminados o reportados).
    """
    count = 0

    # Recorremos con topdown=True para poder modificar `dirnames` y evitar descender
    for current_root, dirnames, _ in os_walk_safe(root):
        current_root_path = Path(current_root)

        # Iteramos sobre una copia para poder mutar `dirnames`
        for d in list(dirnames):
            d_path = current_root_path / d
            if is_repeated_dir(d_path, root):
                count += 1
                if test_mode:
                    print(f"[TEST] Eliminar: {d_path}")
                else:
                    try:
                        shutil.rmtree(d_path)
                        print(f"Eliminado: {d_path}")
                    except Exception as exc:
                        print(f"Error eliminando {d_path}: {exc}", file=sys.stderr)
                # Evitar seguir explorando ese subárbol
                try:
                    dirnames.remove(d)
                except ValueError:
                    # Ya fue removido; ignorar
                    pass

    return count


def os_walk_safe(root: Path):
    """Wrapper de os.walk que no sigue enlaces simbólicos.
    Separado para aislar import y facilitar pruebas.
    """
    import os

    return os.walk(root, topdown=True, followlinks=False)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Recorre un árbol de directorios y elimina subdirectorios cuyo nombre "
            "aparece repetido en su propia ruta desde la raíz indicada."
        )
    )
    parser.add_argument(
        "path",
        type=Path,
        help="Ruta raíz a explorar",
    )
    parser.add_argument(
        "--test",
        "-t",
        action="store_true",
        help="Modo prueba: no elimina, solo informa qué se eliminaría",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    root = args.path.resolve()

    if not root.exists():
        print(f"La ruta no existe: {root}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"La ruta no es un directorio: {root}", file=sys.stderr)
        return 2

    found = scan_and_cleanup(root, args.test)
    if args.test:
        print(f"[TEST] Directorios marcados: {found}")
    else:
        print(f"Directorios eliminados: {found}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

