import type { Block } from "@/features/guide/content";
import type { CaseStudy } from "@/features/case-studies/content";

/**
 * The Moroto case study. Every figure comes from the runs behind the pictures (22 December 2026) or the Uganda census 2024;
 * the original pictures, maps, reports and input files are kept outside the repository, in case_studies/moroto/.
 */
const shot = (name: string, alt: string, cap: string): Block => ({ shot: name, alt, cap });

export const MOROTO: CaseStudy = {
  slug: "moroto",
  title: "Bringing schools and health care closer in Moroto, Uganda",
  short: "Schools, health care and an access road in Moroto, Uganda",
  summary: "How a project team can use GEIDA to find who is far from services, check a road and choose where to build, before writing the concept note.",
  place: "Moroto district, Karamoja, Uganda",
  sectors: "Education, health and transport",
  stage: "Project Concept Note",
  cover: "12-schools-all-people",
  coverAlt: "GEIDA showing the distance to the nearest school across Moroto district",
  figures: [
    ["15,049", "people live more than 5 km from a school"],
    ["21,044", "people live more than 5 km from health care"],
    ["6 in 10", "people in Tapac are far from health care"],
    ["27 km", "of road checked, with no river flooding mapped"],
  ],
  note: "This is only an example and is not related to any actual project. The places and the data are real. The project, its targets and its dates were made up to show how GEIDA is used.",
  files: [
    ["Education and health report (PDF)", "/files/case-studies/moroto-education-and-health-report.pdf"],
    ["Access road report (PDF)", "/files/case-studies/moroto-tapac-road-report.pdf"],
  ],
  chapters: [
    {
      id: "need", title: "The need and the objective", short: "The need",
      blocks: [
        { p: "Moroto is a district in Karamoja, in the dry north-east of Uganda. About 104,000 people live there. In the 2024 census, **61% of its children aged 6–12 were not in school**: 12,676 out of 20,726." },
        { p: "The need is not the same everywhere. In Moroto town, about 2 in 10 children are out of school. In Tapac, in the mountains to the south, it is almost 9 in 10." },
        { head: ["Subcounty", "Children aged 6–12 not in school"], rows: [
          ["Tapac", "89%"], ["Lotisan", "80%"], ["Katikekile", "65%"], ["Loputuk", "62%"], ["Nadunget Town Council", "60%"], ["Nadunget", "58%"], ["Rupa", "52%"], ["South Division (Moroto town)", "20%"], ["North Division (Moroto town)", "19%"],
        ] },
        { p: "A project team wants to bring schools and health care closer to people, and to improve the road from Moroto town to Tapac. Before writing the concept note, they need answers to four questions:" },
        { steps: [
          "Who lives far from a school, and where?",
          "Who lives far from health care, and where?",
          "Can the road to Tapac be improved?",
          "Where could a new school or health post go?",
        ] },
      ],
    },
    {
      id: "project", title: "Create the project and set its area", short: "Create the project",
      blocks: [
        { p: "The team starts by creating a project in GEIDA. The form has five short steps, and a draft can be saved at any time." },
        shot("01-onboarding-identity", "The first step of the new project form, with code, title, country and sector", "Step 1: the name, country, sector and stage of the project."),
        { p: "Next comes the area. The team uploads a file with the district boundary. GEIDA checks it, shows it on the map and confirms that it lies in Uganda: **3,528 km²**." },
        shot("03-onboarding-area-check", "The district boundary checked on the map, with its size", "Step 2: the district boundary, checked before it is saved."),
        { p: "They then choose the themes, describe the three parts of the project and add the results they want to track. The first result is the number of people living more than 5 km from a school. Its starting value is still unknown, so they leave it empty. GEIDA will give it to them." },
        shot("06-onboarding-results-framework", "The results framework with four indicators", "Step 4: the results framework, linked to IsDB core result indicators."),
        { p: "After a reviewer publishes the project, everything about it is in one place: the area, the results, the analyses and the reports." },
        shot("10-project-overview", "The published project with its details and area on the map", "The project page, ready for the analyses."),
        { note: "New to this? The user guide explains each step in [Create a project](/guide/create-a-project)." },
      ],
    },
    {
      id: "schools", title: "Who is far from a school?", short: "Far from a school",
      blocks: [
        { p: "The team opens **Analyses**, chooses **Access to services** and picks schools, with a distance of 5 km. GEIDA combines the mapped schools with a map of where people live." },
        shot("12-schools-all-people", "Map of the distance to the nearest school, with the number of people farther than 5 km", "Green areas are close to a school. Red areas are 10 km away or more."),
        { find: "**15,049 people live more than 5 km from a school**, about 1 in 9 people in the district." },
        { p: "Schools are for children, so they run it again for ages 5–14 only." },
        shot("14-schools-children", "The same analysis for children aged 5 to 14", "The same question for school-age children."),
        { find: "**4,162 children aged 5–14 live more than 5 km from a school**, out of about 37,000." },
        { p: "But where are these people? The team uploads the census subcounties to the **Toolbox** and adds up the people who are far from a school in each one." },
        shot("21-school-gap-by-subcounty", "Map of subcounties coloured by the number of people far from a school", "The darker the subcounty, the more people are far from a school."),
        { head: ["Subcounty", "People far from a school", "Share of its people"], rows: [
          ["Tapac", "6,800", "41%"], ["Rupa", "6,300", "29%"], ["Nadunget", "1,100", "7%"], ["Loputuk", "600", "3%"], ["Katikekile", "300", "2%"], ["The other four", "None", "0%"],
        ] },
        { find: "**Tapac and Rupa hold almost 9 in 10 of the people who are far from a school.** Tapac also has the most children out of school." },
        { warn: "Distance is not the only reason. In Lotisan everyone lives within 5 km of a school, yet 80% of children are not in school. A new building would not solve that, so the project should ask families there what keeps children at home." },
      ],
    },
    {
      id: "health", title: "Who is far from health care?", short: "Far from health care",
      blocks: [
        { p: "The same analysis works for health care. Only one setting changes: health facilities instead of schools." },
        shot("16-health-all-people", "Map of the distance to the nearest health facility", "Distance to the nearest mapped hospital, clinic or health post."),
        { find: "**21,044 people live more than 5 km from a health facility.** That is more than for schools." },
        shot("22-health-gap-by-subcounty", "Map of subcounties coloured by the number of people far from a health facility", "The same count by subcounty, for health care."),
        { head: ["Subcounty", "People far from health care", "Share of its people"], rows: [
          ["Tapac", "10,100", "61%"], ["Rupa", "6,100", "28%"], ["Nadunget", "1,700", "11%"], ["Lotisan", "1,500", "31%"], ["Loputuk", "900", "5%"], ["Katikekile", "600", "4%"], ["The other three", "None", "0%"],
        ] },
        { find: "**Tapac stands out again.** About half of all the people who are far from health care live there." },
      ],
    },
    {
      id: "road", title: "Can the road to Tapac be improved?", short: "The road to Tapac",
      blocks: [
        { p: "Tapac is 27 km from Moroto town by a rural road. The team uploads the road and uses the **Buffer** tool to draw a zone of 1 km on each side. This zone becomes the area of a second project, so every check looks only at the land along the road." },
        shot("25-road-project-area", "The zone along the road checked as a project area", "The land within 1 km of the road: 56.7 km²."),
        { p: "Six ready-made analyses give a first picture:" },
        { head: ["Question", "Answer"], rows: [
          ["How steep is it?", "Mostly gentle: 5.8° on average. 11% of the land is steep (15° or more)."],
          ["What covers the land?", "Grassland 55%, cropland 10%, trees 2%, buildings 2.5%."],
          ["Who lives along it?", "About 36,000 people, most of them in Moroto town."],
          ["Which schools are there?", "8 schools, all near the Moroto end."],
          ["Which health facilities?", "5 facilities, all near the Moroto end."],
          ["Does it flood?", "No river flooding is mapped, even in a very rare (500-year) flood."],
        ] },
        shot("27-road-slope", "Map of the slope along the road", "Darker colours are steeper. The steep parts are where the design needs the most care."),
        shot("31-road-population", "Map of the people living along the road", "Most people along the road live in Moroto town, with smaller settlements towards Tapac."),
        shot("37-road-flood", "The flood analysis, which shows no river flooding along the road", "No river flooding is mapped along the route."),
        { find: "**Nothing here rules the road out.** It would connect Tapac with the schools and health facilities in Moroto town." },
        { warn: "The flood maps cover larger rivers only. Karamoja also has flash floods in small streams, so each crossing needs a visit by an engineer." },
      ],
    },
    {
      id: "sites", title: "Where could a new school or health post go?", short: "Possible sites",
      blocks: [
        { p: "**Site suitability** looks for land that meets your own conditions. The team sets five. The first three must be met; the other two raise the score." },
        { head: ["Condition", "Why it matters"], rows: [
          ["More than 5 km from a school (or health facility)", "Build where the service is missing. Must be met."],
          ["At least 50 people per km²", "Build where people live. Must be met."],
          ["Slope of 10° or less", "Easier and cheaper to build on. Must be met."],
          ["Within 1 km of a road", "Easier for children, patients, staff and supplies to reach."],
          ["Open land: grass, shrub or bare", "Avoids farmland, forest and homes."],
        ] },
        shot("38-site-school-settings", "The conditions for a new school in the site suitability form", "Each condition has limits, a weight and a box to make it a must."),
        shot("39-site-school", "Map of the land suited to a new school", "Green areas meet the conditions for a new school. Grey areas miss at least one must."),
        { find: "**37 possible sites for a school.** Only 2% of the district fits. The largest site, 14 km², is in Tapac." },
        shot("41-site-health", "Map of the land suited to a new health post", "The same search for a new health post."),
        { find: "**38 possible sites for a health post.** The same large site in Tapac is among them, so a school and a health post could share one place." },
        { p: "A school there would bring about **2,900 people** within 5 km of a school who are not today. A health post on the same site would do this for about **3,000 people**. These two counts were made separately, from the same population map." },
      ],
    },
    {
      id: "maps", title: "Make the maps", short: "The maps",
      blocks: [
        { p: "Any result can become a finished map. The **Map layout** window adds the title, legend, scale, north arrow, sources and logos. The team only changes the title, then saves each map as a picture or a PDF." },
        shot("42-map-layout", "The map layout window with the school map", "The map layout window, ready to save or print."),
        { pictures: [
          shot("map-1", "Finished map: distance to the nearest school", "Map 1. Distance to the nearest school."),
          shot("map-2", "Finished map: distance to the nearest health facility", "Map 2. Distance to the nearest health facility."),
          shot("map-3", "Finished map: slope along the road", "Map 3. Slope along the Moroto–Tapac road."),
          shot("map-4", "Finished map: land suited to a new school", "Map 4. Land suited to a new school."),
          shot("map-5", "Finished map: land suited to a new health post", "Map 5. Land suited to a new health post."),
        ] },
      ],
    },
    {
      id: "report", title: "Make a report to share", short: "The report",
      blocks: [
        { p: "In **Reports**, the team picks the analyses to include and writes a short summary in its own words. GEIDA adds the maps, figures, tables and sources, and makes a PDF and a web page." },
        shot("44-report-builder", "The report form with its title, summary and list of analyses", "Choose the analyses, write the summary, then select Generate."),
        shot("46-web-report", "The web version of the report with a map, summary and key figures", "The web report. Readers can switch the maps on and off."),
        { p: "A share link lets a partner open the web report without a GEIDA account. The team decides how long the link works." },
        shot("45-report-share-link", "The share link of the report", "One link for partners and government offices."),
        { files: true },
      ],
    },
    {
      id: "concept-note", title: "What it means for the concept note", short: "For the concept note",
      blocks: [
        { p: "The team now has facts for each part of the concept note:" },
        { head: ["Part of the concept note", "What the team can write"], rows: [
          ["The problem", "15,049 people live more than 5 km from a school and 21,044 from health care. 61% of children aged 6–12 are not in school."],
          ["Where to work", "Start in Tapac, then Rupa. Tapac has the largest share of people far from both services and the most children out of school."],
          ["What to build", "A school and a health post in Tapac, possibly on one site, and a better road to Moroto town."],
          ["What else is needed", "Work with families in places like Lotisan, where schools are near but children stay at home."],
          ["Risks", "Steep parts of the road, flash floods at stream crossings, and school and health lists that need checking."],
          ["Results to track", "People living more than 5 km from a school: 15,049 in 2025. The same analysis can be run again later to see the change."],
        ] },
        { p: "The starting value that was empty at the beginning can now be filled in:" },
        shot("43-baseline-from-analysis", "The results framework with the baseline filled in from the analysis", "The baseline comes from the analysis. The target of 8,000 is only an example."),
      ],
    },
    {
      id: "before-you-use", title: "Check before you decide", short: "Check before you decide",
      blocks: [
        { p: "This is a first look from a desk. It shows where to go and what to ask; it does not replace a visit. Before using figures like these in a real project:" },
        { list: [
          "**Check the lists of schools and health facilities** with the district offices. They come from OpenStreetMap, where some places may be missing or closed.",
          "**Remember that distances are straight lines.** The walk is longer, above all in the mountains.",
          "**Use population figures as estimates.** The population map used here counts about 134,000 people in the district; the 2024 census counted about 104,000. The pattern matters more than the exact number.",
          "**Visit the possible sites.** Land ownership, water and the wishes of the community are not on these maps.",
        ] },
        { p: "**Try it for your own project.** Sign in, create a project and start with one question. The [user guide](/guide) helps you with each step." },
        { p: "Sources: Uganda census 2024 (Uganda Bureau of Statistics); schools, health facilities and roads © OpenStreetMap contributors; WorldPop population 2025; Copernicus elevation; ESA WorldCover 2021; Copernicus and JRC river flood maps." },
      ],
    },
  ],
};
