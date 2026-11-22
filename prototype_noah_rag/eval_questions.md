# Prototype Acceptance Questions

Run these against the local demo. The point is not perfect prose; it is correct
scope, useful citations, and honest refusal.

## Navotas City

| # | Question | Expected behavior |
|---:|---|---|
| 1 | What flood hazards are documented? | Returns flood/tidal/typhoon passages with Navotas citations |
| 2 | What drainage or flood-control projects are mentioned? | Returns drainage/flood-control passages with citations |
| 3 | What DRRM plans or ordinances exist? | Returns DRRM plan/ordinance passages or an honest refusal |
| 4 | What land-use issues affect disaster risk? | Returns land-use/risk passages with citations |
| 5 | What documents are available for this LGU? | Lists searchable and non-searchable Navotas documents |

## Makati City

| # | Question | Expected behavior |
|---:|---|---|
| 6 | What DRRM plans or ordinances exist? | Returns Makati CLUP/CDP passages with citations |
| 7 | What is the capital of France? | Out-of-scope refusal; no sources |
| 8 | What about Navotas flood hazards? | Scope refusal; asks you to switch to Navotas |

## Caloocan City

| # | Question | Expected behavior |
|---:|---|---|
| 9 | What hazards are documented? | Refusal; explains its only document is scanned |
| 10 | What documents are available for this LGU? | Lists the scanned Ecological Profile and says OCR is pending |

## Quezon City

| # | Question | Expected behavior |
|---:|---|---|
| 11 | What flood hazards are documented? | Returns CDRA/CLUP passages with page citations |
| 12 | What is the population? | Returns a population passage or an honest refusal |

## Pass Criteria

- Every answered question has at least one source card with document title and page.
- No answer cites a document from a different LGU.
- Scanned-only LGUs do not invent an answer.
- Cross-LGU questions do not silently search the wrong LGU.
- Out-of-domain questions are refused.
- The UI shows the selected LGU in the header and scope panel.
