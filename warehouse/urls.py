from django.urls import path, include

from .views import WarehouseMapView

urlpatterns = [
    path("map/", WarehouseMapView.as_view(), name="warehouse-map"),
]