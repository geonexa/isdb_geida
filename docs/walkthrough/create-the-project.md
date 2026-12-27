# Create the project

Steps 1 to 5 are the five parts of the project form. Open **Projects > New project**. After step 1 the project is saved as a
draft, so you can stop and come back later.

**Needed to submit for review:** project code, title, country, sector, cycle stage and the area. Everything else can be left
empty or added later.

## Step 1: Identity

The basic facts about the project.

![The Identity step with code, title, country, sector, stage and dates](../assets/images/walkthrough/01-onboarding-identity.webp)

| Field | What it means | Moroto example |
|---|---|---|
| **Project code** (required) | The project's unique code: three letters, then letters, numbers or hyphens. IsDB codes are usually the country's three letters and four digits, for example `UGA1072`. If the first letters match a country, GEIDA selects it for you. Two projects can't share a code. | `DEMO-UGA-01` |
| **Title** (required) | The project's name as in its documents, up to 300 characters. | Moroto Education and Health Access Project |
| **Country** (required) | The IsDB member country. The map moves there, and GEIDA uses it to check the area in step 2. | Uganda |
| **Sector** (to submit) | The main field of work. Choose one; other fields go under themes in step 3. | Education |
| **Cycle stage** (to submit) | Where the project is in the [IsDB project cycle](../introduction/project-cycle.md). It decides which phase opens first in Analyses (see below). | PCN – Project Concept Note |
| **Start date** | The planned or actual start. | 01/07/2027 |
| **Expected completion** | The planned end. It can't be before the start date. | 30/06/2031 |
| **Operations team leader (OTL)** | The person at IsDB who leads the project. | Example team leader |
| **Regional hub** | The IsDB office in charge of the project. | Regional Hub – Kampala (Uganda) |
| **Location** | The place in words, as in the project documents. It is shown on the project page and in the list. It does **not** set the area on the map; step 2 does. | Moroto district, Karamoja, north-eastern Uganda |

![The lower part of the Identity step with team leader and regional hub](../assets/images/walkthrough/02-onboarding-identity-more.webp)

**Cycle stages and phases**

| Stage | Meaning | Phase opened in Analyses |
|---|---|---|
| PCN | Project Concept Note | Preparation |
| PPRR | Project preparation | Preparation |
| PAD | Appraisal | Preparation |
| PIASR | Implementation | Implementation |
| PCR | Completion | Completion |
| PPER | Post-evaluation | Completion |

Select **Create draft and continue**.

## Step 2: Area

The area of influence. **Every map and analysis uses this area**, so its size changes every result.

![The district boundary checked on the map, with its size](../assets/images/walkthrough/03-onboarding-area-check.webp)

There are five ways to set it:

| Method | What to enter | Use it when |
|---|---|---|
| **Upload** | A GeoJSON, KML/KMZ, GeoPackage or zipped shapefile. If it has several shapes, tick the ones to use. | You have the boundary as a file. **Used for Moroto:** `Moroto_district.geojson` |
| **Draw** | One or more polygons, rectangles or circles drawn on the map. | You know the place but have no file |
| **Admin units** | **Level** (1 province or region, 2 district, 3 sub-district), **Within** (the larger unit it belongs to), then one or more units from the list or the map. | The project follows official borders |
| **Point + buffer** | **Latitude**, **Longitude** and **Radius (km)**, or select the point on the map. | The project is around one site |
| **Whole country** | Nothing. | The programme covers the whole country |

Then:

1. **Check area** shows the shape, its size, how much of it lies in the country, and any problem GEIDA found or repaired.
2. **Use this area** saves it. **Discard** drops it.
3. **Continue** goes to the next step.

For Moroto the check shows **3,528 km²**.


## Step 3: Themes and components

What the project is about, and the parts it is made of.

![Three themes selected and the project components](../assets/images/walkthrough/05-onboarding-themes.webp)

| Field | What it means | Moroto example |
|---|---|---|
| **Themes** | All the topics the project touches. Choose as many as fit: Water, Agriculture, Education, Health, Transport, Energy, Urban, Infrastructure. They describe the project. The analyses listed as *Recommended* come from the CRIs in step 4. | Education, Health, Transport |
| **Component name** | One main part of the project, as in its documents. **Add component** adds another. | See below |
| **Component description** | One line on what this part will do. Optional. | See below |

| Component | Description |
|---|---|
| Schools closer to children | New and upgraded classrooms where children live far from a school |
| Better health care | Upgraded health facilities in the least served subcounties |
| Moroto–Tapac access road | Upgrade of the existing 27 km track to Tapac |

Select **Save and continue**.

## Step 4: Results

The project's Results Framework: what it will count or measure to show that it worked. Each card is one indicator.

![The results framework with its indicators](../assets/images/walkthrough/06-onboarding-results-framework.webp)

### The fields of an indicator

