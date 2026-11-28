import sys

from .cli import main

# Garante acentos corretos no Windows quando a saída é redirecionada.
for fluxo in (sys.stdout, sys.stderr):
    if hasattr(fluxo, "reconfigure"):
        fluxo.reconfigure(encoding="utf-8")

sys.exit(main())
