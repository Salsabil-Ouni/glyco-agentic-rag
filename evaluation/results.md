# Résultats de la comparaison

13 questions sur 17 (celles traitées et notées pour tous les systèmes).

## 1. Sources identiques : documents uniquement

| Système | Exactitude | Réponses complètes | Pertinence | Réponses avec affirmation non étayée | Temps moyen (médian) | Tokens entrée + sortie | Appels LLM |
|---|---|---|---|---|---|---|---|
| RAG classique | 94 % | 7/8 | 100 % | 0/8 | 1.7 s (1.5 s) | 14391 + 769 | 7 |
| Agentic (documents) | 100 % | 8/8 | 100 % | 0/8 | 6.6 s (6.8 s) | 42568 + 1970 | 35 |

## 2. Toutes les questions, toutes les sources

| Système | Exactitude | Réponses complètes | Pertinence | Réponses avec affirmation non étayée | Temps moyen (médian) | Tokens entrée + sortie | Appels LLM |
|---|---|---|---|---|---|---|---|
| RAG classique | 65 % | 8/13 | 69 % | 0/13 | 1.5 s (1.3 s) | 25208 + 960 | 12 |
| Agent unique | 88 % | 11/13 | 96 % | 0/13 | 5.7 s (4.8 s) | 99220 + 3223 | 60 |
| Multi-agent | 100 % | 13/13 | 100 % | 0/13 | 9.9 s (7.5 s) | 86191 + 5268 | 94 |

## 3. Exactitude par type de question

| Type | RAG classique | Agent unique | Multi-agent |
|---|---|---|---|
| Documents | 94 % | 81 % | 100 % |
| SQL | 0 % | 100 % | 100 % |
| Web | 50 % | 100 % | 100 % |
| Questions simples | 75 % | 88 % | 100 % |
| Questions complexes | 50 % | 90 % | 100 % |

## 4. Détail par question (exactitude /2)

| Question | RAG classique | Agentic (documents) | Agent unique | Multi-agent |
|---|---|---|---|---|
| D1 Which proteomics repository system was GlycoPOST adapted from? | 2 | 2 | 2 | 2 |
| D2 Comment s'appelle l'outil qui permet de visualiser les résultats d'identificatio | 2 | 2 | 2 | 2 |
| D3 In which file types can the glycan array software developed at Imperial College  | 2 | 2 | 2 | 2 |
| D4 What roles do GlycoPOST, UniCarb-DR and GlyTouCan each play in the GlyCosmos por | 2 | 2 | 2 | 2 |
| D5 What are the five metadata presets that GlycoPOST uses to describe a mass spectr | 2 | 2 | 2 | 2 |
| D6 What are the four main sections of the updated MIRAGE MS guidelines, and which s | 2 | 2 | 2 | 2 |
| D7 What does each of GlycoPOST and UniCarb-DR store, and what happens to the identi | 1 | 2 | 1 | 2 |
| D8 At what temperature and for how long should PNGase F digestion be incubated to r | 2 | 2 | 0 | 2 |
| S1 In our database, how many different high mannose glycans are reported on fibrone | 0 | - | 2 | 2 |
| S2 Which protein of the database carries the most different glycans, and how many o | 0 | - | 2 | 2 |
| S3 In our database, what is the average mass of complex glycans compared with hybri | 0 | - | 2 | 2 |
| W1 In which year was the article describing GlyTouCan v4 published, and in which jo | 0 | - | 2 | 2 |
| W2 Which institute supports the MIRAGE project, and what guideline documents does i | 2 | - | 2 | 2 |
| C1 According to the articles, what is the role of GlyTouCan? And how many glycans o | - | - | - | - |
| C2 What are the four main sections of the updated MIRAGE MS guidelines, and what is | - | - | - | - |
| C3 In which formats does CarbArrayART export its reports, which protein of the data | - | - | - | - |
| C4 What is the m/z of the permethylated [M+Na]+ ion of the heaviest high mannose gl | - | - | - | - |

⚠ : le juge a relevé au moins une affirmation non étayée.
