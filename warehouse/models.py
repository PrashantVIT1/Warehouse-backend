
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class WarehouseLocation(models.Model):
    COLUMN_CHOICES = [
        ("A", "A"),
        ("B", "B"),
        ("C", "C"),
        ("D", "D"),
        ("E", "E"),
    ]

    code = models.CharField(max_length=2, unique=True)
    row = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    column = models.CharField(max_length=1, choices=COLUMN_CHOICES)
    is_transfer_point = models.BooleanField(default=False)

    class Meta:
        ordering = ["row", "column"]

    def __str__(self):
        return self.code


class Pallet(models.Model):
    class Status(models.TextChoices):
        IN_STOCK = "IN_STOCK", "In stock"
        UNLOADED = "UNLOADED", "Unloaded"

    pallet_number = models.CharField(max_length=100, unique=True)
    barcode = models.CharField(max_length=100, unique=True)
    product_name = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    # One storage location can hold only one pallet.
    # A pallet can have no location after it has been unloaded.
    location = models.OneToOneField(
        WarehouseLocation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="pallet",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.IN_STOCK,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    loaded_at = models.DateTimeField(null=True, blank=True)
    unloaded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["pallet_number"]

    def __str__(self):
        return f"{self.pallet_number} - {self.product_name}"


class Shuttle(models.Model):
    class Status(models.TextChoices):
        IDLE = "IDLE", "Idle"
        LOADING = "LOADING", "Loading"
        UNLOADING = "UNLOADING", "Unloading"
        MOVING = "MOVING", "Moving"

    identifier = models.CharField(max_length=50, unique=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.IDLE,
    )
    battery_percentage = models.PositiveSmallIntegerField(
        default=100,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.identifier


class OccupancySnapshot(models.Model):
    """
    Daily warehouse occupancy history.

    Each record represents occupancy at the time the snapshot
    was captured, not a continuously calculated historical value.
    """

    date = models.DateField(unique=True)
    occupied_locations = models.PositiveSmallIntegerField()
    free_locations = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return f"{self.date}: {self.occupied_locations} occupied"


class WarehouseOperation(models.Model):
    class OperationType(models.TextChoices):
        LOAD = "LOAD", "Load"
        UNLOAD = "UNLOAD", "Unload"

    operation_type = models.CharField(
        max_length=10,
        choices=OperationType.choices,
    )
    pallet = models.ForeignKey(
        Pallet,
        on_delete=models.PROTECT,
        related_name="operations",
    )
    location = models.ForeignKey(
        WarehouseLocation,
        on_delete=models.PROTECT,
        related_name="operations",
    )
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="warehouse_operations",
    )
    performed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-performed_at"]

    def __str__(self):
        return (
            f"{self.operation_type} - {self.pallet.pallet_number} "
            f"at {self.location.code}"
        )
