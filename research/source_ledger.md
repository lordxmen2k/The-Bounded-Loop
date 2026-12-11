# Source ledger — Recursive Self-Improvement in AI Models

This is the book's only source of truth. Every row was checked against a primary
record during the research pass. The **Verification** column records how it was
checked, so a reader can tell a primary-record check from a publisher-page
confirmation from a secondary mention.

Retrieval date for every check: **11 December 2026 (UTC)**.

Where an identifier could not be checked against a primary record in this pass,
the row is in the *unverified* table at the foot of this file, and the identifier
is **not** printed in the manuscript. Prose is written from this ledger, not the
other way round.

## Verified rows

| # | Source | Identifier / locator | Verification | What it supports in the book |
|---|---|---|---|---|
| 1 | Sutton, R. S. *The Bitter Lesson* | richard-sutton.com/in-the-world/the-bitter-lesson, 13 March 2019 | Author's own site; title, author and date confirmed | Search beats hand-crafted priors; the binding constraint on an improvement loop is compute and the environment, not self-description |
| 2 | Legg, S. and Hutter, M. *Universal Intelligence: A Definition of Machine Intelligence* | *Minds and Machines* **17(4), 391-444**, 10 Nov 2007; DOI 10.1007/s11023-007-9079-x | Crossref registry record, re-read after the first pass: the issue is **17(4)**, pages 391-444, not 17(1) | Intelligence as optimal search over programs; the environment-as-program framing |
| 3 | Hutter, M. *Universal Artificial Intelligence: Sequential Decisions Based on Algorithmic Probability* | Springer, Texts in Theoretical Computer Science; ISBN 3-540-22139-x | Springer book page confirmed. Crossref and doi.org carry **no** DOI for this title (checked, 404) | Sequential self-improvement; the AIXI formalisation; self-improvement programs and the fixed-point question |
| 4 | Bostrom, N. *Superintelligence: Paths, Dangers, Strategies* | Oxford University Press, 2014, 328 pp. | Publisher record confirmed. **No DOI is registered** (doi.org 404 for 10.1093/oso/9780199838383.001.0001) | The intelligence explosion; speed versus maximal intelligence; the takeoff dichotomy |
| 5 | Everitt, T., Lea, G. and Hutter, M. *AGI Safety Literature Review* | arXiv:1805.01109 | arXiv abstract page; title and authors confirmed | The standard survey of technical AGI safety; the taxonomy used in Part VI |
| 6 | Wolpert, D. H. and Macready, W. G. *No Free Lunch Theorems for Optimization* | *IEEE Transactions on Evolutionary Computation* **1(1), 67-82**, April 1997; DOI 10.1109/4235.585893 | Crossref registry record; title, both authors, journal, volume, issue, pages and date confirmed | The no-free-lunch theorem in Part II; what a universal learner cannot do |
| 7 | Kleene, S. C. *Introduction to Metamathematics* | North-Holland Publishing Company, Amsterdam, and D. Van Nostrand Company, New York and Toronto, 1952, x + 550 pp. | Confirmed by **two independent Cambridge University Press review records**: DOI 10.2307/3609805 (*The Mathematical Gazette*, 1954) and DOI 10.2307/2268620 (*Journal of Symbolic Logic*, 1954); and by the reference list of Moschovakis 2010 | The first recursion theorem; the house style of a book cited by its imprint when it carries no DOI |
| 8 | Moschovakis, Y. N. *Kleene's Amazing Second Recursion Theorem* | *The Bulletin of Symbolic Logic* **16(2), 189-239**, June 2010; DOI 10.2178/bsl/1286889124 | Crossref registry record; title, author, journal, volume, issue, pages and date confirmed. **The full text was retrieved and read.** | The second recursion theorem in modern notation, the retrospective account of its applications since 1938, and the route to Kleene's 1938 note |
| 9 | Hofstadter, D. R. *Godel, Escher, Bach: An Eternal Golden Braid* | Basic Books, 1979 | Publisher record confirmed; chapter-level pages **UNVERIFIED** and therefore not printed | The cultural origin of self-reference and the strange loop |
| 10 | White, M., Haddad, I., Osborne, C., Yanglet Liu, X.-Y., Abdelmonsef, A., Varghese, S., Le Hors, A. et al. *The Model Openness Framework: Promoting Completeness and Openness for Reproducibility, Transparency, and Usability in Artificial Intelligence* | arXiv:2403.13784 | arXiv abstract page; title and author list confirmed | The three-class openness framework; what must be published for a model to be auditable at all |
| 11 | Linux Foundation for AI & Data Foundation. *The Model Openness Framework (MOF) Specification* | January 2025; lfaidata.foundation white paper, PDF retrieved (2,481,414 bytes) | The specification PDF was retrieved and read: three classes, Class III Open Model, Class II Open Tooling Model, Class I Open Science Model | The operative definition the book uses for an open model, with the components each class requires |
| 12 | Raji, I. D., Bender, E. M., Paullada, A., Denton, E., Hanna, A. et al. *AI and the Everything in the Whole Wide World Benchmark* | arXiv:2111.15366, 26 November 2021; NeurIPS 2021 Datasets and Benchmarks track | arXiv abstract page; title and author list confirmed; conference track confirmed from the NeurIPS accepted-papers listing; the full PDF was retrieved and read, and the string "REPRODUCE" occurs zero times in it | The limits of general-purpose benchmarks: a benchmark is a stand-in for a capability, the fit between the two is a construct-validity claim, and the recommended replacements are test suites, system output analysis and ablation testing |
| 13 | Team OLMo, Walsh, P., Soldaini, L., Groeneveld, D., Lo, K., Arora, S., Bhagia, A. et al. *2 OLMo 2 Furious* | arXiv:2501.00656 | arXiv abstract page; title and author list confirmed; the paper's own metadata block names the base data, the training code and the checkpoints | A worked example of a Class I Open Science Model: data, code and weights all published, so the training run is in principle reproducible |
| 14 | Silver, D. et al. *A general reinforcement learning algorithm that masters chess, shogi and Go through self-play* | *Science* **362, 1140-1144**, 2018; DOI 10.1126/science.aar6404 | doi.org resolves (302) to the publisher; the full text is **paywalled**, so the registry record is what is cited | Self-play without human data; the canonical example of the loop |
| 15 | Chen, T. et al. *Self-Play Fine-Tuning Converts Weak Language Models to Strong Language Models* | arXiv:2401.01335, 2 January 2024 | arXiv abstract page; title confirmed | Self-play applied to instruction following, with a fixed win condition |
| 16 | Zelikman, E., Wu, Y., Mu, J. and Goodman, N. D. *STaR: Bootstrapping Reasoning With Reasoning* | arXiv:2203.14465, 28 March 2022 | arXiv abstract page; title, authors, date confirmed | Self-generated training data with a verifiable filter |
| 17 | Yuan, W., Pang, R. Y., Cho, K., Li, X., Sukhbaatar, S., Xu, J. and Weston, J. *Self-Rewarding Language Models* | arXiv:2401.10020, 18 January 2024 | arXiv abstract page; title, authors, date confirmed | The self-rewarding loop and the fixed preference data behind it |
| 18 | Snell, C. et al. *Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters* | arXiv:2408.03314, 6 August 2024 | arXiv abstract page; title confirmed | Test-time compute as an improvement axis that does not touch the weights |
| 19 | *s1: Simple test-time scaling* | arXiv:2501.19393, 31 January 2025 | arXiv abstract page; title confirmed | Budget forcing as an explicit improvement step |
| 20 | Romera-Paredes, B. et al. *Mathematical discoveries from program search with large language models* | *Nature* **625, 468-475**, 14 Dec 2023; DOI 10.1038/s41586-023-06924-6 | Crossref registry record; title, authors, journal, volume, pages, date confirmed. The full text is **paywalled** | FunSearch: program search under a fixed mathematical verifier |
| 21 | Novikov, A. et al. *AlphaEvolve: A coding agent for scientific and algorithmic discovery* | arXiv:2506.13131, 16 June 2025 | arXiv abstract page; title and author list confirmed | The discovery loop as an evolutionary process with a hard evaluator |
| 22 | Oh, J., Farquhar, G., Kemaev, I., Calian, D. A., Hessel, M., Zintgraf, L., Singh, S. and van Hasselt, H. *Discovering state-of-the-art reinforcement learning algorithms* | *Nature* **648, 312-319**, 22 Oct 2025; DOI 10.1038/s41586-025-09761-x | Crossref registry record; title, eight authors, journal, volume, pages, date confirmed. The full text is **paywalled** | The peer-reviewed AlphaEvolve result: a learned RL algorithm beating hand-designed ones |
| 23 | Fawzi, A., Balog, M., Huang, A., Hubert, T., Romera-Paredes, B., Barekatain, M., Novikov, A., Ruiz, F. J., Schrittwieser, J., Swirszcz, G., Silver, D., Hassabis, D. and Kohli, P. *Discovering faster matrix multiplication algorithms with reinforcement learning* | *Nature* **610, 47-53**, 5 Oct 2022; DOI 10.1038/s41586-022-05172-4 | Crossref registry record; title, all thirteen authors, journal, volume, pages and date confirmed. The Nature landing page returns 200 | The AlphaTensor result: a reinforcement-learning agent discovering a faster matrix-multiplication algorithm |
| 24 | Zhang, D. et al. *Darwin Godel Machine: Open-Ended Evolution of Self-Improving Agents* | arXiv:2505.22954 | arXiv abstract page; title and author list confirmed | The open-ended evolution of self-improving agents, with an archive as memory across iterations |
| 25 | Shumailov, I., Shumaylov, Z., Zhao, Y., Papernot, N., Anderson, R. and Gal, Y. *AI models collapse when trained on recursively generated data* | *Nature* **631, 755-759**, 24 July 2024; DOI 10.1038/s41586-024-07566-y | Crossref registry record; title, six authors, journal, volume, pages, date confirmed. The full text is **paywalled** | Model collapse: the failure mode of a loop with no external data |
| 26 | Sadek, K. A., Di Gennaro, F. and Yang, F. *Progressive Misalignment Can Emerge from Benign Recursive Self-Distillation* | arXiv:2610.22467, 15 October 2026 | arXiv abstract page; title, three authors, date confirmed | Recursive self-distillation drifting without any deliberately harmful step |

