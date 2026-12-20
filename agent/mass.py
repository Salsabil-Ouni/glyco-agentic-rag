"""Deterministic glycan mass calculator (extra tool / extra agent).

LLMs are unreliable at multi-step arithmetic; this computes monoisotopic masses and m/z exactly.
"""
import re

WATER, METHYL = 18.010565, 14.015650
# monoisotopic residue mass, number of free OH/NH methylated in permethylation
RESIDUES = {"hex": (162.052824, 3), "hexnac": (203.079373, 3), "dhex": (146.057909, 2),
            "neuac": (291.095417, 5), "neugc": (307.090331, 6)}
ALIASES = {"hex": "hex", "hexose": "hex", "man": "hex", "gal": "hex", "glc": "hex",
           "hexnac": "hexnac", "glcnac": "hexnac", "galnac": "hexnac",
           "dhex": "dhex", "fuc": "dhex", "fucose": "dhex", "deoxyhexose": "dhex",
           "neuac": "neuac", "neu5ac": "neuac", "sia": "neuac", "neugc": "neugc", "neu5gc": "neugc"}
ADDUCTS = {"H": 1.007276, "Na": 22.989218, "K": 38.963158, "NH4": 18.033826, "-H": -1.007276}


def parse_composition(text: str) -> dict[str, int]:
    """'Hex5HexNAc4Fuc1NeuAc2' or 'Hex5 HexNAc4 NeuAc2' -> {'hex': 5, 'hexnac': 4, ...}"""
    compact = re.sub(r"[\s()_:,\-]+", "", text)
    names = sorted(ALIASES, key=len, reverse=True)
    token = re.compile(rf"({'|'.join(names)})(\d+)", re.I)
    comp, pos = {}, 0
    for m in token.finditer(compact):
        if m.start() != pos:
            break
        key = ALIASES[m.group(1).lower()]
        comp[key] = comp.get(key, 0) + int(m.group(2))
        pos = m.end()
    if not comp or pos != len(compact):
        raise ValueError(f"Cannot read the composition '{text}'. Expected for example Hex5HexNAc4Fuc1NeuAc2.")
    return comp


def glycan_mass(comp: dict[str, int], permethylated: bool = False) -> float:
    """Monoisotopic neutral mass with a free reducing end."""
    mass = WATER + (2 * METHYL if permethylated else 0)
    for residue, n in comp.items():
        base, sites = RESIDUES[residue]
        mass += n * (base + (sites * METHYL if permethylated else 0))
    return mass


def mz(mass: float, adduct: str = "Na", charge: int = 1) -> float:
    if adduct not in ADDUCTS:
        raise ValueError(f"Unknown adduct '{adduct}'. Use one of {', '.join(ADDUCTS)}.")
    if not 1 <= charge <= 6:
        raise ValueError("The charge must be between 1 and 6.")
    return (mass + charge * ADDUCTS[adduct]) / charge
