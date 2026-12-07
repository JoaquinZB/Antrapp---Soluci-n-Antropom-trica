import io
import sys

if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

from aplicacion.escritorio import principal

if __name__ == "__main__":
    raise SystemExit(principal())