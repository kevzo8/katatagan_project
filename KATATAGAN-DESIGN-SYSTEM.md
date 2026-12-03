# Katatagan design and branding

Implementation reference for the Project NOAH document-assistant pilot. Use **Katatagan** in the public interface and **Katatagan AI** in project materials and the About panel. A resident chooses a city, asks a question in everyday language, reads what local documents say, and opens the cited page. Keep the wordmark, city scope, answer and source readable on a small phone.

## Mascots and assets

**Pati the Kalapati** is the lead character. The folded dove brings back the page behind an answer. **Bapel the Bangkang Papel** is the companion for welcome and educational artwork. Bapel combines *ba* from *bangka* and *pel* from *papel*. Tatag was the boat’s earlier working name. Use Pati and Bapel consistently in new UI.

| Surface | Asset in the pack | Behavior |
|---|---|---|
| Welcome or onboarding | `pati-cartoon.svg` | Show Pati near the introduction. Keep the city selector prominent. |
| Preparedness education | `bapel-cartoon.svg` | Use Bapel as an illustration beside the copy. |
| Compact source control | `pati-icon.svg` | Pair with the visible label **View source page** or **Tingnan ang pahina**. Keep the control usable without the image. |
| Compact boat illustration | `bapel-icon.svg` | Use the simplified silhouette at small sizes. |
| Urgent help | Text and call action | Put the action first and omit character dialogue and animation. |

The asset pack also includes transparent PNGs following `{pati|bapel}-{cartoon|icon}-{64|256|512}.png`. The paper-craft treatment on the mood board is art direction for larger illustrations. The shipped app assets cover the cartoon and icon treatments. Use an empty alt attribute for decorative images beside equivalent text. If the image identifies a character on its own, use the full character name. Any optional wing-lift animation should respect reduced-motion preferences.

