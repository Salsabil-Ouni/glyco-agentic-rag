# Résultats de la comparaison

25 questions sur 25 (celles traitées et notées pour tous les systèmes).

## 1. Sources identiques : documents uniquement

| Système | Exactitude | Réponses complètes | Pertinence | Réponses avec affirmation non étayée | Temps moyen (médian) | Tokens entrée + sortie | Appels LLM |
|---|---|---|---|---|---|---|---|
| RAG classique | 88 % | 10/12 | 96 % | 0/12 | 2.1 s (1.5 s) | 20398 + 984 | 10 |
| Agentic (documents) | 100 % | 12/12 | 100 % | 0/12 | 12.3 s (12.3 s) | 86256 + 3772 | 52 |

## 2. Toutes les questions, toutes les sources

| Système | Exactitude | Réponses complètes | Pertinence | Réponses avec affirmation non étayée | Temps moyen (médian) | Tokens entrée + sortie | Appels LLM |
|---|---|---|---|---|---|---|---|
| RAG classique | 56 % | 12/25 | 66 % | 0/25 | 1.9 s (1.4 s) | 42972 + 1434 | 21 |
| Agent unique | 94 % | 23/25 | 96 % | 0/25 | 12.9 s (11.4 s) | 217160 + 8129 | 109 |
| Multi-agent | 98 % | 24/25 | 100 % | 0/25 | 24.8 s (21.8 s) | 220283 + 12380 | 188 |

## 3. Exactitude par type de question

| Type | RAG classique | Agent unique | Multi-agent |
|---|---|---|---|
| Documents | 88 % | 100 % | 100 % |
| SQL | 20 % | 80 % | 100 % |
| Web | 33 % | 100 % | 100 % |
| Combinées | 30 % | 90 % | 90 % |
| Questions simples | 69 % | 92 % | 100 % |
| Questions complexes | 42 % | 96 % | 96 % |

## 4. Détail par question (exactitude /2)

| Question | RAG classique | Agentic (documents) | Agent unique | Multi-agent |
|---|---|---|---|---|
| D1 Which proteomics repository system was GlycoPOST adapted from? | 2 | 2 | 2 | 2 |
| D2 Comment s'appelle l'outil qui permet de visualiser les résultats d'identificatio | 2 | 2 | 2 | 2 |
| D3 In which file types can the glycan array software developed at Imperial College  | 2 | 2 | 2 | 2 |
| D4 What roles do GlycoPOST, UniCarb-DR and GlyTouCan each play in the GlyCosmos por | 2 | 2 | 2 | 2 |
| D5 What are the five metadata presets that GlycoPOST uses to describe a mass spectr | 2 | 2 | 2 | 2 |
| D6 What are the four main sections of the updated MIRAGE MS guidelines, and which s | 2 | 2 | 2 | 2 |
| D7 What does each of GlycoPOST and UniCarb-DR store, and what happens to the identi | 1 | 2 | 2 | 2 |
| D8 At what temperature and for how long should PNGase F digestion be incubated to r | 2 | 2 | 2 | 2 |
| D9 On which operating systems can CarbArrayART run? | 0 | 2 | 2 | 2 |
| D10 According to the articles, how many projects and files were registered in GlycoP | 2 | 2 | 2 | 2 |
| D11 How many of the GlycoWorkbench files in public GlycoPOST projects were successfu | 2 | 2 | 2 | 2 |
| D12 According to the articles, how many glycan structures are registered in GlyTouCa | 2 | 2 | 2 | 2 |
| S1 In our database, how many different high mannose glycans are reported on fibrone | 0 | - | 2 | 2 |
| S2 Which protein of the database carries the most different glycans, and how many o | 0 | - | 2 | 2 |
| S3 In our database, what is the average mass of complex glycans compared with hybri | 0 | - | 2 | 2 |
| S4 According to our database, how many amino acids does insulin have? | 2 | - | 0 | 2 |
| S5 In our database, how many proteins have at least one glycosylated serine or thre | 0 | - | 2 | 2 |
| W1 In which year was the article describing GlyTouCan v4 published, and in which jo | 0 | - | 2 | 2 |
| W2 Which institute supports the MIRAGE project, and what guideline documents does i | 2 | - | 2 | 2 |
| W3 Which two universities lead the GlyGen project? | 0 | - | 2 | 2 |
| C1 According to the articles, what is the role of GlyTouCan? And how many glycans o | 1 | - | 2 | 2 |
| C2 What are the four main sections of the updated MIRAGE MS guidelines, and what is | 1 | - | 2 | 2 |
| C3 In which formats does CarbArrayART export its reports, which protein of the data | 1 | - | 2 | 2 |
| C4 What is the m/z of the permethylated [M+Na]+ ion of the heaviest high mannose gl | 0 | - | 2 | 2 |
| C5 According to the articles, in which year did the MIRAGE project start? And what  | 0 | - | 1 | 1 |

⚠ : le juge a relevé au moins une affirmation non étayée.

## 5. Avant et après les corrections de l'agent

| Système | Questions | Exactitude avant | Exactitude après | Appels LLM avant | Appels LLM après |
|---|---|---|---|---|---|
| Agentic (documents) | 17 premières (8) | 100 % | 100 % | 35 | 34 |
| Agentic (documents) | 8 nouvelles (4) | 75 % | 100 % | 23 | 18 |
| Agent unique | 17 premières (17) | 88 % | 100 % | 82 | 78 |
| Agent unique | 8 nouvelles (8) | 81 % | 81 % | 52 | 31 |
| Multi-agent | 17 premières (17) | 100 % | 100 % | 144 | 125 |
| Multi-agent | 8 nouvelles (8) | 69 % | 94 % | 103 | 63 |
