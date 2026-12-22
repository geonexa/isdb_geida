import type { Block } from "@/features/guide/content";
import type { CaseStudy } from "@/features/case-studies/content";

/**
 * The Karabakh canal case study. It is an example only: do not link it to an actual project, of
 * IsDB or anyone else. Every figure comes from the runs behind the pictures (22 December 2026); the original pictures, maps, report and input files are kept outside the repository, in
 * case_studies/karabakh-canal/. "Short of water": cropland that meets less than 50% of its June–August water demand, on the
 * average map of the four low-water summers (2018, 2021, 2023, 2025) or the four better ones (2019, 2020, 2024, 2026).
 */
const shot = (name: string, alt: string, cap: string): Block => ({ shot: name, alt, cap });

export const KARABAKH_CANAL: CaseStudy = {
  slug: "karabakh-canal",
  title: "Where does the water run short? The Karabakh irrigation canal, Azerbaijan",
  short: "Finding where a long canal runs short of water, in Azerbaijan",
  summary: "An example of how a project team can use GEIDA to see which farmland along a long canal runs short of water in summer, and which places to visit first.",
  place: "From the Mingachevir reservoir to the Araz river, Azerbaijan",
  sectors: "Agriculture and water",
  stage: "Project preparation",
  cover: "10-water-stress",
  coverAlt: "GEIDA showing how much of their summer water demand the fields along the Karabakh canal meet",
  figures: [
    ["2,174 km²", "studied along the canal"],
    ["150 km²", "of cropland short of water in low-water summers, against 66 km² in better ones"],
    ["1/5 of the land", "holds almost half of the shortage"],
    ["9 summers", "compared, 2018 to 2026"],
  ],
  note: "This is only an example and is not related to any actual project. The canal and the satellite data are real. The project shown in GEIDA, its team, dates and targets were made up, and the study area was drawn for this example from the mapped canal.",
  files: [["Karabakh canal water report (PDF)", "/files/case-studies/karabakh-canal-water-report.pdf"]],
  chapters: [
    {
      id: "question", title: "The canal and the question", short: "The question",
      blocks: [
        { p: "The Karabakh irrigation canal carries water from the Mingachevir reservoir towards the Araz river, across the dry plains of central Azerbaijan. It is about 170 km long, with farmland beside it for most of the way." },
        { p: "For this example, imagine a team that is planning how to improve irrigation along the canal. It cannot start everywhere at once, so it wants to know:" },
        { steps: [
          "How much of the farmland runs short of water in summer?",
          "Is it the same in every year?",
          "Which places run short most: those far along the canal, or those far away from it?",
          "Where should the engineers go first?",
        ] },
      ],
    },
    {
      id: "project", title: "Create the project and set its area", short: "Create the project",
      blocks: [
        { p: "The team creates the project in GEIDA and chooses the project preparation stage." },
        shot("01-onboarding-identity", "The first step of the new project form for the Karabakh canal", "Step 1: the name, country, sector and stage."),
        { p: "The area follows the whole canal and the farmland on its lower side, about 13 km wide or up to the Kura river: **2,174 km²**." },
        shot("03-onboarding-area-check", "The area along the canal checked on the map, with its size", "Step 2: the area, checked before it is saved."),
        { p: "The team also adds a file that cuts this farmland into **15 blocks**. The canal is divided into five sections of equal length, from the reservoir to the end. Each section is divided again by distance from the canal: within 4 km, 4 to 8 km, and more than 8 km." },
      ],
    },
    {
      id: "short", title: "How much land runs short of water?", short: "How much land is short?",
      blocks: [
        { p: "**ET deficit and water stress** compares the water that the land really uses with the water that the weather demands. A field with plenty of water meets most of its demand. A field that is short of water meets much less." },
        shot("09-water-stress-settings", "The settings of the analysis: cropland only, June to August, 2018 to 2026, short of water below 50%", "Cropland only, June to August, for nine summers. The team counts land below 50% of the demand as short of water."),
        shot("10-water-stress", "Map of the share of summer water demand met along the canal, 2018 to 2026", "Average of nine summers. Green fields meet 60% or more of their demand. Orange and red fields meet less than 40%."),
        { p: "On average, the cropland meets **62%** of its summer demand, and 12% of it is short of water. The map already shows that the problem is not spread evenly: the middle of the canal is mostly green." },
      ],
    },
    {
      id: "years", title: "Is every summer the same?", short: "Is every summer the same?",
      blocks: [
        { p: "No. The chart shows four weaker summers, 2018, 2021, 2023 and 2025, when the land met 58 to 59% of its demand." },
        shot("24-demand-met-by-summer", "Chart of the share of water demand met in each summer from 2018 to 2026", "Each bar is one summer. 2024 was the best, with 68%."),
        { pictures: [
          shot("13-water-stress-2024", "Map of the summer of 2024, mostly green", "2024, the best summer: 7% of the cropland was short of water."),
          shot("11-water-stress-2023", "Map of the summer of 2023, with more yellow, orange and red", "2023, a low-water summer: 21% was short of water."),
        ] },
        { p: "Was it simply less rain? The team checks the rainfall of each year." },
        shot("15-rainfall-by-year", "Rainfall for each year from 2018 to 2025", "Rainfall by year. 2023 was the wettest year and 2025 the driest. Both had a low-water summer."),
        { find: "Yearly rain does not explain the weak summers. In this dry plain, summer crops depend on what the canals bring." },
      ],
    },
    {
      id: "where", title: "Which places run short first?", short: "Which places run short?",
      blocks: [
        { p: "One bad summer can mislead. So in the **Toolbox**, the team makes one average map of the four low-water summers and one of the four better summers. Then it asks for the result in each of the 15 blocks." },
        shot("16-toolbox-average", "The average tool with the maps of four low-water summers chosen", "Four summers become one map."),
        shot("19-demand-met-by-block", "The 15 blocks coloured by the share of water demand met in low-water summers", "Low-water summers. The palest blocks meet the smallest share of their demand."),
        { p: "This table shows how much of the cropland in each block is short of water in low-water summers. The figure for the better summers is in brackets." },
        { head: ["Along the canal", "Within 4 km", "4 to 8 km", "More than 8 km"], rows: [
          ["Section 1 (start)", "**42%** (16%)", "**46%** (8%)", "**38%** (14%)"],
          ["Section 2", "5% (1%)", "16% (5%)", "20% (9%)"],
          ["Section 3", "4% (2%)", "2% (1%)", "9% (5%)"],
          ["Section 4", "10% (6%)", "24% (14%)", "**39%** (18%)"],
          ["Section 5 (end)", "9% (3%)", "22% (14%)", "**28%** (17%)"],
        ] },
        { p: "The team expected the far end of the canal to suffer most. The answer is different:" },
        { list: [
          "**The first section, close to the reservoir,** runs short at every distance.",
          "**In the last two sections, distance from the canal matters.** Beside the canal, about 1 field in 10 is short of water. More than 8 km away, it is about 1 in 3.",
          "**The middle section** is hardly affected, even in low-water summers.",
        ] },
        { find: "The first section and the far side of the last two sections hold about a fifth of the cropland, but almost half of the land that is short of water: 72 of 150 km²." },
      ],
    },
    {
      id: "sure", title: "How sure is this?", short: "How sure is this?",
      blocks: [
        { p: "Before showing this to anyone, the team tries to prove itself wrong." },
        { head: ["Could it be…", "What the data shows"], rows: [
          ["The 50% limit?", "No. With 40%, 45% or 55%, the same places still hold 43% to 48% of the shortage."],
          ["One unusual summer?", "No. In eight of the nine summers these places hold 41% to 56% of the shortage. In 2026 it was 31%."],
          ["Hotter weather?", "No. The demand of the weather is already part of the calculation."],
          ["Losses from the main canal?", "Possible in the last two sections, where the water has travelled furthest. Unlikely in the first section, which gets its water first."],
          ["Something else?", "Possible. Salty soil, broken field channels, empty fields or crops that end before summer look the same from space."],
        ] },
        { find: "GEIDA shows where water is short and how often. It does not show why. That needs a visit." },
      ],
    },
    {
      id: "report", title: "Make a report to share", short: "The report",
      blocks: [
        { p: "The team puts the results in a report, with a summary and a short note for each part. GEIDA adds the maps, charts and sources, and makes a PDF and a web page." },
        shot("27-web-report", "The web version of the report with a map, summary and key figures", "The web report. Readers can switch the maps on and off."),
        shot("23-map-layout", "The map layout window with the water demand map", "Any map can also be saved on its own, with a title, legend and scale."),
        { files: true },
      ],
    },
    {
      id: "decision", title: "What it means for the example project", short: "For the project",
      blocks: [
        { head: ["Where", "Cropland short of water in low-water summers", "What to check there"], rows: [
          ["Section 1, all distances", "36 km² of 85 km²", "Field channels, pumps and soil. Repairing the main canal alone may not help here."],
          ["Section 4, more than 8 km away", "16 km² of 41 km²", "How much water leaves the main canal here, and the side canals that carry it further."],
          ["Section 5, more than 8 km away", "20 km² of 69 km²", "The same, and whether this land gets its water from this canal or another one."],
          ["Section 3", "12 km² of 249 km²", "What works well here, and whether it can be copied."],
        ] },
        { p: "The same figure can become a target. The team adds it to the results framework, with 150 km² as the starting value. After the works, the same analysis shows whether the number went down." },
        shot("22-baseline-from-analysis", "The results framework with 150 km² as the baseline of the first indicator", "The starting value comes from the analysis."),
      ],
    },
    {
      id: "before-you-use", title: "Check before you decide", short: "Check before you decide",
      blocks: [
        { p: "This is a first look from a desk. Before using figures like these to plan works:" },
        { list: [
          "**Use the official service area.** The strip and its blocks were drawn from the mapped canal. Some of this land may get its water from another canal, or from wells.",
          "**Compare with water records.** The flow measured along the canal would show how much water really arrives in each section.",
          "**Ask what was planted.** Land without a summer crop also meets little of its demand. That does not mean a crop was lost.",
          "**Test the soil.** Salty soil is common in dry plains, and more water alone does not solve it.",
          "**Mind the size of the squares.** Each square on the water maps is 300 m wide. They suit districts and blocks, not single fields.",
        ] },
        { p: "**Try it for your own project.** Sign in, create a project and start with one question. The [user guide](/guide) helps you with each step." },
        { p: "Sources: FAO WaPOR version 3; ESA WorldCover 2021; canal © OpenStreetMap contributors." },
      ],
    },
  ],
};
