# Katatagan AI — Personality Options and Test Results

**Date:** 23 November 2026
**Prototype:** Katatagan location-scoped RAG (repo: `kevzo8/katatagan-ai`)
**Status:** Five personalities built and tested; selectable from a dropdown for tester demos

## Summary

Testers found the assistant's voice too formal and academic. We built five personality options, from the current formal voice to more casual, relatable ones, and tested each on real questions in English and Filipino.

- **Casual personalities did not reduce accuracy.** Every answer from every personality passed the grounding check, which confirms that each statement comes from the cited document page.
- **The effect is strongest in Filipino answers.** In English, tone changes only slightly, because the safety rules keep answers short and factual.
- **The test caught one translation problem.** It has been fixed (see Findings).
- **Recommendation:** use **"Friendly neighbor (Kuya/Ate)"** (`kapitbahay`) for tester sessions, with "Smart friend who read the docs" (`explainer`) as the alternative.

## The five options

| Option | Voice | Opening line of each answer | Best for |
|---|---|---|---|
| **Research assistant** (`formal`, current default) | Concise, neutral, professional | "Summary of the indexed documents for Quezon City:" | Planners and officials who want a briefing |
| **Friendly neighbor (Kuya/Ate)** (`kapitbahay`) | Warm, down-to-earth, everyday words | "Here's what the Quezon City documents say:" | General public and residents. **Recommended** |
| **Smart friend who read the docs** (`explainer`) | Conversational, plain words, leads with what matters | "Okay, here's the gist from the Quezon City documents:" | Students, younger users, first-time users |
| **Friendly barangay DRRM volunteer** (`barangay`) | Practical, reassuring, community-meeting tone | "From the Quezon City plans, here's what you should know:" | Barangay-level sessions and community demos |
| **Calm guide** (`calm`) | Short, gentle, steady sentences | "Here's what the Quezon City documents show:" | Users who may be anxious, e.g. during typhoon season |

Every option keeps the same safety rules:

- answers come only from the selected city's documents
- every statement cites a document and page
- it says so when the documents don't cover a question
- it never jokes about disasters or makes light of risk

The personality changes **tone only**.

## How the test was done

