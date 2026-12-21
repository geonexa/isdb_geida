from django.urls import path

from apps.geoportal import project_rs

from . import importer, map_layouts, project_layers, views

urlpatterns = [
    path("", views.project_list),
    path("meta/", views.meta),
    path("cri/", views.cri_search),
    path("area/preview/", views.area_preview),
    path("import/template/", importer.template),
    path("import/preview/", importer.preview),
    path("import/commit/", importer.commit),
    path("map-templates/", map_layouts.map_templates),
    path("<str:code>/", views.project_detail_view),
    path("<str:code>/area/", views.project_area),
    path("<str:code>/indicators/", views.project_indicators),
    path("<str:code>/documents/", views.project_documents),
    path("<str:code>/map-layout/", map_layouts.map_layout),
    path("<str:code>/layers/", project_layers.project_layers),
    path("<str:code>/layers/area/", project_layers.project_area_geojson),
    path("<str:code>/layers/location/", project_layers.project_location_geojson),
    path("<str:code>/layers/<str:layer_id>/raster/", project_layers.project_layer_raster),
    path("<str:code>/satellite/", project_rs.satellite_list),
    path("<str:code>/satellite/<slug:layer_id>/tiles/", project_rs.satellite_tiles),
    path("<str:code>/satellite/<slug:layer_id>/xyz/<int:z>/<int:x>/<int:y>.png", project_rs.satellite_xyz),
    path("<str:code>/satellite/<slug:layer_id>/download/", project_rs.satellite_download),
    path("<str:code>/<str:action>/", views.project_action),
]
