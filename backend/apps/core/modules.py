"""
Single source of truth for GEIDA's sections. The navbar, the home page and the
placeholder pages all read from here, so a module is added in one place.
"""

PRIMARY = [
    # Order follows the development plan: the IsDB project cycle is the spine, so
    # Projects comes first (its Results tab is where evidence meets the Results Framework);
    # Analytics is the full GIS toolbox. The Data Catalog (/geoportal) is hidden: its layers are in each
    # project's Analyses tab. To show it again, add back the "geoportal" entry kept in HIDDEN below.
    {
        "slug": "projects",
        "name": "Projects",
        "icon": "folder-kanban",
        "summary": "One space per IsDB project: area of influence, Results Framework with CRIs, analyses by phase and evidence.",
        "features": [
            "Onboard a project: wizard, bulk import or submission form",
            "Area of influence and Results Framework with CRI codes",
            "Curated analyses by phase: preparation, implementation, completion",
            "Evidence records reviewed before they reach an indicator",
        ],
    },
    {
        "slug": "analytics",
        "name": "Analytics",
        # Add "roles": ["analyst"] to show it only to staff, reviewers and the "GEIDA analysts" group.
        "icon": "scan-search",
        "summary": "The full GIS toolbox for analysts and trainers: layers, styling, processing and models.",
        "features": [
            "Full GeoLibre workspace with processing tools",
            "Build and test analysis chains",
            "Promote a proven chain to a curated module",
            "For analysts and trainers",
        ],
    },
]

KNOWLEDGE_HUB = [
    {
        "slug": "training",
        "name": "Training and certification",
        "icon": "graduation-cap",
        "summary": "Foundation and Advanced GEIDA certification for IsDB staff and Regional Hubs.",
        "url": "https://geida-lms.terrawatch.net/",  # GEIDA LMS (external site)
        "features": [],
    },
    {
        "slug": "case-studies",
        "name": "Case studies",
        "icon": "book-open",
        "summary": "How Earth observation has supported real development projects.",
        "features": [],
    },
    {
        "slug": "user-guide",
        "name": "User guide",
        "icon": "life-buoy",
        "summary": "Step-by-step help for each part of GEIDA.",
        "features": [],
    },
]

# Sections hidden from the navbar, home page and module pages (code kept).
HIDDEN = [
    {
        "slug": "geoportal",
        "name": "Data Catalog",
        "icon": "map",
        "summary": "Browse raster and vector layers for every member country, compare dates and download clipped data.",
        "features": [
            "Layer catalogue by country, theme and date",
            "Time slider and side-by-side date comparison",
            "Draw or upload a project boundary",
            "Download data clipped to your area",
        ],
    },
]

ALL = {m["slug"]: m for m in PRIMARY + KNOWLEDGE_HUB}

