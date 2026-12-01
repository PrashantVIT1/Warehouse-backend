from rest_framework import serializers


class PalletLoadSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=100)
    barcode = serializers.CharField(max_length=100)
    product_name = serializers.CharField(max_length=255)
    quantity = serializers.IntegerField(min_value=1)
    location_code = serializers.CharField(max_length=2)

class PalletUnloadSerializer(serializers.Serializer):
    location_code = serializers.CharField(max_length=2)