| Field | What it means | How to fill it in |
|---|---|---|
| **Level** | How far-reaching the result is. **Output:** what the project delivers, such as schools built. **Outcome:** what changes for people because of it. **Impact:** the long-term change it contributes to. | Choose one |
| **CRI** | The matching Core Result Indicator from IsDB's list. | Type its number or a word, such as `9.3` or `school`, and select it. GEIDA then fills in the empty statement and unit, the tier, the geospatial role and the male / female box. Leave it empty if no CRI fits. |
| **Statement** | What is counted, in one sentence. | Required, unless you picked a CRI |
| **Unit** | What the number is in: people, km, ha, Number. | If it differs from the CRI's unit, GEIDA warns you |
| **Tier** | Where the indicator comes from. **Project CRI:** from IsDB's list. **TA CRI:** the three list indicators for technical assistance (17.1, 17.2, 17.4). **Project-specific:** the team's own. | Set for you when you pick a CRI |
| **Baseline** and **Baseline year** | The value before the project starts, and the year it was measured. | Leave empty if not known yet. Use `0` when nothing has been built yet. |
| **Target** and **Target year** | The value the project aims for, and by when. | The project team decides this. GEIDA doesn't suggest it. |
| **Geospatial role** | How maps and satellite data can help with this indicator (see below). | Set for you when you pick a CRI |
| **Means of verification** | Where the proof will come from. | For example completion certificates, a survey or a GEIDA analysis |
| **Report male / female values** | Marks an indicator whose values should be reported separately for men and women. It shows as *M/F* on the Results page. It doesn't add extra number fields or change an analysis. | Tick it for indicators that count people and need this split |

**Geospatial roles**

| Role | Meaning |
|---|---|
| **Measure** | GEIDA can measure the indicator itself |
| **Estimate** | GEIDA can give an approximate value |
| **Verify** | GEIDA can help confirm a number the project reports |
| **Context** | GEIDA can give background that explains it |
| **Recorded** | The project enters the value; it isn't computed |
| **None** | No link to map data |

### The four indicators of the example

| | Indicator 1 | Indicator 2 | Indicator 3 | Indicator 4 |
|---|---|---|---|---|
| **Level** | Outcome | Output | Output | Output |
| **CRI** | none | 9.3 | 8.1 | 2.2 |
| **Statement** | People living more than 5 km from a school | Educational Institutions Built, Upgraded or Equipped | Health Facilities Constructed, Upgraded or Equipped | Expressways/Highways/Rural or Local Roads Built, Upgraded or Rehabilitated |
| **Unit** | people | Number | Number | km |
| **Tier** | Project-specific | Project CRI | Project CRI | Project CRI |
| **Baseline** | empty for now | 0 (2027) | 0 (2027) | 0 (2027) |
| **Target** | empty for now | 3 (2031) | 2 (2031) | 27 (2031) |
| **Geospatial role** | None | Verify | Verify | Verify |
| **Means of verification** | GEIDA: Access to services | Completion certificates; satellite images | District health office records | Road survey; satellite images |
| **Male / female** | No | No | No | No |

**Why are the first baseline and target empty?** Nobody knows today's number yet, so the team can't set a sensible target either. The analysis in [step 6](run-the-analyses.md#step-6-who-is-far-from-a-school)
finds it, and [step 9](use-the-results.md#step-9-fill-in-the-baseline) fills in both. The other three start at 0 because the
project hasn't built anything yet.

**GEIDA can help with**, on the right, lists the CRIs you picked that map data can support.

**Save** keeps your work and stays on the page. **Save and continue** goes to the last step.

## Step 5: Documents and review

Links to the project's documents, a summary to check, and who may see the project.

![The last step with a document link, the summary and who can see the project](../assets/images/walkthrough/07-onboarding-review-submit.webp)

| Field | What it means | Moroto example |
|---|---|---|
| **Document type** | PCN, PAD / appraisal, PIASR, PCR, Map, Boundary file or Other. | Other |
| **Title** | The name to show. Optional. | Uganda census 2024 (UBOS) |
| **Link** | The web address, starting with `http://` or `https://`. GEIDA keeps the link, not the file, so readers need access to the place it leads to. | `https://www.ubos.org/` |
| **Summary** | What you entered in steps 1 to 4. **Edit** goes back to a step. | 3 themes, 3 components, 4 indicators |
| **Who can see this project after it is published?** | **Shared with GEIDA users:** anyone signed in can view it, but not edit it. **Private:** only you, reviewers and administrators. You can change it later. | Shared with GEIDA users |

To finish, choose one:

- **Save as draft** keeps it for you to continue. Only you, reviewers and administrators can see it.
- **Submit for review** sends it to a reviewer, who publishes it or returns it with a comment. If something required is missing,
  the page says what.

You can run analyses while the project is still a draft, as soon as it has an area.

![The published project with its details and its area on the map](../assets/images/walkthrough/10-project-overview.webp)

Next: [Run the analyses](run-the-analyses.md).