# The IsDB project cycle, generalized for every sector. Images live in
# frontend/public/img/cycle/<key>.jpg (see docs/home-images.md for the prompts).
# "phase" is the GEIDA project workspace the stage uses.
PROJECT_CYCLE = [
    {
        "key": "pcn",
        "stage": "Identification",
        "instrument": "PCN",
        "question": "Where should we invest?",
        "phase": "Preparation",
        "image": "/img/cycle/pcn.jpg",
        "alt": "Aerial view over a semi-arid river valley with villages and farmland",
        "outputs": [
            "Identification and screening of potential project locations",
            "Assessment of geographic context and development needs",
            "Analysis of climate, environmental and hazard exposure",
            "Assessment of accessibility to infrastructure and essential services",
        ],
        "value": "Supports informed project identification, prioritisation and concept development.",
    },
    {
        "key": "pprr",
        "stage": "Preparation",
        "instrument": "PPRR",
        "question": "What are the baseline conditions?",
        "phase": "Preparation",
        "image": "/img/cycle/pprr.jpg",
        "alt": "Field team with a tablet talking with community members at the edge of a village",
        "outputs": [
            "Establishment of spatial and socioeconomic baselines",
            "Delineation of the potential project area of influence",
            "Assessment of environmental and climate conditions",
            "Identification of data gaps and preparation requirements",
        ],
        "value": "Strengthens project feasibility assessments and evidence-based investment planning.",
    },
    {
        "key": "pad",
        "stage": "Appraisal and Design",
        "instrument": "PAD",
        "question": "How can we design a better project?",
        "phase": "Preparation",
        "image": "/img/cycle/pad.jpg",
        "alt": "Planning team around a table with a large satellite map of the project area",
        "outputs": [
            "Refinement of project boundaries and areas of influence",
            "Support for Results Framework and Core Result Indicator (CRI) definition",
            "Environmental, social and climate risk screening",
            "Establishment of measurable baseline conditions",
        ],
        "value": "Enables informed project design, risk management and measurable development objectives.",
    },
    {
        "key": "piasr",
        "stage": "Implementation",
        "instrument": "PIASR",
        "question": "Is the project progressing as planned?",
        "phase": "Implementation",
        "image": "/img/cycle/piasr.jpg",
        "alt": "Aerial view of construction works in progress with machinery and workers",
        "outputs": [
            "Monitoring of observable physical progress using satellite imagery",
            "Detection of changes and potential implementation risks",
            "Support for indicator monitoring with geospatial evidence",
            "Prioritisation of supervision missions and field verification",
        ],
        "value": "Supports proactive supervision, timely corrective action and evidence-based progress reporting.",
    },
    {
        "key": "pcr",
        "stage": "Completion",
        "instrument": "PCR",
        "question": "What has the project delivered?",
        "phase": "Completion",
        "image": "/img/cycle/pcr.jpg",
        "alt": "Completed infrastructure in use: green irrigated fields along a new canal",
        "outputs": [
            "Comparison of baseline and completion conditions",
            "Support for verification of physical project outputs",
            "Assessment of measurable changes against the Results Framework",
            "Geospatial evidence for completion reporting",
        ],
        "value": "Strengthens verification, accountability and the documentation of project results.",
    },
    {
        "key": "pper",
        "stage": "Post-Evaluation",
        "instrument": "PPER",
        "question": "Are the development benefits sustained?",
        "phase": "Completion",
        "image": "/img/cycle/pper.jpg",
        "alt": "Thriving farmland and a busy village years after the project ended",
        "outputs": [
            "Assessment of long-term changes within project areas",
            "Comparison of trends with relevant reference areas",
            "Examination of the sustainability of observable outcomes",
            "Documentation of lessons to inform future investments",
        ],
        "value": "Supports evaluation of development outcomes, sustainability and institutional learning.",
    },
]



# What GEIDA is built on, shown on the home page (general: no project names, counts or countries).
COMPONENTS = [
    {
        "key": "A",
        "name": "Technology",
        "title": "Geospatial platform and intelligence",
        "image": "/img/comp-technology.jpg",
        "text": "An integrated platform providing access to satellite imagery, geospatial datasets, analytical "
                "tools and sector-specific applications.",
        "items": ["Geospatial data catalog", "Earth Observation analytics", "Interactive maps and visualisation",
                  "Evidence-based reporting"],
    },
    {
        "key": "B",
        "name": "Operations",
        "title": "Project lifecycle integration",
        "image": "/img/comp-action.jpg",
        "text": "Embedding geospatial evidence into project identification, preparation, appraisal, supervision "
                "and evaluation.",
        "items": ["Project-level spatial analysis", "Sector-specific applications", "Results Framework monitoring",
                  "Field validation and verification"],
    },
    {
        "key": "C",
        "name": "Capacity Development",
        "title": "Building institutional capabilities",
        "image": "/img/comp-people.jpg",
        "text": "Strengthening the ability of IsDB staff and partners to apply geospatial intelligence effectively "
                "in their daily operations.",
        "items": ["Training and certification", "Regional Hub engagement", "Knowledge exchange",
                  "Operational guidance"],
    },
]