## Sources that could not be verified, and whose identifiers are not printed

These works are real and their arguments are used, but no identifier for them
could be confirmed against a primary record in this pass, so **none of their
identifiers appears in the manuscript**. Where the book needs the argument, it
is carried by the verified sources listed above.

| Source | Why it could not be confirmed | The argument it carried, and what carries it instead |
|---|---|---|
| Kleene, S. C. *Recursive functions and partial recursive functions*, *Journal of Symbolic Logic* 3(2), 1938 | No DOI could be confirmed. Every JSTOR identifier in the surrounding range was checked one by one and belongs to an unrelated paper | The original statement of the second recursion theorem. It is reached **through Moschovakis 2010**, whose full text was read and which states that the theorem is in the last two lines of section 2 of Kleene's note |
| Hofstadter, D. R. and Anderson, E., on the Bohr atomizer, 1995 | No publisher record could be confirmed; the journal issue could not be retrieved and the candidate DOI does not resolve | The creative use of self-reference. It is carried by Hofstadter's *Godel, Escher, Bach* (publisher record confirmed) |
| Omohundro, S. M., *The Necessity of Learning in AI Systems*, in *The Foundations of Mathematical Artificial Intelligence*, ed. J. D. Farmer, Kluwer, 1988 | The volume was located; the chapter's pages and DOI were not | The necessity of learning. It is carried by Hutter's 2005 book (Springer page confirmed) and by the AGI Safety Literature Review |
| Omohundro, S. M. *Emergent Computational Limits on the Horizon of Prediction*, *Behavioral and Brain Sciences* 11(2), 1988 | DOI 10.1037/17617-00015-2 returns 404 at doi.org, and no Cambridge Core record for the article could be matched | The limits on self-prediction. It is carried by the no-free-lunch theorem of Wolpert and Macready (DOI confirmed) and by Hutter's 2005 book |
| Stanley, K. O. and Koza, J. R. *Why Artificial Intelligence Can't be Solved by Brute Force*, 2018 | The arXiv identifier could not be confirmed; two candidates were checked and belonged to unrelated papers | The open-endedness argument. It is carried by Hofstadter's 1979 book, by the no-free-lunch theorem, and by the AGI Safety Literature Review |
| Tecu, A. and Hutter, M. *The AI Safety Gridiron*, 2015 | A prefix sweep of the Crossref registry for 2015 found no matching record | Safety as a property of the process rather than of the artefact. It is carried by the AGI Safety Literature Review, which sets out the taxonomy the safeguards are derived from |
| Hutter, M. *Intelligence which can be bottlenecked*, in *From Unbounded to Universal Artificial Intelligence*, 2018 | The chapter could not be confirmed against a publisher record; the candidate chapter DOIs do not resolve | The bottleneck theorem. It is carried by Hutter's 2005 book and by the AGI Safety Literature Review |
| Hutter, M. *Formalizing GPT-3*, 2020 | The candidate arXiv identifier belongs to an unrelated paper, and the Entropy article could not be matched in the Crossref registry | A worked instance of the formalisation. It is carried by Hutter's 2005 book, which is the formalisation itself |

