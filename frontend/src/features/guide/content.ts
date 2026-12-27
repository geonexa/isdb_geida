/**
 * Text of the user guide (/guide). It is for people who use GEIDA, not for developers: say what to do and what they will see,
 * in short sentences, with the names of the buttons as they are on screen. How GEIDA is built belongs in docs/.
 * In texts: **bold** for buttons and names on screen, [text](/address) for links.
 */
export type Block =
  | { p: string }
  | { steps: string[] }
  | { list: string[] }
  | { shot: string; alt: string; keys?: string[]; cap?: string }     // keys: what each numbered marker is, in order (shots.ts)
  | { note: string }
  | { warn: string }
  | { head: string[]; rows: string[][] };

export type Section = { id: string; title: string; blocks: Block[] };
export type Topic = { slug: string; title: string; icon: string; summary: string; sections: Section[] };

export const UPDATED = "22 December 2026";

export const TOPICS: Topic[] = [
  {
    slug: "getting-started",
    title: "Getting started",
    icon: "rocket",
    summary: "What GEIDA does, how to create your account and where to begin.",
    sections: [
      {
        id: "what-is-geida", title: "What GEIDA does for you",
        blocks: [
          { p: "GEIDA helps you understand the area of an IsDB project using maps and satellite data. You tell it where the project is, choose a question, and it gives you a map, key figures and a short summary." },
          { p: "You don't need mapping skills. Most work follows the same four steps:" },
          { steps: [
            "**Create a project** and mark its area on the map.",
            "**Run analyses**, for example land cover, rainfall or access to schools.",
            "**Read the results** on the map and in the panel beside it.",
            "**Make a report** to download as a PDF or share as a web page.",
          ] },
        ],
      },
      {
        id: "create-account", title: "Create your account",
        blocks: [
          { steps: [
            "Open [Create account](/accounts/register) from the round button at the top right.",
            "Enter your name, your work email and a password of at least 8 characters.",
            "Tick the box to agree, then select **Create account**.",
            "Open the email from GEIDA and type the 6-digit code on the next screen.",
          ] },
          { shot: "register", alt: "The Create your account page with name, work email and password" },
          { note: "No email after a few minutes? Look in your spam folder, or ask for a new code on the same screen." },
          { p: "Only people from approved organisations can register. If your email is not accepted, contact the GEIDA team. When they add you, you will get an email with a link to choose your password. The link works once, for 24 hours. If it has expired, use **Forgot password?** on the sign-in page." },
        ],
      },
      {
        id: "sign-in", title: "Sign in, or reset your password",
        blocks: [
          { p: "Go to [Sign in](/accounts/sign-in) and enter your email and password. Tick **Keep me signed in** only on your own computer." },
          { p: "Forgot your password? Select **Forgot password?**, enter your email, and follow the link we send you. The link works once, for 24 hours." },
        ],
      },
      {
        id: "roles", title: "What you can do",
        blocks: [
          { p: "Everyone with an account can create projects and analyse them. Some people have extra rights, given by a GEIDA administrator." },
          { head: ["You are", "You can"], rows: [
            ["**A user**", "Create projects, run analyses and make reports on your own projects, and view the projects others have shared."],
            ["**A reviewer**", "Do all of that on every project, check submitted projects, and publish them or send them back."],
            ["**An administrator**", "Do everything a reviewer can, and manage people's accounts."],
          ] },
        ],
      },
    ],
  },
  {
    slug: "create-a-project",
    title: "Create a project",
    icon: "folder-plus",
    summary: "Add a project step by step, mark its area and submit it, or import many at once.",
    sections: [
      {
        id: "projects-page", title: "The Projects page",
        blocks: [
          { p: "[Projects](/projects) lists every project you can open." },
          { shot: "projects", alt: "The Projects page: the list on the left and the map on the right", keys: [
            "**New project**: add one project, step by step.",
            "**Import**: add several projects from an Excel file.",
            "**All projects** or only **My projects**.",
            "Search, or filter by country, sector, stage and status.",
            "Select a row to open the project. Select a column heading to sort the list; select it again to reverse the order.",
            "The same projects on the map. Select a point to open one.",
          ] },
        ],
      },
      {
        id: "identity", title: "Step 1: Identity",
        blocks: [
          { p: "Select **New project** and fill in the basic information." },
          { shot: "new-identity", alt: "The first step of a new project, with code, title, country, sector and stage", keys: [
            "The five steps. You can go back to any of them later.",
            "The project code, as in IsDB documents. Each code is used once.",
            "The stage of the project. It decides which analyses are shown first.",
          ] },
          { p: "Select **Create draft and continue**. Your project is now saved as a draft that only you and the reviewers can see." },
        ],
      },
      {
        id: "area", title: "Step 2: Area",
        blocks: [
          { p: "The area is the most important step: every map and analysis uses it. Choose the way that suits you best." },
          { head: ["Option", "Use it when"], rows: [
            ["**Upload**", "You have a boundary file (GeoJSON, KML or KMZ, GeoPackage, or a zipped shapefile, up to 50 MB)."],
            ["**Draw**", "You know the place and want to draw it on the map."],
            ["**Admin units**", "The project covers whole provinces, districts or sub-districts."],
            ["**Point + buffer**", "You have one location, such as a school or a dam, and want a circle around it."],
            ["**Whole country**", "The project is nationwide."],
          ] },
          { shot: "new-area", alt: "Choosing a district as the project area, shown on the map", keys: [
            "Choose how to set the area.",
            "**Check area** shows the area on the map and its size.",
            "**Use this area** saves it.",
          ] },
          { warn: "Checking is not saving. Select **Use this area** to keep it." },
          { p: "To draw an area, choose **Draw** and use the small toolbar on the map: polygon, rectangle or circle. Select the map to add points, and **Done** when you finish. You can draw more than one shape." },
          { shot: "new-area-draw", alt: "The drawing toolbar on the map" },
          { note: "Keep the area close to the real project. Very large areas take longer and hide local detail." },
        ],
      },
      {
        id: "themes-results", title: "Steps 3 and 4: Themes and Results",
        blocks: [
          { p: "**Themes**: choose the topics of the project, such as agriculture or water, and list its main components." },
          { p: "**Results**: add the indicators of your Results Framework. This step is optional, but it lets GEIDA suggest analyses that fit your indicators." },
          { shot: "new-results", alt: "The Results Framework step with two indicators", keys: [
            "The level: impact, outcome or output.",
            "Link the indicator to an IsDB Core Result Indicator (CRI). Search by number or words.",
            "The baseline and target, with their years.",
            "Which indicators GEIDA can help you measure, estimate or check.",
          ] },
        ],
      },
      {
        id: "submit", title: "Step 5: Documents, then submit",
        blocks: [
          { shot: "new-submit", alt: "The last step: documents, summary, who can see the project, and submit", keys: [
            "Add links to project documents, for example on SharePoint.",
            "Check the summary. **Edit** takes you back to a step.",
            "Choose who can see the project once it is published.",
            "**Submit for review** when it is ready, or **Save as draft** to finish later.",
          ] },
          { p: "To submit, a project needs a code, title, country, sector, stage and area. After that, a reviewer checks it: see [Review and publish](/guide/review-and-publish)." },
          { note: "You can run analyses at any time: while the project is a draft, under review or published." },
        ],
      },
      {
        id: "import", title: "Import many projects from Excel",
        blocks: [
          { shot: "import", alt: "The Import projects page", keys: [
            "Choose **GEIDA template**, or **Submission form export** if you have the Excel file from the Project Data Submission Form.",
            "Download the template and fill in one project per row.",
            "Add your Excel file and, if you have them, a .zip of boundary files named by project code, such as UGA1072.kml.",
            "**Check file** shows what will be added and any problems.",
          ] },
          { steps: [
            "Give each project a location: type latitude and longitude in the Excel file, or add a boundary file. You can also do this later.",
            "Select **Check file**. Each row shows **New**, **Update** or **Error**. Nothing is saved yet.",
            "Untick the rows you don't want, then select **Import**.",
          ] },
          { p: "Imported projects start as drafts. Open each one to check it and submit it." },
          { warn: "A row with a code that already exists updates that project. It does not create a second one." },
        ],
      },
    ],
  },
  {
    slug: "project-page",
    title: "Find your way around a project",
    icon: "map",
    summary: "The tabs, the map, the layers, and how to save a map as a picture or PDF.",
    sections: [
      {
        id: "overview", title: "The project page",
        blocks: [
          { shot: "workspace", alt: "A project page with tabs on the left, information in the middle and the map on the right", keys: [
            "The tabs of the project.",
            "The **⋮** menu: edit, submit, and who can see the project.",
            "Key facts about the project. Select one to open its tab.",
            "**Layers**: everything shown on the map.",
            "Map buttons: zoom, full screen, search for a place, and export.",
            "**Basemap**: change the background, for example to satellite images.",
          ] },
        ],
      },
      {
        id: "tabs", title: "What each tab is for",
        blocks: [
          { head: ["Tab", "What you find there"], rows: [
            ["**Overview**", "The main facts about the project."],
            ["**Results**", "The project's indicators, with values from GEIDA beside the baseline and target."],
            ["**Analyses**", "Questions GEIDA can answer about the area. See [Run an analysis](/guide/run-an-analysis)."],
            ["**Toolbox**", "Map tools for your own steps, such as cutting or joining layers. See [Toolbox](/guide/toolbox)."],
            ["**Evidence**", "Values found by analyses, waiting for you to accept or reject."],
            ["**Reports**", "PDF and web reports. See [Reports](/guide/reports)."],
            ["**Documents**", "Links to the project's documents."],
            ["**Activity**", "Who did what, and when."],
          ] },
        ],
      },
      {
        id: "layers", title: "Change what the map shows",
        blocks: [
          { p: "Open **Layers** at the top left of the map." },
          { list: [
            "Tick or untick a layer to show or hide it.",
            "Select the small palette button beside a layer to make it more see-through. Some layers also let you change their colours.",
            "The colours under a layer's name explain what you see on the map.",
          ] },
          { shot: "layers", alt: "The Layers list open, with the opacity setting and the legend" },
          { note: "Select something on the map, such as a road or a school, to see its details." },
        ],
      },
      {
        id: "export-map", title: "Save or print a map",
        blocks: [
          { steps: [
            "Show the layers you want on the map, and zoom to the right place.",
            "Select the printer button on the right of the map.",
            "Choose a template on the left. Select any item on the page to move it, resize it or change it.",
            "Choose **PDF** or **PNG** at the bottom right.",
          ] },
          { shot: "map-export", alt: "The map layout window with templates, the page and the download buttons" },
          { note: "Double-click the map on the page to move or zoom inside it. You can save your layout as a template and use it again." },
        ],
      },
      {
        id: "share-view", title: "Send someone the same view",
        blocks: [
          { p: "Copy the address from your browser and send it. It remembers the open tab, the result and the position of the map. The other person needs a GEIDA account and permission to see the project." },
          { p: "To share with someone who has no account, make a [report](/guide/reports) and create a share link." },
        ],
      },
    ],
  },
  {
    slug: "run-an-analysis",
    title: "Run an analysis",
    icon: "flask",
    summary: "Choose a question, start the analysis, and read the map, figures and tables.",
    sections: [
      {
        id: "choose", title: "Find the analysis you need",
        blocks: [
          { p: "Open your project and go to the **Analyses** tab. Each analysis answers one question, written under its name." },
          { shot: "analyses", alt: "The Analyses tab with phases, search and categories", keys: [
            "Choose the phase of your project. Each phase has its own list.",
            "Search by word, for example rainfall or schools.",
            "Or open a category. The number shows how many analyses it has.",
            "**Run** opens the settings of the analysis.",
          ] },
          { p: "Not sure which one? See [Choose the right analysis](/guide/choose-an-analysis)." },
        ],
      },
      {
        id: "run", title: "Start it",
        blocks: [
          { steps: [
            "Select **Run** beside the analysis.",
            "Check the settings, such as the years. They are already filled in, so you can often leave them as they are.",
            "Select **Start**.",
          ] },
          { shot: "run-form", alt: "The settings of the Land cover change analysis, with the Start button" },
          { p: "Most analyses finish in a few seconds to a few minutes. You can leave the page: the analysis keeps going, and you will find it under **Runs in this phase**." },
          { list: [
            "**Summarise by** gives separate figures for each district or sub-district.",
            "Some analyses need a point, a line or a layer. Select the map to place a point, or draw with the toolbar on the map.",
          ] },
          { note: "No **Run** button? Only the project's owner and reviewers can run analyses. Everyone else who can open the project sees the results." },
        ],
      },
      {
        id: "read", title: "Read the result",
        blocks: [
          { shot: "result", alt: "The result of Land cover composition: figures, summary and map", keys: [
            "Go back to the list of analyses.",
            "The key figures.",
            "The result in one or two sentences.",
            "The result on the map, with the meaning of its colours.",
          ] },
          { p: "Scroll down for more:" },
          { list: [
            "**Tables**: select one to open it under the map. **CSV** saves it for Excel.",
            "**Downloads**: map files to use in other mapping software.",
            "**Show data sources**: where the data comes from. Use it when you quote a figure.",
          ] },
          { shot: "result-tables", alt: "Tables, downloads and data sources under a result" },
          { p: "Results over time also have a chart. Move the pointer over the line to read each value." },
          { shot: "result-chart", alt: "A chart of water use by month, with the value of one month" },
          { warn: "GEIDA uses worldwide data. It is good for screening and comparing places, but it does not replace a field visit or official statistics." },
        ],
      },
      {
        id: "satellite", title: "Watch the area change over time",
        blocks: [
          { p: "**Satellite image animation**, in **Monitoring and impact**, plays satellite pictures of your area from different dates." },
          { shot: "satellite", alt: "The satellite image animation playing on the map", keys: [
            "Choose the first and last date.",
            "**Play**, or use the arrows to go one picture at a time.",
            "The date of the picture on the map.",
          ] },
          { note: "The date is when the picture was added to the collection. The photo itself may be older." },
        ],
      },
      {
        id: "evidence", title: "Use a result for your indicators",
        blocks: [
          { p: "Some analyses suggest a value for an indicator of your project. It appears in the **Evidence** tab. Nothing is added to your indicators until someone accepts it." },
          { shot: "evidence", alt: "The Evidence tab with one value to accept or reject and one accepted" },
          { steps: [
            "Open **Evidence** and read the value and what it is for.",
            "Select **View result** to see the map, figures and tables behind it.",
            "Select **Accept** or **Reject**. On a submitted or published project, a reviewer does this.",
          ] },
          { p: "An accepted value appears in the **Results** tab, in the **GEIDA** column. Your baseline and target do not change. Changed your mind? Select **Change decision** to accept or reject it again." },
          { shot: "results-tab", alt: "The Results tab: baseline, target and the value from GEIDA" },
        ],
      },
      {
        id: "delete-run", title: "Run again or delete",
        blocks: [
          { p: "You can run the same analysis as often as you like with other settings. Each run is kept with its own number." },
          { p: "To delete a run, open it and select the bin button. To delete several, choose **Select** beside **Runs in this phase**. You can delete the runs you started, except those with accepted evidence: select **Change decision** on that evidence first. A deleted run can't be brought back." },
        ],
      },
    ],
  },
  {
    slug: "choose-an-analysis",
    title: "Choose the right analysis",
    icon: "compass",
    summary: "Which analyses answer which questions, at each stage of a project.",
    sections: [
      {
        id: "by-stage", title: "Start from your project stage",
        blocks: [
          { head: ["You are working on", "Choose the phase", "Good first analyses"], rows: [
            ["A concept or preparation (PCN, PPRR, PAD)", "**Preparation**", "Area profile, Population and density, Land cover composition, Slope, Flood hazard"],
            ["A running project (PIASR)", "**Implementation**", "Satellite image animation, Land cover change, Vegetation indices, Precipitation"],
            ["A finished project (PCR, PPER)", "**Completion**", "Land cover change, Population change, Access to services, Biomass production"],
          ] },
          { note: "If your project has indicators linked to CRIs, look first at **Recommended for this project** at the top of the list." },
        ],
      },
      {
        id: "by-question", title: "Or start from your question",
        blocks: [
          { head: ["Your question", "Analysis"], rows: [
            ["What is in the project area?", "**Area profile**"],
            ["How many people live there?", "**Population and density**"],
            ["Is the population growing?", "**Population change**"],
            ["How many people can reach a school, clinic or water point?", "**Access to services**"],
            ["How far is the nearest city or hospital?", "**Travel time to cities and health care**"],
            ["Is the land steep?", "**Slope and slope classes**"],
            ["Is the soil suitable for farming?", "**Soil properties**"],
            ["How much does it rain, and when?", "**Precipitation**"],
            ["Which rivers and lakes are near?", "**Rivers and water bodies**"],
            ["Which land drains to my dam or bridge site?", "**Catchment from a point**"],
            ["Do crops have enough water?", "**ET deficit and water stress**"],
            ["How much of the area is farmland or forest?", "**Land cover composition**"],
            ["What has changed between two years?", "**Land cover change**"],
            ["Is this season better or worse than normal?", "**Seasonal profile and anomaly**"],
            ["Could the site flood?", "**Flood hazard**"],
            ["Is there a risk of earthquakes?", "**Earthquake hazard**"],
            ["Which roads, schools and health facilities are there?", "**Road network**, **Schools in the area**, **Health facilities in the area**"],
            ["How far is the power grid?", "**Power grid and power plants**"],
            ["Where is the best place for the project?", "**Site suitability**"],
          ] },
        ],
      },
      {
        id: "suitability", title: "Find the best site",
        blocks: [
          { p: "**Site suitability** looks for land that meets your own conditions, for example gentle slope, near a road and outside the forest. You will find it in **Site selection and planning**." },
          { shot: "suitability", alt: "The conditions of Site suitability: slope and elevation with weights" },
          { steps: [
            "Look at the conditions already there. Remove those you don't need with **×**.",
            "Set the limits. For example, slope from nothing to 10 degrees.",
            "Give each condition a weight. A higher weight counts more.",
            "Tick **Must-have** if land that fails the condition should be left out completely.",
            "Use **Add condition** for more, then **Start**.",
          ] },
          { p: "The map shows a score for every place. 100% means all your conditions are met. The table lists the suitable sites, with their size." },
        ],
      },
      {
        id: "planned", title: "Analyses marked Planned",
        blocks: [
          { p: "Analyses with the label **Planned** are not ready yet. They are listed so you know what is coming." },
        ],
      },
    ],
  },
  {
    slug: "toolbox",
    title: "Toolbox",
    icon: "wrench",
    summary: "Map tools for your own steps: buffers, clips, statistics and more.",
    sections: [
      {
        id: "when", title: "When to use it",
        blocks: [
          { p: "Analyses answer a ready-made question. The Toolbox is for people who want to do a step themselves, for example draw a 500 m band around roads, or cut a layer to the project area. If you have never used mapping software, start with [analyses](/guide/run-an-analysis)." },
          { shot: "toolbox", alt: "The Toolbox tab with its categories of tools", keys: [
            "**Tools** to choose from, the **Results** you made, and your own **Files**.",
            "Search by name, such as buffer or clip.",
          ] },
        ],
      },
      {
        id: "use", title: "Use a tool",
        blocks: [
          { steps: [
            "Open the **Toolbox** tab and find a tool.",
            "Choose the layer to work on. You can use the project area, map data such as roads and schools, results of your analyses, or your own files.",
            "Fill in the values. Distances are in metres.",
            "Give the result a name you will recognise and run the tool.",
          ] },
          { shot: "tool-form", alt: "The Buffer tool with a layer and a distance" },
          { p: "The result appears under **Results**. From there you can show it on the map, download it, rename it or delete it. You can also use it in the next tool." },
        ],
      },
      {
        id: "common", title: "Tools people use most",
        blocks: [
          { head: ["You want to", "Search for"], rows: [
            ["Draw a band around roads, rivers or points", "buffer"],
            ["Keep only what is inside an area", "clip"],
            ["Find where two layers overlap", "intersect"],
            ["Join neighbouring shapes into one", "dissolve"],
            ["Get the average or total of a map for each district", "zonal statistics"],
            ["Measure sizes and lengths", "area"],
          ] },
        ],
      },
      {
        id: "files", title: "Add your own files",
        blocks: [
          { p: "Under **Files**, select **Add a file**. You can add GeoJSON, GeoPackage, KML or KMZ, zipped shapefiles, GeoTIFF images and CSV tables, up to 200 MB each. They stay with the project, and anyone who can open the project can see the results made from them." },
        ],
      },
    ],
  },
  {
    slug: "analytics",
    title: "Analytics map",
    icon: "scan",
    summary: "A full mapping workspace to combine layers from your projects and your own files.",
    sections: [
      {
        id: "what", title: "What it is for",
        blocks: [
          { p: "[Analytics](/analytics) is an open map for people who know mapping software. Use it to put results from different analyses together, change their colours, and add your own data." },
          { head: ["Use", "When you want to"], rows: [
            ["**A project's Analyses tab**", "Get an answer about the project area, saved with the project."],
            ["**A project's Toolbox**", "Do one map step and keep the result with the project."],
            ["**Analytics**", "Explore freely, combine many layers and style them."],
          ] },
        ],
      },
      {
        id: "project-layers", title: "Add layers from a project",
        blocks: [
          { steps: [
            "Open **Analytics** and look at **Project layers** on the left.",
            "Choose your project.",
            "Select **Add** beside a layer. It appears on the map and in the list below.",
            "Use the buttons under the layer to zoom to it, change its style or remove it.",
          ] },
          { shot: "analytics", alt: "The Analytics page with project layers on the left and one of them on the map" },
          { p: "To add your own file, use **Add Data** in the menu at the top." },
        ],
      },
      {
        id: "saving", title: "Keep your work",
        blocks: [
          { warn: "What you do in Analytics is not saved to your GEIDA project. Use the **Project** menu at the top to save your work as a file, and open that file next time." },
        ],
      },
    ],
  },
  {
    slug: "reports",
    title: "Reports",
    icon: "file",
    summary: "Put your results in a PDF and a web page, and share them with a link.",
    sections: [
      {
        id: "make", title: "Make a report",
        blocks: [
          { p: "First run the analyses you want to include. Then open the **Reports** tab and select **New report**." },
          { steps: [
            "Give the report a title. Add a subtitle and a short summary in your own words.",
            "Under **Add analyses**, tick the results to include.",
            "Use the arrows to put them in order. Select a result to choose its maps and tables, and to add a note.",
            "Select **Preview** to see how it looks.",
            "Select **Generate PDF and web report**. It is usually ready within a minute.",
          ] },
          { shot: "report-editor", alt: "The report form with title, subtitle, summary and analyses" },
          { note: "A few well-chosen analyses with a short note each are easier to read than a long report with everything." },
        ],
      },
      {
        id: "versions", title: "PDF, web report and versions",
        blocks: [
          { head: ["", "Best for"], rows: [
            ["**PDF**", "Printing, email and official files. It holds the full text, maps, tables and data sources."],
            ["**Web report**", "Meetings and exploring. People can turn map layers on and off, and sort the tables."],
          ] },
          { shot: "web-report", alt: "A web report with layers, map and key figures" },
          { p: "Each time you generate, GEIDA keeps a new version. Older versions do not change, even if you change or delete an analysis later." },
        ],
      },
      {
        id: "share", title: "Share a report",
        blocks: [
          { steps: [
            "Open the report and scroll down to **Share**.",
            "Choose how long the link should work: 7, 30 or 90 days, or no end date.",
            "Select **Create share link**. The link is copied, ready to paste in an email.",
          ] },
          { shot: "report-share", alt: "The versions of a report and the button to create a share link" },
          { warn: "Anyone who has the link can open the report without signing in, even if the project is private. Select **Revoke** to stop the link." },
        ],
      },
    ],
  },
  {
    slug: "review-and-publish",
    title: "Review and publish",
    icon: "check",
    summary: "What happens after you submit a project, and how reviewers check it.",
    sections: [
      {
        id: "status", title: "The three states of a project",
        blocks: [
          { head: ["Status", "Who can see it", "What happens next"], rows: [
            ["**Draft**", "You and the reviewers", "Finish it, then submit it."],
            ["**Under review**", "You and the reviewers", "A reviewer publishes it or returns it. Until then you can't edit it, but you can still run analyses. The **i** beside the label explains this."],
            ["**Published**", "Everyone signed in to GEIDA, or only you and the reviewers if it is private", "Keep running analyses and making reports. To edit the project, ask a reviewer to return it to you."],
          ] },
        ],
      },
      {
        id: "returned", title: "If your project is returned",
        blocks: [
          { p: "The project becomes a draft again, with the reviewer's comment at the top of the **Overview** tab. Open the **⋮** menu, choose **Edit project**, make the changes and submit it again." },
          { p: "Need to change a published project? Ask a reviewer to return it to you, or to make the change." },
        ],
      },
      {
        id: "privacy", title: "Shared or private",
        blocks: [
          { p: "**Shared with GEIDA users**: once published, anyone signed in can view the project, its analyses and reports. They can't change anything." },
          { p: "**Private**: only you, the reviewers and the administrators can see it. Change this at any time in the **⋮** menu, with **Make private** or **Share with GEIDA users**." },
        ],
      },
      {
        id: "reviewers", title: "For reviewers",
        blocks: [
          { p: "On the Projects page, **Review queue** lists the projects waiting for you." },
          { shot: "review-queue", alt: "The review queue with one project waiting" },
          { steps: [
            "Open a project and check its details, its area on the map and its indicators.",
            "Open the **⋮** menu.",
            "Choose **Publish**, or **Return to owner** and write what needs changing.",
          ] },
          { shot: "review-menu", alt: "The project menu with Edit, Return to owner, Publish and Make private" },
        ],
      },
    ],
  },
  {
    slug: "help",
    title: "Problems and common words",
    icon: "help",
    summary: "Answers to common problems, and the words used in GEIDA explained.",
    sections: [
      {
        id: "problems", title: "Common problems",
        blocks: [
          { head: ["What you see", "What to do"], rows: [
            ["I can't find my project", "Check the filters above the list, and look in **My projects**. If someone else owns it, it may be a draft or private."],
            ["The Analyses tab says an area is needed", "The project has no area yet. Open **⋮**, then **Edit project**, and set it in the **Area** step."],
            ["There is no **Run** button", "Only the project's owner and reviewers can run analyses. If you are one of them and the label says the data is not available, that analysis can't run for this area."],
            ["An analysis failed", "Open it and read the message. Often a data provider is busy for a while: try again later. If it is about the area, try a smaller one."],
            ["An analysis takes very long", "Large areas and long periods take more time. You can leave the page and come back."],
            ["The result is empty or looks too low", "The map data may be incomplete there. Schools, roads and other places come from OpenStreetMap, which is made by volunteers and has gaps in some regions."],
            ["My boundary file is refused", "Read the message under the file. Check that it holds shapes and not only points, and that it is smaller than 50 MB."],
            ["The map stays grey", "Zoom out or refresh the page. If it stays grey, try another browser: a recent Chrome, Edge, Firefox or Safari."],
            ["I can't edit my project", "Projects under review or published are locked. Ask a reviewer to return it to you."],
          ] },
        ],
      },
      {
        id: "words", title: "Words used in GEIDA",
        blocks: [
          { head: ["Word", "Meaning"], rows: [
            ["**Area of influence**", "The place your project works in, marked on the map."],
            ["**Analysis**", "A ready-made question GEIDA answers for that area."],
            ["**Run**", "One time an analysis was carried out, with its settings and results."],
            ["**Layer**", "One set of information on the map, such as roads or land cover."],
            ["**Basemap**", "The background of the map."],
            ["**Buffer**", "A band of a chosen width around something on the map."],
            ["**Admin units**", "Provinces, districts and sub-districts."],
            ["**Results Framework**", "The project's indicators, with baselines and targets."],
            ["**CRI**", "Core Result Indicator: a standard IsDB indicator with a number, such as 3.2."],
            ["**Evidence**", "A value from an analysis, offered for one of your indicators."],
            ["**Evapotranspiration (ET)**", "The water that leaves the land into the air, from soil and plants. It shows how much water crops use."],
            ["**PCN, PPRR, PAD, PIASR, PCR, PPER**", "The IsDB documents for each project stage, from concept to post-evaluation."],
          ] },
        ],
      },
      {
        id: "contact", title: "Still need help?",
        blocks: [
          { p: "Contact the GEIDA team." },
          { p: "Want to learn more? See the courses under **Knowledge Hub > Training and certification**." },
        ],
      },
    ],
  },
];
