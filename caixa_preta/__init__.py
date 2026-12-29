"""A caixa-preta dos agentes de IA."""
from .registro import Diario, conferir, ler
from .mascara import ocultar
from .resumo import chamadas

__all__ = ["Diario", "conferir", "ler", "ocultar", "chamadas"]
__version__ = "0.1.0"
