-- Glycoproteomics database: which glycan was reported on which site of which human protein.
-- proteins 1---N glycosylations N---1 glycans
PRAGMA foreign_keys = ON;

CREATE TABLE proteins (
    uniprot_ac    TEXT PRIMARY KEY,          -- UniProt accession, e.g. P02787
    gene          TEXT NOT NULL,             -- gene symbol, e.g. TF
    protein_name  TEXT NOT NULL,             -- recommended UniProt name
    length_aa     INTEGER NOT NULL,          -- length of the UniProt precursor sequence (amino acids)
    mass_kda      REAL NOT NULL              -- mass of that sequence, without glycans (kDa)
);

CREATE TABLE glycans (
    glytoucan_ac  TEXT PRIMARY KEY,          -- GlyTouCan accession, e.g. G17689DH
    glycan_type   TEXT,                      -- 'N-linked' or 'O-linked' (NULL if not classified)
    subtype       TEXT,                      -- 'Complex', 'Hybrid', 'High mannose' or NULL (not classified)
    mass_da       REAL,                      -- monoisotopic mass, free and underivatised (Da)
    hexose        INTEGER NOT NULL,          -- number of hexoses (Man, Gal, Glc)
    hexnac        INTEGER NOT NULL,          -- number of N-acetylhexosamines (GlcNAc, GalNAc)
    fucose        INTEGER NOT NULL,          -- number of fucoses (deoxyhexose)
    neuac         INTEGER NOT NULL           -- number of sialic acids (Neu5Ac)
);

CREATE TABLE glycosylations (
    -- one row = one glycan reported at one site. A site carries many glycans, so count SITES with
    -- COUNT(DISTINCT site_position) per protein, and GLYCANS with COUNT(DISTINCT glytoucan_ac).
    id              INTEGER PRIMARY KEY,
    uniprot_ac      TEXT NOT NULL REFERENCES proteins(uniprot_ac),
    glytoucan_ac    TEXT NOT NULL REFERENCES glycans(glytoucan_ac),
    site_position   INTEGER NOT NULL,        -- position of the glycosylated residue in the protein
    residue         TEXT,                    -- 'Asn', 'Ser' or 'Thr'
    evidence_count  INTEGER NOT NULL,        -- number of publications / database records supporting it
    UNIQUE (uniprot_ac, glytoucan_ac, site_position)
);

CREATE INDEX idx_glycosylations_protein ON glycosylations(uniprot_ac);
CREATE INDEX idx_glycosylations_glycan  ON glycosylations(glytoucan_ac);
