"""One-off preparation of the SQL seed data from public datasets.

Run:  python sql/fetch_glygen.py
Writes sql/seed/{proteins,glycans,glycosylations}.csv. These CSV files are committed, so this script
is NOT needed to run the project: it documents where the data comes from and how it was selected.

Sources:
- GlyGen reviewed datasets (https://data.glygen.org): glycosylation sites from UniCarbKB and GlyConnect,
  glycan masses, classifications and compositions;
- UniProt (https://rest.uniprot.org): gene, recommended name, length and mass of the proteins.

Selection rules:
- 18 well-studied human glycoproteins (PROTEINS);
- sites with a known position and an identified glycan (GlyTouCan accession);
- glycans made only of Hex, HexNAc, Fuc and Neu5Ac, with a known mass;
- glycans reported on at least MIN_PROTEINS of these proteins, so that joins are informative.
"""
import csv
import json
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, CACHE = HERE / "seed", HERE / ".cache"
GLYGEN = "https://data.glygen.org/ln2data/releases/data/current/reviewed"
UNIPROT = "https://rest.uniprot.org/uniprotkb/accessions?fields=accession,gene_primary,protein_name,length,mass&accessions="
MIN_PROTEINS = 3
PROTEINS = ["P02763", "P01857", "P02787", "P00738", "P01588", "P00533", "P07911", "P02765", "P01009",
            "P02790", "P05155", "P01871", "P01876", "P02751", "P07288", "P01033", "P00450", "P02749"]


def dataset(name: str):
    """Rows of a GlyGen dataset (downloaded once into sql/.cache)."""
    path = CACHE / f"{name}.csv"
    if not path.exists():
        print("downloading", name)
        urllib.request.urlretrieve(f"{GLYGEN}/{name}.csv", path)
    with open(path, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def write(name: str, header: list[str], rows: list) -> None:
    with open(SEED / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])
    print(f"{name}.csv: {len(rows)} rows")


def main() -> None:
    SEED.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)

    masses = {r["glytoucan_ac"]: round(float(r["glycan_mass"]), 2) for r in dataset("glycan_masterlist") if r["glycan_mass"]}
    comps = {}
    for r in dataset("glycan_monosaccharide_composition"):
        values = [r[c] or "0" for c in ("Hex", "HexNAc", "dHex", "NeuAc", "Count")]
        if not all(v.isdigit() for v in values):   # open compositions such as "4+" are excluded
            continue
        *main4, total = map(int, values)
        if sum(main4) == total:          # no other residue (NeuGc, sulfate...)
            comps[r["glytoucan_ac"]] = main4

    evidence, residues, carried_by = defaultdict(set), {}, defaultdict(set)
    for source in ("human_proteoform_glycosylation_sites_unicarbkb", "human_proteoform_glycosylation_sites_glyconnect"):
        for r in dataset(source):
            protein, glycan, pos = r["uniprotkb_canonical_ac"].split("-")[0], r["saccharide"], r["glycosylation_site_uniprotkb"]
            if protein in PROTEINS and pos.isdigit() and glycan in comps and glycan in masses:
                key = (protein, glycan, int(pos))
                evidence[key].add((r["xref_key"], r["xref_id"]))
                residues[key] = r["amino_acid"].capitalize()   # the sources mix "Asn" and "asn"
                carried_by[glycan].add(protein)
    keep = {g for g, p in carried_by.items() if len(p) >= MIN_PROTEINS}
    print(f"{len(evidence)} site records, {len(carried_by)} glycans, {len(keep)} kept")

    kinds = defaultdict(set)
    for r in dataset("glycan_classification"):
        if r["glytoucan_ac"] in keep:
            kinds[r["glytoucan_ac"]] |= {r["glycan_type"], r["glycan_subtype"]}

    def first(g: str, options: tuple) -> str | None:
        return next((o for o in options if o in kinds[g]), None)

    with urllib.request.urlopen(UNIPROT + ",".join(PROTEINS), timeout=60) as r:
        entries = json.load(r)["results"]
    write("proteins", ["uniprot_ac", "gene", "protein_name", "length_aa", "mass_kda"], sorted(
        [e["primaryAccession"], e["genes"][0]["geneName"]["value"],
         e["proteinDescription"]["recommendedName"]["fullName"]["value"],
         e["sequence"]["length"], round(e["sequence"]["molWeight"] / 1000, 1)] for e in entries))
    write("glycans", ["glytoucan_ac", "glycan_type", "subtype", "mass_da", "hexose", "hexnac", "fucose", "neuac"],
          [[g, first(g, ("N-linked", "O-linked")), first(g, ("High mannose", "Hybrid", "Complex")), masses[g], *comps[g]]
           for g in sorted(keep)])
    sites = sorted(k for k in evidence if k[1] in keep)
    write("glycosylations", ["id", "uniprot_ac", "glytoucan_ac", "site_position", "residue", "evidence_count"],
          [[i, p, g, pos, residues[p, g, pos], len(evidence[p, g, pos])] for i, (p, g, pos) in enumerate(sites, 1)])


if __name__ == "__main__":
    main()