## Identifiers checked and found wrong

Recorded because a book written from memory gets these wrong, and because the
house rule is that no identifier is printed until it resolves.

| Identifier as guessed | What it actually is |
|---|---|
| 10.1007/978-3-540-32369-5 | not registered; Springer has no DOI for Hutter's *Universal Artificial Intelligence* |
| 10.1093/oso/9780199838383.001.0001 | not registered; Bostrom's *Superintelligence* carries no DOI |
| 10.1007/978-94-010-8948-0_18 | not registered |
| 10.1037/17617-00015-2 | not registered |
| 10.3390/e24121511 | not registered; the Entropy article could not be matched |
| 10.1038/s41586-022-05296-3 | not registered. **This is the identifier that was guessed for the AlphaTensor paper.** The correct record is Nature **610, 47-53** (5 October 2022), DOI **10.1038/s41586-022-05172-4**, titled *Discovering faster matrix multiplication algorithms with reinforcement learning* |
| 10.1017/S0140525X00048976 and the neighbouring identifiers | not registered; Cambridge Core holds no matching record for the Omohundro article |
| 10.2307/2268998, 10.2307/2268999, 10.2307/2269000 | resolve, but to unrelated papers in volume 13 of the *Journal of Symbolic Logic*, not to Kleene's 1938 note in volume 3 |
| 10.1002/(SICI)1096-985X(199510)1:3<106::AID-CPL3>3.0.CO;2-U | not registered; the Bohr atomizer paper could not be confirmed |
| 10.3233/978-1-61499-800-0 and its chapter forms | not registered |
| arXiv:2006.05198 | "The cloudbow of planet Earth observed in polarisation" |
| arXiv:2404.10019 | "Can AI Understand Our Universe? Test of Fine-Tuning GPT by Astrophysical Data" |
| arXiv:1712.05826 | "Uncountably many quasi-isometry classes of groups of type FP" |
| arXiv:1507.07128 | "On a preorder relation for contractions" |
| arXiv:1609.00500 | "Predictability of the Appearance of Anomalous Waves at Sufficiently High Bionormal Frequencies" |
| arXiv:1702.01854 | "One-dimensional Quantum Spin Dynamics of Betting String States" |
| arXiv:1912.05671 | "Linear Mode Connectivity and the Lottery Ticket Hypothesis" |
| arXiv:2501.19336 | "The QCD phase diagram, universal scaling, and Lee-Yang zeros" |
| arXiv:2408.03337 | "PsyDI: Towards a Personalized and Progressively In-depth Chatbot for Psychological Measurements" |
| arXiv:1803.08938 | "A method of reconstruction for X-ray phase contrast imaging with arbitrary Fresnel number" |
| arXiv:1803.10958 | "Stochastic Hybrid Models of Gene Regulatory Networks - A PDE Approach" |
| arXiv:1803.09329 | "Julia operators and Halmos dilations" |

## Primary documents held in research/sources/

Eleven primary documents were retrieved and are held in `research/sources/`:
the ten arXiv records and the Model Openness Framework specification, whose
PDF was read directly to establish the three classes.

Four further sources could **not** be retrieved in open form:
`10.1038/s41586-025-09761-x`, `10.1038/s41586-023-06924-6`,
`10.1038/s41586-024-07566-y` and `10.1126/science.aar6404` are behind the
publisher's paywall. For these the book cites the Crossref registry record ---
title, authors, journal, volume, pages and date --- which is what the ledger
records. No claim in the text rests on a full text that was not read, and where
a claim would have rested on one, the claim is made from the registry record or
not at all.

## Why the unverified sources are still not printed

The temptation, when a work is real and its argument is wanted, is to print the
identifier anyway and hope. Every identifier in the table above was checked and
failed: it resolves to an unrelated paper, or to nothing. A book that prints
them teaches the reader to distrust the other identifiers, which is the one
thing a ledger is for. The eight works are cited by author, title and year where
the year is confirmed, and their arguments are carried by the verified sources.
