from django.db import models

class Products(models.Model):
    full_name = models.CharField(max_length=255, null=True)
    color = models.CharField(max_length=100, null=True)
    storage_capacity = models.CharField(max_length=100, null=True)
    seller = models.CharField(max_length=255, null=True)
    product_code = models.CharField(max_length=100, unique=True, null=True)

    price_regular = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    price_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    photos = models.JSONField(default=list, null=True, blank=True) 
    series = models.CharField(max_length=255, null=True, blank=True)

    display_diagonal = models.CharField(max_length=50, null=True, blank=True)
    display_resolution = models.CharField(max_length=50, null=True, blank=True)

    review_count = models.IntegerField(default=0, null=True)

    specifications = models.JSONField(default=dict, null=True, blank=True)

    link = models.URLField(null=True, unique=True)

    def __str__(self):
        if self.full_name != None:
            return self.full_name

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
