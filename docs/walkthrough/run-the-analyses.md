# Run the analyses

Steps 6 to 8 answer the team's three questions. Each analysis is started once with its settings, and the result stays with the
project.

## Step 6: Who is far from a school?

1. Open the project and select **Analyses**.
2. Keep the **Preparation** phase selected at the top.
3. Open **People and socio-economics > Access to services** and select **Run**.
4. Fill in the settings and select **Start**.

![The settings of Access to services](../assets/images/walkthrough/11-schools-settings.webp)

| Field | What it means | Moroto example |
|---|---|---|
| **Service** | What people need to reach: schools, health facilities, markets, water points or roads. The places come from OpenStreetMap. | Schools |
| **Within (km)** | The distance you call "close enough", from 0.5 to 30 km. It starts at 2. People beyond it are counted as far. | 5 |
| **People counted** | Everyone, or one group: school-age children 5–14, children under 5, women 15–49, or people 65 and over. | Everyone (WorldPop) |
| **Year** | The year of the population map. | 2025 |
| **Summarise by** | The size of the units in the results table: province or region, district, or sub-district. It changes the table, not the total. | Sub-district (level 3) |

![Map of the distance to the nearest school](../assets/images/walkthrough/12-schools-all-people.webp)

**How to read it:** green is close to a school, red is 10 km away or more.

The team ran it three times, changing one setting each time:

| Service | People counted | Result |
|---|---|---|
| Schools | Everyone | **15,049 people** live more than 5 km from a school, about 1 in 9 |
| Schools | School-age children 5–14 | **4,162 children** live more than 5 km from a school |
| Health facilities | Everyone | **21,044 people** live more than 5 km from a health facility |

!!! note "What the numbers don't say"
    Distances are straight lines, so the real journey is longer. Some schools may be missing from the map. The population map counts
    about 134,000 people here; the 2024 census counted about 104,000. Trust the pattern more than the exact number.

Method and data: [Access to services](../analyses/people.md#access-to-services).

## Step 7: Where do they live?

The team wants the count for each subcounty of the 2024 census. GEIDA has no ready-made analysis for a file of your own, so they
use three tools in the **Toolbox**. First they add the subcounty boundaries under **Toolbox > Files**.

### 7a. Mark the land that is far from a school

Tool: **Reclass**. It replaces the values of a map with new ones.

![The Reclass tool](../assets/images/walkthrough/18-toolbox-mark-far-land.webp)

| Field | What it means | Moroto example |
|---|---|---|
| **Input** | The map to change. | Distance to a school (the result of step 6) |
| **Reclass values** | Groups of three numbers: *new value; from; to (less than)*. | `0;0;5;1;5;1000` means: from 0 to 5 km becomes 0 (near), from 5 to 1,000 km becomes 1 (far) |
| **Result name** | The name shown under Results. | Far from a school (over 5 km) |

### 7b. Keep only the people on that land

Tool: **Multiply**. It multiplies two maps, cell by cell. People × 1 stays the same, and people × 0 becomes 0, so only those far
from a school remain.

![The Multiply tool](../assets/images/walkthrough/19-toolbox-count-people.webp)

| Field | What it means | Moroto example |
|---|---|---|
| **Input1** | The first map. | Far from a school (over 5 km) |
| **Input2** | The second map, with its year. | Population (WorldPop), 2025 |
| **Result name** | The name shown under Results. | People far from a school |

### 7c. Add them up for each subcounty

Tool: **Zonal statistics by polygon**. It summarises a map inside each shape.

![The Zonal statistics by polygon tool](../assets/images/walkthrough/20-toolbox-by-subcounty.webp)

| Field | What it means | Moroto example |
|---|---|---|
| **Raster** | The map to summarise. | People far from a school |
| **Polygons** | The shapes to summarise it in: admin units or your own file. | Moroto_subcounties_census2024.geojson |
| **Raster values** | Whether the map holds measured values or classes such as land cover. | Detect automatically |
| **Statistics** | What to work out in each shape. **Sum** adds everything up; **Mean** gives the average. | Sum |
| **Result name** | The name shown under Results. | People far from a school, by subcounty |

![Map of subcounties by the number of people far from a school](../assets/images/walkthrough/21-school-gap-by-subcounty.webp)

**Result:** about 6,800 people in Tapac and 6,300 in Rupa. Together they are almost 9 in 10 of the people far from a school, so
the team starts there.

More about the tools: [Toolbox](../introduction/toolbox.md).

## Step 8: Where could a new school go?

Open **Analyses > Site selection and planning > Site suitability** and select **Run**. You list the conditions a good site must
meet, and GEIDA finds the land that fits.

![The conditions for a new school](../assets/images/walkthrough/38-site-school-settings.webp)

### The fields of a condition

| Field | What it means |
|---|---|
| **Layer** | What to look at: slope, land cover, population density, distance to schools, roads and more. |
| **from / to** | The values that are acceptable. Leave one side empty for no limit. Land cover has a list of types to choose from instead. |
| **Weight** | How important the condition is compared with the others. GEIDA shows it as a share of the total. |
| **Must-have** | Land that fails this condition is left out, however well it does on the others. |

The form opens with example conditions. The team removed them and added these five:

| Condition | from | to | Weight | Must-have | Why |
|---|---|---|---|---|---|
| Slope | | 10° | 25 | Yes | Easier and cheaper to build on |
| Distance to schools | 5 km | | 25 | Yes | Build where a school is missing |
| Population density | 50 people per km² | | 25 | Yes | Build where people live |
| Distance to roads | | 1 km | 15 | No | Easier to reach |
| Land cover | shrubland, grassland, bare or sparse vegetation | | 10 | No | Keeps farmland, forest and homes free |

### The other settings

| Field | What it means | Moroto example |
|---|---|---|
| **Year for rainfall / ETa / biomass** | Only used if a condition looks at rainfall, water use by plants (ETa) or biomass. | Not used here |
| **Suitable from score (%)** | The lowest score that counts as suitable. The score is the total weight of the conditions met. | 85: the three must-haves (75) and at least one of the other two |
| **Smallest site to list (km²)** | Smaller patches are left out of the list. | 0.1 |
| **Leave out open water** | Excludes lakes and wide rivers, which are flat and could pass by mistake. | Ticked |
| **Summarise by** | The units in the results table. | Any level |

![Map of the land suited to a new school](../assets/images/walkthrough/39-site-school.webp)

**Result:** 37 possible sites, 63.8 km² in total, about 2% of the district. The largest, 14 km², is in Tapac. The same search
with *Distance to health facilities* gives 38 sites for a health post, 94.5 km² in total.

!!! note "A shortlist, not a decision"
    Land ownership, water and the wishes of the community are not on these maps. Visit the sites before choosing one.

Method and data: [Site suitability](../analyses/planning.md#site-suitability).

Next: [Use the results](use-the-results.md).
