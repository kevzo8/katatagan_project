# Katatagan — AI personality, theme and mascot

**23 November 2026 | Internal design proposal**

## Recommendation

Keep **Katatagan** as the product name and call the paper-boat mascot **Tatag**. Use **Ask Katatagan** or **Magtanong sa Katatagan** as the entry point, with **LGU disaster-risk document assistant** under the title. Suggested brand line: **Find the page behind the answer.**

The sheet represents the research document. The fold makes that document easier to navigate. The boat gives the Ark idea a quiet visual reference. Draw a simple folded sheet with two printed lines and a distinctive diagonal crease. Use a monochrome silhouette at 24 px and a warmer illustration in onboarding. Test a version without a face first. Keep the avatar static beside answers and refusals.

## Fit with UP NOAH

NOAH's public tools put the place and its hazards first. UP describes the NOAH Center as a source of science-based information for disaster-risk management and planning. NOAH Studio presents location-specific information in maps and tables. Katatagan can carry that same logic into document research. Choose one LGU, ask about its plans or hazards, then open the cited PDF page. [1–3]

This fits the prototype's English, Filipino and Taglish questions, local extractive mode and optional AI summaries. Keep the selected LGU, document year and PDF page visible in both modes. Use a consistent title and source-card layout when the response is displayed inside NOAH. Ask the maintainers for the production color tokens and logo rules before using their marks. The public site requires JavaScript, so this proposal draws on UP's published NOAH Studio screenshots and the integration notes. The palette below is exploratory. [2–3, 7]

## Mascot concepts

| Concept | What it conveys | Best fit |
|---|---|---|
| **Folded paper boat** | A research page made navigable, with an understated Ark reference | Best lead concept. Keep it out of flood scenes and rescue imagery. Test that it also makes sense for landslides, land use and ordinances. |
| **Ark** | A vessel that holds and preserves a collection | Useful as a brand story. A literal ark may make a multi-hazard tool feel flood-only or carry a stronger religious association than intended. |
| **Dove with a paper slip** | A messenger bringing back evidence | Strong character alternative. In Genesis 8 the dove returns with an olive leaf. A slip with a page number translates that image into the assistant's job and avoids implying an all-clear. [4] |
| **Tree of knowledge** | An evidence library with branches by city or subject | Good motif for browsing documents. “Document tree” reads more clearly in the interface and avoids mixing two biblical stories. |
| **Nest or cradle** | A place to gather, keep and care for material | Good motif for a future saved-source workspace. As a mascot it says less about finding evidence and may suggest shelter. |
| **Folded map pin** | A city and its documents in one icon | Best institutional alternative. Works well in a compact NOAH toolbar and can coexist with Tatag in onboarding. |

## Filipino name shortlist

| Name | Association | Best pairing |
|---|---|---|
| **Tatag** | Steadiness, durability and resilience. Directly connects to Katatagan. [5] | Paper boat. First choice. |
| **Dahon** | Leaf or sheet. Connects the dove, the tree and the page. | Dove or folded leaf. |
| **Saliksik** | Research and inquiry. Emphasizes the assistant's function. | Research-oriented identity. |
| **Tupi** | A fold. Short, friendly and immediately tied to origami. | More playful paper boat. |
| **Kalapati** | Dove or pigeon. Makes the bird concept explicit in Filipino. | Bird mascot. |

Keep one prominent product name. Introduce the mascot once as “Tatag, the Katatagan paper boat.” Review pronunciation and naming conflicts with Filipino-speaking stakeholders before external use.

## Visual theme

- **NOAH alignment.** Carry over the location-first hierarchy, familiar map-control shape, quiet topographic lines and clear information labels. In an embed, use NOAH's approved interface tokens. Keep the prototype badge until the public brand treatment is approved.
- **Paper and glass.** Use a warm paper canvas with restrained translucent glass on the navigation, city selector and composer. Use opaque surfaces for the answer, sources and refusals. A starting palette is paper #F8F7F3, ink #17252D and deep teal #17665D. Reserve hazard colors for states with written labels. [6]
- **Typography.** Use the prototype's locally bundled Inter variable font. Try a 28–32 px semibold heading, 15–16 px body text and tabular numerals for page numbers and usage figures. Check Filipino text and Parañaque at mobile sizes.
- **Evidence.** Put the selected city above the response. Show document title, year and PDF page on expandable source cards. Keep telemetry behind Run details. Test keyboard focus, reduced motion, solid-surface fallbacks and WCAG AA contrast over the actual background. [8]

## Personality and example copy

**A calm, bilingual research colleague.** Write for residents, city planners and barangay DRRM staff. Lead with the finding, cite the source next to it, preserve dates and qualifications, and describe gaps directly. Keep the mascot's playfulness in illustrations. Use plain Filipino or Taglish when appropriate, retaining familiar local terms such as DRRM, CLUP and storm surge.

| Moment | Suggested copy |
|---|---|
| Welcome | “Choose a city and ask about its disaster-risk plans, hazards or ordinances.” |
| Filipino welcome | “Pumili ng lungsod at magtanong tungkol sa mga panganib, plano sa DRRM, o ordinansa nito.” |
| Missing evidence | “I couldn’t verify that in the indexed documents for this city. You can check the document list or try a narrower question.” |
| Current conditions | “I can look up what the local plans say. For current conditions and instructions, check official advisories.” |

Set the voice in the prototype's local config.env and restart server.py. These settings apply to the LLM path. The local answer templates and bilingual UI copy are maintained separately.

~~~ini
LLM_PERSONA=You are Katatagan, a calm bilingual research assistant for local disaster-risk documents. Use plain language for residents and local DRRM staff. Lead with the finding, keep its dates and qualifiers, and state evidence gaps plainly. Use a steady voice without mascot roleplay.
LLM_FILIPINO_STYLE=Use natural, respectful Filipino. Retain familiar technical terms such as DRRM, CLUP and storm surge when they improve clarity. Preserve official titles, place names, quantities and citations.
~~~

## Design review

Compare **Katatagan with Tatag** and **Katatagan with the folded map pin** in the standalone chat and a mock NOAH panel. Show a welcome screen, a cited answer and a coverage refusal to NOAH maintainers, LGU staff and Filipino-speaking users. Ask them to identify the selected city, open the source page, explain whether the finding is historical or current, and say what the icon suggests without explanation. If the boat consistently reads as rescue or flood-only, use the pin in navigation and keep Tatag for onboarding.

## References

1. University of the Philippines. [UP creates NOAH Center](https://up.edu.ph/announcements-3/).
2. Padayon UP Public Service Office. [NOAH Studio overview and published interface screenshots](https://publicservice.up.edu.ph/5-apps-tools-developed-in-up-everyone-should-know-about-and-use-this-rainy-season/).
3. UP NOAH. [Public website](https://noah.up.edu.ph/) and [frontend repository](https://github.com/UPRI-NOAH/noah-frontend).
4. USCCB. [Genesis 8:6–12](https://bible.usccb.org/bible/genesis/8).
5. Diksiyonaryo.ph. [Tatag](https://diksiyonaryo.ph/search/tatag).
6. Apple Human Interface Guidelines. [Materials](https://developer.apple.com/design/human-interface-guidelines/materials).
7. Katatagan project. [Prototype report](PROTOTYPE-REPORT-AND-RUN-GUIDE.md), [NOAH integration handoff](NOAH-INTEGRATION-HANDOFF.md), and [persona configuration](prototype_noah_rag/config.env.example).
8. W3C. [WCAG 2.2](https://www.w3.org/TR/WCAG22/).
