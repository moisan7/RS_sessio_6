"""Models i errors del domini de Song in a Second."""

from dataclasses import dataclass


class ErrorJoc(Exception):
    """Error d'una operació de l'API amb el codi HTTP associat (RNF-03)."""

    def __init__(self, missatge, codi=400):
        super().__init__(missatge)
        self.missatge = missatge
        self.codi = codi


class ErrorCataleg(Exception):
    """Error en carregar el catàleg des del CSV (RF-03, RF-04)."""


@dataclass(frozen=True)
class Canco:
    """Cançó del catàleg (SPECIFICATIONS.md, apartat 3.1)."""

    id: int
    titol: str
    artista: str
    album: str
    any: int
    genere: str
    dificultat: int
    fitxer: str

    @classmethod
    def desde_fila(cls, fila):
        """Crea una cançó a partir d'una fila de la base de dades."""
        return cls(**{camp: fila[camp] for camp in cls.__dataclass_fields__})