- **Questions:** each personality answered the same two questions about **Navotas City**, the city with the most complete documents for this topic:
  - English: *"What drainage or flood-control projects are mentioned?"*
  - Filipino: *"Ano ang mga panganib sa pagbaha sa lungsod?"* (What are the city's flood risks?)
- **Same pipeline as the live app:** document search, then the AI model (Groq · `openai/gpt-oss-120b`), then the grounding check, then (for Filipino) the translation step and its check.
- **Scale:** 10 answers in total. The calm guide's English answer was interrupted by a network error on the provider's side; the app handled it correctly by falling back to quoted sentences.

## Results

### Accuracy and cost

| Option | English: statements kept / rejected | Filipino: statements kept / rejected | Filipino translation check | Tokens per answer (approx.) |
|---|---|---|---|---|
| Research assistant | 5 / 0 | 2 / 0 | Passed | 1,800 – 2,550 |
| Friendly neighbor | 5 / 0 | 3 / 0 | Passed | 1,850 – 2,450 |
| Smart friend | 5 / 0 | 3 / 0 | Passed | 1,850 – 2,400 |
| Barangay volunteer | 5 / 0 | 3 / 0 | Passed | 1,850 – 2,400 |
| Calm guide | not run (provider error) | 4 / 0 | Passed, but with meaning errors (see Findings) | ~2,450 |

At paid-tier rates, one answer costs about **US$0.0005** whichever personality is used.

### Same fact, five voices

The clearest comparison: how each personality phrased the same source fact (Navotas flood risk, cited page [5]).

| Option | How it phrased "almost 90% of the city is at risk; water can reach 2 meters" |
|---|---|
| **Research assistant** | "…kung saan halos 90% ng lungsod ay nasa panganib ng flood depths na hanggang dalawang (2) metro" |
| **Friendly neighbor** ⭐ | "Halos 90% ng lungsod ay nasa risk ng pagbaha, at maaaring umabot ang lebel ng tubig hanggang dalawang (2) metro sa worst-case scenario" |
| **Smart friend** | "Halos 90% ng city ay nasa risk ng pagbaha, at pwedeng umabot ang lebel ng tubig hanggang dalawang (2) metro sa worst-case scenarios" |
| **Barangay volunteer** | "Halos 90% ng lungsod ay nasa risk ng pagbaha, na may posibleng taas ng tubig na umabot hanggang dalawang (2) metro sa worst-case scenarios" |
| **Calm guide** (after fix) | "Halos 90% ng lungsod ay nasa risk ng pagbaha, at maaaring umabot ng dalawang (2) metro ang taas ng baha sa worst-case scenarios" |

All five kept the facts identical (90%, 2 meters, same citation). Only the wording and register change.

### Full answers in Filipino

*"Ano ang mga panganib sa pagbaha sa lungsod?"* (Navotas City)

| Option | Opening line | Answer bullets | Tone notes |
|---|---|---|---|
| **Research assistant** | "Buod ng mga naka-index na dokumento ng **Navotas City**:" | • Ang Navotas City ay vulnerable sa pagbaha dulot ng tidal inundations, lalo na sa high tides, typhoons, at malalakas na monsoon rains [1]<br>• Ang panganib ng pagbaha ay tumataas sa mga lugar na malapit sa Manila Bay, fishponds, at waterways, kung saan halos 90% ng lungsod ay nasa panganib ng flood depths na hanggang dalawang (2) metro [5] | Formal sentence structure ("Ang… ay…"); the fewest bullets (2) |
| **Friendly neighbor** ⭐ | "Ito ang sinasabi ng mga dokumento ng **Navotas City**:" | • Madalas bumaha ang Navotas City tuwing high tide, bagyo, at malakas na monsoon rain, lalo na sa mga lugar na malapit sa Manila Bay, fishponds, at waterways [5]<br>• Halos 90% ng lungsod ay nasa risk ng pagbaha, at maaaring umabot ang lebel ng tubig hanggang dalawang (2) metro sa worst-case scenario [5]<br>• Ang pagbaha ay tinuturing na hydro-meteorological hazard na apektado ang lahat ng barangay ng Navotas nang iba-iba ang antas [1] | Natural spoken Taglish ("Madalas bumaha… tuwing"); everyday words like *bagyo*; closest to how residents talk |
| **Smart friend** | "Sige, ito ang buod mula sa mga dokumento ng **Navotas City**:" | • Navotas City sobrang vulnerable sa pagbaha, lalo na sa tidal inundations, bagyo, malalakas na monsoon rains, at storm surges na apektado ang mga lugar malapit sa Manila Bay, fishponds, at waterways [1][5]<br>• Halos 90% ng city ay nasa risk ng pagbaha, at pwedeng umabot ang lebel ng tubig hanggang dalawang (2) metro sa worst-case scenarios [5]<br>• Tumataas ang flood risk kapag high tides na sinamahan ng heavy rainfall, at madalas na nakakaranas ng pagbaha ang city sa ganitong mga pangyayari [5] | The most casual ("pwedeng", "city"); ⚠ *"sobrang vulnerable"* is stronger than the source's "most vulnerable" |
| **Barangay volunteer** | "Mula sa mga plano ng **Navotas City**, ito ang dapat mong malaman:" | • Navotas City ay sobrang vulnerable sa pagbaha, lalo na mula sa tidal inundations, typhoons, at malalakas na monsoon rains, na apektado ang mga lugar malapit sa Manila Bay, fishponds, at waterways [5]<br>• Halos 90% ng lungsod ay nasa risk ng pagbaha, na may posibleng taas ng tubig na umabot hanggang dalawang (2) metro sa worst-case scenarios [5]<br>• Ang pagbaha ay isa sa anim na uri ng hazards na nararanasan sa lahat ng barangay, kasama ang rainfall-induced landslides at severe wind storms [1] | Practical, community framing ("dapat mong malaman"); also uses ⚠ *"sobrang vulnerable"* |
| **Calm guide** (after fix) | "Ito ang ipinapakita ng mga dokumento ng **Navotas City**:" | • Navotas City ay madalas binabaha kapag high tides, typhoons, at heavy monsoon rains, lalo na sa paligid ng Manila Bay, fishponds, at waterways [5]<br>• Halos 90% ng lungsod ay nasa risk ng pagbaha, at maaaring umabot ng dalawang (2) metro ang taas ng baha sa worst-case scenarios [5]<br>• Ang flood risk ay low to moderate para sa karamihan ng residential, commercial, at institutional areas, pero may ilang lugar na high flood risk pa rin [3] | Gentle and balanced; the only one to add the reassuring "low to moderate for most areas" fact |

### Calm guide: before and after the translation fix

| Source term (English) | Before fix (deep Tagalog) | Meaning of the "before" wording | After fix |
|---|---|---|---|
| high tide | *mataas na alon* | ❌ high **waves** | high tides ✅ |
| heavy monsoon rains | *mabuhanging ulan ng habagat* | ❌ **sandy** monsoon rain | heavy monsoon rains ✅ |
| fishponds / waterways | *mga palaisdaan / mga kanal* | ✅ correct, but formal | fishponds / waterways |

### Full answers in English

*"What drainage or flood-control projects are mentioned?"* (Navotas City). Three of the five bullets from each answer are shown.

| Option | Opening line | Answer bullets |
|---|---|---|
| **Research assistant** | "Summary of the indexed documents for **Navotas City**:" | • Construction of additional "Bombastik" pumping stations [1][2]<br>• Building river walls and a 3.5-kilometer coastal dike along Manila Bay [1][2]<br>• Regular maintenance of flood control facilities and presence of the CAMANAVA Flood Control Project [1][2] |
| **Friendly neighbor** ⭐ | "Here's what the **Navotas City** documents say:" | • Construction of additional "Bombastik" pumping stations [1][2]<br>• Conduct dredging and desilting of waterways [1][2]<br>• Building a 3.5-kilometer coastal dike along Manila Bay [1][2] |
| **Smart friend** | "Okay, here's the gist from the **Navotas City** documents:" | • Construction and upgrading of the drainage system [1][2]<br>• Building river walls [1][2]<br>• Regular maintenance of flood control facilities, including the CAMANAVA Flood Control Project and additional "Bombastik" pumping stations [1][2] |
| **Barangay volunteer** | "From the **Navotas City** plans, here's what you should know:" | • Continuous implementation of the comprehensive drainage master plan [1][2]<br>• Regular maintenance of flood control facilities, including the CAMANAVA Flood Control Project [1][2]<br>• Installation of additional "Bombastik" pumping stations and conduct of dredging and desilting of waterways [1][2] |
| **Calm guide** | "Here's what the **Navotas City** documents show:" | *Not run: interrupted by a provider network error. The app correctly fell back to quoted sentences.* |

In English the bullets are nearly interchangeable across personalities; the **opening line** is the main visible difference. This is why the "Next steps" section proposes a short persona-voiced opening sentence if English needs to feel more casual.

## Findings

1. **Casual tone did not cost accuracy.** No statement from any personality was rejected by the grounding check.
2. **Personality shows mostly in Filipino.** In English, the safety rules (copy facts exactly, one fact per bullet, cite each one) override tone, so English answers sound almost the same in every personality. The opening line is the main visible difference.
3. **The calm guide's first Filipino version contained mistranslations.** Its instructions asked for purer Tagalog, and the model produced:
   - *"mataas na alon"* (high **waves**) for "high tide"
   - *"mabuhanging ulan"* (**sandy** rain) for "heavy monsoon rains"

   The automatic translation check verifies that citations and numbers are preserved, but it cannot detect wrong meanings.
4. **Fix applied and re-tested.** Every personality now keeps hazard, weather and engineering terms in English (high tide, monsoon rains, storm surge, flood control, drainage…), as most Metro Manila speakers and officials do. The calm guide now uses everyday Taglish. The re-test kept "high tides" and "heavy monsoon rains" correctly in English.
5. **Minor observation for reviewers.** The "Smart friend" and "Barangay volunteer" Filipino answers say *"sobrang vulnerable"* (very vulnerable), where the source says the city is "most vulnerable to floods". The meaning is close, but this kind of tone-driven emphasis is what human review should watch for.

## Recommendation

1. **Use "Friendly neighbor (Kuya/Ate)" for tester sessions.** Its Taglish was the most natural and relatable, and it stayed close to the source wording.
2. **Keep "Research assistant (formal)" available** for official or planner audiences.
3. **Let testers try all five** with the dropdown and record which one they prefer, alongside whether each answer was correct.

## How to switch

- **During a demo:** use the **AI personality** dropdown in the sidebar, under "Use LLM summary". The choice is remembered in that browser. Personality only applies when the AI summary is on.
- **Change the default for everyone:** set `LLM_PERSONA=kapitbahay` (or another option's code name) in `config.env` and restart the server.
- **For developers calling the API:** send `"persona": "kapitbahay"` in the `/api/v1/chat` request. Only the five preset names are accepted, so a request can't inject instructions through this field.

## Limitations

- **Small sample:** two questions per personality, one city. Preferences should be confirmed with real testers.
- **English tone changes little** under the current safety rules (see Next steps).
- **Meaning-level translation errors can't be caught automatically.** The fix reduces the risk, but Filipino answers still need human spot-checks before any public use.
- **Voice only:** personality changes how answers sound, not what the assistant knows or which documents it can search.

## Next steps

- **Optional, if English needs to feel more casual:** add a short opening sentence written in the personality's voice. It would be kept free of facts and numbers, so it can't introduce unchecked claims, while the cited bullets stay as they are.
- **Tester feedback round:** collect a preferred personality and a correctness rating per answer.
- **Filipino spot-check:** a native speaker on the team reviews 10–20 Filipino answers per personality for meaning, not just grammar.

## Other updates in this round

- **Personality dropdown** added to the demo UI.
- **Default city** is now **Quezon City** (the team is in Diliman). Links that specify a city still override it.
- **Server moved to FastAPI.** It has interactive API documentation at `/api/v1/docs`. The original lightweight server remains as a fallback; all 34 automated checks pass on both.
- **Version control:** the code is on GitHub at `kevzo8/katatagan-ai`, a public repository.
  - **Not pushed:** API keys, source PDFs and internal planning documents.
  - **Bug fixed:** a provider network-reset error that could crash an answer now falls back gracefully.
