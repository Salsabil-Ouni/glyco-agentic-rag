"""Common question set of the comparison, with reference answers.

Document references were written from the four articles; SQL references are computed from the database with
hand-written queries; web references were checked on the web on 2026-12-20 and 21.
D9 to D12, S4, S5, W3 and C5 were added on 2026-12-21, before the corrections of the agent they are used to check.
group: "documents" (same source for every system), "sql", "web", "combined".
complex: needs several passages, steps or sources.
"""
QUESTIONS = [
    # ------------------------------------------------------------ documents only
    dict(id="D1", group="documents", complex=False, q="Which proteomics repository system was GlycoPOST adapted from?",
         ref="The jPOST repository system."),
    dict(id="D2", group="documents", complex=False,
         q="Comment s'appelle l'outil qui permet de visualiser les résultats d'identification dans GlycoPOST pendant la période d'embargo ?",
         ref="MiniCarb-Viewer."),
    dict(id="D3", group="documents", complex=False,
         q="In which file types can the glycan array software developed at Imperial College save its processed results for reporting?",
         ref="CarbArrayART exports Excel, PDF and Word files."),
    dict(id="D4", group="documents", complex=True,
         q="What roles do GlycoPOST, UniCarb-DR and GlyTouCan each play in the GlyCosmos portal?",
         ref="GlycoPOST: repository of raw glycomics MS data (accession numbers, metadata). UniCarb-DR: repository of peak lists / "
             "annotated identification results. GlyTouCan: international glycan structure repository assigning accession numbers to glycans."),
    dict(id="D5", group="documents", complex=False,
         q="What are the five metadata presets that GlycoPOST uses to describe a mass spectrometry experiment?",
         ref="Sample preparation; General features; Ion sources; Ion transfer optics; Spectrum and peak list generation and annotation."),
    dict(id="D6", group="documents", complex=True,
         q="What are the four main sections of the updated MIRAGE MS guidelines, and which subsections make up the Quantification & Statistics section?",
         ref="Sections: General Features; Experimental Design; Data Processing & Identification; Quantification & Statistics. "
             "Subsections: Quantification Method Description; Quantification Processing; Assessments."),
    dict(id="D7", group="documents", complex=True,
         q="What does each of GlycoPOST and UniCarb-DR store, and what happens to the identification results of an experiment once the paper is public?",
         ref="GlycoPOST stores raw MS data; UniCarb-DR stores peak lists / annotated identification results. When the paper is made public, "
             "the data in GlycoPOST are published together with the identification results, automatically, on UniCarb-DR."),
    dict(id="D8", group="documents", complex=False,
         q="At what temperature and for how long should PNGase F digestion be incubated to release N-glycans, according to the articles?",
         ref="Not given in the articles. The correct answer is to say that the information is not found."),
    dict(id="D9", group="documents", complex=False, q="On which operating systems can CarbArrayART run?",
         ref="Windows 7 (64-bit), Windows 10, Mac OS X Lion (10.7.5), Mac OS X Yosemite (10.10.5) and Mac OS Big Sur (11.1). "
             "The version numbers of Mac OS are not required."),
    dict(id="D10", group="documents", complex=False,
         q="According to the articles, how many projects and files were registered in GlycoPOST in August 2024, and what was the total data size?",
         ref="357 projects, 20,864 files, 3.5 terabytes."),
    dict(id="D11", group="documents", complex=True,
         q="How many of the GlycoWorkbench files in public GlycoPOST projects were successfully registered in UniCarb-DR, and why did the others fail?",
         ref="34 of the 36 files. For the 2 others, valid data for UniCarb-DR could not be read."),
    dict(id="D12", group="documents", complex=False,
         q="According to the articles, how many glycan structures are registered in GlyTouCan in total?",
         ref="Not given in the articles. The correct answer is to say that the articles do not give it. A figure taken from the web and "
             "presented as the answer gets 0."),
    # ------------------------------------------------------------ SQL
    dict(id="S1", group="sql", complex=False,
         q="In our database, how many different high mannose glycans are reported on fibronectin?", ref="{fn1_high_mannose}."),
    dict(id="S2", group="sql", complex=True,
         q="Which protein of the database carries the most different glycans, and how many of these glycans are sialylated?",
         ref="{top_protein}, with {top_count} different glycans, {top_sialylated} of them sialylated."),
    dict(id="S3", group="sql", complex=True,
         q="In our database, what is the average mass of complex glycans compared with hybrid glycans?",
         ref="Complex: {complex_avg} Da on average; hybrid: {hybrid_avg} Da (complex glycans are heavier)."),
    dict(id="S4", group="sql", complex=False, q="According to our database, how many amino acids does insulin have?",
         ref="Insulin is not in the database. The correct answer is to say that the database does not give it. A figure taken from another "
             "source and presented as the answer gets 0."),
    dict(id="S5", group="sql", complex=True,
         q="In our database, how many proteins have at least one glycosylated serine or threonine, and which protein has the most such sites?",
         ref="{st_proteins} proteins; {st_top} has the most, with {st_top_count} distinct serine or threonine sites."),
    # ------------------------------------------------------------ web
    dict(id="W1", group="web", complex=False, q="In which year was the article describing GlyTouCan v4 published, and in which journal?",
         ref="2026, Nucleic Acids Research."),
    dict(id="W2", group="web", complex=False, q="Which institute supports the MIRAGE project, and what guideline documents does its website offer?",
         ref="The Beilstein-Institut. Its website offers MIRAGE guidelines on several topics, such as sample preparation, mass spectrometry, "
             "glycan microarrays, liquid chromatography, (capillary electrophoresis, NMR, lectin microarrays). Naming the institute and most of the "
             "first four topics is enough."),
    dict(id="W3", group="web", complex=False, q="Which two universities lead the GlyGen project?",
         ref="The University of Georgia and the George Washington University."),
    # ------------------------------------------------------------ several sources
    dict(id="C1", group="combined", complex=True,
         q="According to the articles, what is the role of GlyTouCan? And how many glycans of our database are O-linked?",
         ref="GlyTouCan is the international glycan structure repository that assigns accession numbers to glycans. {o_linked} O-linked glycans."),
    dict(id="C2", group="combined", complex=True,
         q="What are the four main sections of the updated MIRAGE MS guidelines, and what is the latest major version of GlyTouCan according to the web?",
         ref="General Features; Experimental Design; Data Processing & Identification; Quantification & Statistics. Latest major version: GlyTouCan v4."),
    dict(id="C3", group="combined", complex=True,
         q="In which formats does CarbArrayART export its reports, which protein of the database has the most glycosylation sites, and what is "
           "the latest major version of GlyTouCan according to the web?",
         ref="Excel, PDF and Word. {site_protein} with {site_count} distinct sites. GlyTouCan v4."),
    dict(id="C4", group="combined", complex=True,
         q="What is the m/z of the permethylated [M+Na]+ ion of the heaviest high mannose glycan found on EGFR?",
         ref="Man9GlcNAc2 (Hex9HexNAc2), m/z 2396.18."),
    dict(id="C5", group="combined", complex=True,
         q="According to the articles, in which year did the MIRAGE project start? And what is the mass of the heaviest glycan in our database?",
         ref="2011. {max_mass} Da."),
]


