# Résultats de la comparaison

17 questions sur 17 (celles traitées et notées pour tous les systèmes).

## 1. Sources identiques : documents uniquement

| Système | Exactitude | Réponses complètes | Pertinence | Réponses avec affirmation non étayée | Temps moyen (médian) | Tokens entrée + sortie | Appels LLM |
|---|---|---|---|---|---|---|---|
| RAG classique | 94 % | 7/8 | 100 % | 0/8 | 1.7 s (1.5 s) | 14391 + 769 | 7 |
| Agentic (documents) | 100 % | 8/8 | 100 % | 0/8 | 6.6 s (6.8 s) | 42568 + 1970 | 35 |

## 2. Toutes les questions, toutes les sources

| Système | Exactitude | Réponses complètes | Pertinence | Réponses avec affirmation non étayée | Temps moyen (médian) | Tokens entrée + sortie | Appels LLM |
|---|---|---|---|---|---|---|---|
| RAG classique | 59 % | 8/17 | 65 % | 0/17 | 1.7 s (1.4 s) | 30650 + 1153 | 15 |
| Agent unique | 88 % | 14/17 | 97 % | 0/17 | 8.8 s (5.7 s) | 152656 + 4536 | 82 |
| Multi-agent | 100 % | 17/17 | 100 % | 0/17 | 14.4 s (8.7 s) | 136478 + 8139 | 144 |

## 3. Exactitude par type de question

| Type | RAG classique | Agent unique | Multi-agent |
|---|---|---|---|
| Documents | 94 % | 81 % | 100 % |
| SQL | 0 % | 100 % | 100 % |
| Web | 50 % | 100 % | 100 % |
| Combinées | 38 % | 88 % | 100 % |
| Questions simples | 75 % | 88 % | 100 % |
| Questions complexes | 44 % | 89 % | 100 % |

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
| C1 According to the articles, what is the role of GlyTouCan? And how many glycans o | 1 | - | 2 | 2 |
| C2 What are the four main sections of the updated MIRAGE MS guidelines, and what is | 1 | - | 2 | 2 |
| C3 In which formats does CarbArrayART export its reports, which protein of the data | 1 | - | 1 | 2 |
| C4 What is the m/z of the permethylated [M+Na]+ ion of the heaviest high mannose gl | 0 | - | 2 | 2 |

⚠ : le juge a relevé au moins une affirmation non étayée.