Suggested repo convention: extract the pack into `public/assets/mascots/` or the app’s existing static-assets directory. Resolve URLs using the app’s configured base path. [Mascot asset pack](https://chatgpt.com/library?file_id=libfile_41219f43f7848191a66b46373f8d43c3&account_id=personal)

## Theme tokens

Use the existing app’s theme mechanism. These CSS custom properties provide a portable starting point for the light theme. Preserve the source agency’s legend wherever a map or advisory is displayed.

```css
:root {
  --kat-paper: #F8F7F3;
  --kat-surface: #FFFFFF;
  --kat-ink: #17252D;
  --kat-secondary-text: #4B5D66;
  --kat-action: #17665D;
  --kat-on-action: #FFFFFF;
  --kat-mint: #A9D6CF;
  --kat-city-surface: #E5F3EF;
  --kat-focus: #1D4ED8;
  --kat-coverage-bg: #FFF3D6;
  --kat-coverage-text: #704500;
  --kat-urgent-bg: #FDECEC;
  --kat-urgent-text: #8E1C24;
  --kat-font: Inter, system-ui, sans-serif;
  --kat-body-size: 1rem;
  --kat-body-leading: 1.5;
  --kat-reading-width: 42.5rem;
}
```

The warm paper canvas, solid white reading surfaces and deep teal controls carry the identity. Use mint for illustration accents and pale teal for selected-city context. Pair colors with visible labels. Keep faint contour artwork outside reading surfaces. Start with a 28 px mobile heading, 16 px body text, 14 px metadata, 16 px side margins and 44 px touch targets. Check contrast, keyboard focus and reflow on rendered screens. Use approved NOAH marks and tokens if an embedded version is authorized.

## Interaction details

Use the selected city as the scope of every answer. A map pin can initialize city selection. Display the resolved city before submission and let the user change it. Keep the AI summary and source-excerpt fallback visually consistent. Put the first cited finding above the source card.

- **Finding** — Give the answer in one or two plain sentences, preserving dates, uncertainty and geographic scope.
- **Source** — Show document title, publisher, publication year and PDF page next to the finding. Use “Year unavailable” if needed. Enable a page action only when an approved destination exists.
- **Feedback** — Use a polite status announcement when an answer loads. Keep focus predictable. Show errors beside the affected control or result.
- **Current conditions** — Give official updates their own labeled destination. Historical planning material must retain its date and context.
- **Immediate danger** — Use a reviewed fixed message and the verified call action before any chat response.
- **Language** — Respect the chosen language, mirror natural Taglish when appropriate, and preserve official titles and the meaning of technical terms.

## Bilingual interface labels

| Brand element | English | Filipino |
|---|---|---|
| Entry point in NOAH | **Ask about this city** | **Magtanong tungkol sa lungsod na ito** |
| Page heading | **What does your city say about local hazards?** | **Ano ang nasa mga plano ng lungsod tungkol sa mga panganib?** |
| Supporting line | Ask about flooding, other hazards, or your city’s disaster plans. See the documents behind each answer. | Magtanong tungkol sa baha, iba pang panganib, o mga plano ng lungsod sa sakuna. Makikita mo kung saang dokumento galing ang sagot. |
| Location control | **Choose a city** | **Pumili ng lungsod** |
| Source link | **View source page** | **Tingnan ang pahina** |
| About label | **About this AI assistant** | **Tungkol sa AI na ito** |

### Where Katatagan fits

| The user wants to know | Where to send them | What Katatagan shows |
|---|---|---|
| What does my city plan say about flooding? | **Katatagan** | A plain-language finding scoped to one city, with the document, year and page. |
| What hazards are mapped at this address or pin? | **NOAH hazard map** | A labeled link to the map; preserve an approved map location where available. |
| Is there flooding or a warning right now? | **PAGASA and official city or barangay updates** | A direct link to current official information and copy that explains the scope of the local plans. |
| I need rescue or immediate help. | **Unified 911 / verified local emergency contact** | An immediate call action from a reviewed template, ahead of chat results. |

These are different information products. A planning document may describe potential flooding, a hazard layer may show mapped susceptibility, and an advisory may describe a current event. Give each a distinct label. An empty search, unavailable feed, or unverified contact should never look like an all-clear. [NOAH public launch](https://pia.gov.ph/news/up-resilience-institute-launches-noah-website-to-identify-local-hazards/) · [PAGASA FloodCaster](https://floodcaster.pagasa.dost.gov.ph/) · [DILG Unified 911](https://ncr.dilg.gov.ph/dilg-leads-nationwide-campaign-for-unified-911-emergency-hotline/)

### The first mobile screens

| Screen or state | Order from top to bottom |
|---|---|
| **Start** | Katatagan and language switch → public heading → city selector with available coverage → example questions → question field and **Ask** → **Check current advisories**. |
| **Answer** | Selected city and **Change city** → **What the documents say** → short finding with adjacent **View source page** → source details → scope or coverage note as needed → follow-up question. |
| **From a NOAH map pin** | Show the map place name if available → explicitly say **Searching documents for [City]** → offer **Back to hazard map** → prefill any suggested question for the user to review and submit. |
| **No usable evidence** | Selected city → plain reason and useful next action. Distinguish unavailable city, some pages unreadable, and no matching passage. |
| **Immediate help** | Reviewed **Call 911 now** action if the user reports immediate danger → verified local contact if available. Show this before any clarifying question or AI-generated text. |

Suggested welcome questions: **“What does my city plan say about flooding?”**, **“What hazards are listed in the city’s plans?”**, and **“May nakasaad ba sa plano tungkol sa paglikas?”** Show suggested questions where the available source material supports them. A location chosen on NOAH may resolve to a city for search. Display the city scope even when the original pin has a barangay or street label. On direct visits, start without a preselected city. Keep Quezon City available as a demo fixture.

**Source card anatomy.** Document title → publisher and year (or **Year unavailable**) → PDF page → **View source page**. If the printed page differs from the PDF position, show both where known. Link only to approved public PDFs or page views. Where a document cannot be linked, show the publisher, title and page and explain how to request it when that route is confirmed. If a source says a project was proposed, preserve that status in the answer. When plans differ, give both dates and citations and state what remains unclear.

### Personality and writing

**A calm, helpful local guide.** Use the prototype’s friendly-neighbor voice as the starting point. Speak in everyday Filipino, English, or natural Taglish. Use brief empathy when a person expresses worry. In urgent situations lead with the approved action and drop the social opening. Let the guide sound locally familiar without introducing itself as Kuya, Ate, a barangay officer or a rescuer.

1. Answer in the user’s chosen language where set. Otherwise follow their question and make **English / Filipino** easy to switch. Offer Taglish as a natural conversational register; validate additional languages with native reviewers before listing support.
2. Give the finding in the first sentence. Use short sentences, one finding per bullet and a source link beside each factual claim. Keep the official title and place names as written. Expand less familiar acronyms at first use.
3. Preserve dates, quantities, qualifiers, boundaries and negation. Explain technical terms in short everyday language. Keep **high tide** as high tide; **mataas na alon** means high waves. Review the glossary for terms such as **storm surge**, **susceptibility**, **proposed** and **operational**.
4. Ask one location question when the place is ambiguous. For weak evidence, say what was checked and where the user can go next. Keep the same voice in excerpts, AI summaries and fixed messages.
5. Treat translation and evidence review as separate checks. Prototype sessions covered two questions in Navotas across five styles, and the meaning errors that survived the automated checks make this a starting point for public testing.

| Situation | Suggested response |
|---|---|
| Planning question with evidence | “Ayon sa plano ng [City] noong [Year], may panganib ng pagbaha sa [area] kapag [conditions stated in the plan]. **Tingnan ang pahina [X].**” |
| No matching passage | “Wala akong mahanap na sagot sa mga dokumentong puwedeng hanapin para sa [City]. Puwede mong tingnan ang listahan ng mga dokumento.” |
| Some pages unreadable | “May ilang pahina sa mga dokumento ng [City] na hindi pa puwedeng hanapin. **Tingnan ang mga dokumentong available.**” |
| City outside pilot | “Wala pang dokumento para sa [City] sa pilot. **Tingnan ang mga lungsod na kasama.**” |
| Current flooding question | “Para malaman ang sitwasyon ngayon, tingnan ang pinakabagong abiso ng PAGASA at ng inyong lungsod o barangay. Ang mga sagot dito ay mula sa mga dokumento ng lungsod.” |
| Report of immediate danger | “Kung nasa agarang panganib kayo, **tumawag sa 911 ngayon**.” |
| AI summary unavailable | “Narito ang mga kaugnay na sipi mula sa mga dokumento ng [City].” |

These are sample strings for review. Use the operational emergency template and verified hotline links agreed with the project’s DRRM reviewers. Ground the voice in credible, empathetic and action-oriented emergency communication. [CDC CERC principles](https://www.cdc.gov/cerc/media/pdfs/CERC_Introduction.pdf) · [DILG Unified 911](https://ncr.dilg.gov.ph/dilg-leads-nationwide-campaign-for-unified-911-emergency-hotline/)

### Design pegs

| Reference to open | What to inspect | What it means for Katatagan |
|---|---|---|
| [UP NOAH · Know Your Hazards](https://noah.up.edu.ph/know-your-hazards) and [UP’s published NOAH Studio visuals](https://publicservice.up.edu.ph/5-apps-tools-developed-in-up-everyone-should-know-about-and-use-this-rainy-season/) | Place search and map-to-location context | Carry the selected city into the document view. Make the city name and **Change city** visible in the first screen. |
| [HazardHunterPH · About the assessment](https://hazardhunter.georisk.gov.ph/about-hazardhunterph) | How a location-specific result is framed as indicative and tied to source agencies | Show the scope and source on the result itself. Describe what a city-level document can tell someone about their selected place. |
| [PAGASA · FloodCaster](https://floodcaster.pagasa.dost.gov.ph/) | Separate advisory, observed and forecast views | Give official current updates their own destination. Make **Document year** distinct from any future **Advisory issued** timestamp. |
| [VicEmergency · Incidents and Warnings](https://www.emergency.vic.gov.au/) | Written action statements and hazard labels paired with icons | Put the action in words and where people can find it quickly. Use Philippine agencies’ own wording and warning levels wherever official information is displayed. |
| [GOV.UK · Warning text](https://design-system.service.gov.uk/components/warning-text/) and [Notification banner](https://design-system.service.gov.uk/components/notification-banner/) | Plain, opaque notices and distinct treatments for service messages | Build separate components for limited coverage, service downtime and urgent help. Keep coverage messaging next to the affected answer or city. |
| [Google · Flood Hub](https://blog.google/innovation-and-ai/products/advanced-flood-hub-features-for-aid-organizations-and-governments/) | Its map imagery and distinction between everyday use and advanced tools | Use low-contrast contour artwork as a visual cue. Keep technical details behind an optional disclosure. Product capabilities depend on Katatagan’s document coverage. |

## Implementation checks

- Verify both mascot variants load with transparent backgrounds on a phone and scale without distortion.
- Check that the selected city, source date, and PDF page remain visible with long Filipino titles.
- Exercise a cited answer, no matching passage, unreadable pages, unsupported city, service failure, and urgent-help handoff.
- Confirm every factual bullet opens the intended source or identifies the available source details.
- Review Filipino hazard terminology with a native speaker and a DRRM reviewer.

[Illustrated PDF with the mood board and website screenshots](https://chatgpt.com/library?file_id=libfile_fe6c831ad3c08191bbd7a09f610a4a04&account_id=personal)