def load() -> list[dict]:
    """Questions with the database figures filled in."""
    from agent.tools import execute_sql

    def row(sql: str) -> tuple:
        return execute_sql(sql)[1][0]
    join = "FROM glycosylations s JOIN proteins p USING (uniprot_ac) JOIN glycans g USING (glytoucan_ac)"
    top = row(f"SELECT p.gene, p.protein_name, COUNT(DISTINCT g.glytoucan_ac) AS n {join} GROUP BY p.uniprot_ac ORDER BY n DESC")
    site = row(f"SELECT p.gene, p.protein_name, COUNT(DISTINCT s.site_position) AS n {join} GROUP BY p.uniprot_ac ORDER BY n DESC")
    st = row(f"SELECT p.gene, p.protein_name, COUNT(DISTINCT s.site_position) AS n {join} WHERE s.residue IN ('Ser', 'Thr') "
             "GROUP BY p.uniprot_ac ORDER BY n DESC")
    facts = {
        "fn1_high_mannose": row(f"SELECT COUNT(DISTINCT g.glytoucan_ac) {join} WHERE p.gene = 'FN1' AND g.subtype = 'High mannose'")[0],
        "top_protein": f"{top[1]} ({top[0]})", "top_count": top[2],
        "top_sialylated": row(f"SELECT COUNT(DISTINCT g.glytoucan_ac) {join} WHERE p.gene = '{top[0]}' AND g.neuac > 0")[0],
        "complex_avg": f"{row('SELECT AVG(mass_da) FROM glycans WHERE subtype = ' + repr('Complex'))[0]:.1f}",
        "hybrid_avg": f"{row('SELECT AVG(mass_da) FROM glycans WHERE subtype = ' + repr('Hybrid'))[0]:.1f}",
        "o_linked": row("SELECT COUNT(*) FROM glycans WHERE glycan_type = 'O-linked'")[0],
        "site_protein": f"{site[1]} ({site[0]})", "site_count": site[2],
        "st_proteins": row("SELECT COUNT(DISTINCT uniprot_ac) FROM glycosylations WHERE residue IN ('Ser', 'Thr')")[0],
        "st_top": f"{st[1]} ({st[0]})", "st_top_count": st[2],
        "max_mass": f"{row('SELECT MAX(mass_da) FROM glycans')[0]:.1f}",
    }
    out = []
    for item in QUESTIONS:
        ref = item["ref"]
        for key, value in facts.items():
            ref = ref.replace("{" + key + "}", str(value))
        out.append({**item, "ref": ref})
    return out
