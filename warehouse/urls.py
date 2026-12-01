from django.urls import path, include

from .views import (
    WarehouseMapView,
    PalletDetailsView,
    ShuttleStatusView,
    DashboardStatsView,
    OccupancyHistoryView,
    PalletLoadView,
    PalletUnloadView,
)

urlpatterns = [
    path("map/", WarehouseMapView.as_view(), name="warehouse-map"),
    path(
        "pallets/<int:pallet_id>/",
        PalletDetailsView.as_view(),
        name="pallet-details",
    ),
    path(
        "shuttle-status/",
        ShuttleStatusView.as_view(),
        name="shuttle-status",
    ),
    path(
        "dashboard-stats/",
        DashboardStatsView.as_view(),
        name="dashboard-stats",
    ),
    path(
        "occupancy-history/",
        OccupancyHistoryView.as_view(),
        name="occupancy-history",
    ),
    path(
        "pallets/load/",
        PalletLoadView.as_view(),
        name="pallet-load",
    ),
    path(
        "pallets/unload/",
        PalletUnloadView.as_view(),
        name="pallet-unload",
    ),
]