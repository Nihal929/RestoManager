from django.contrib import admin
from .models import (
    Category,
    MenuItem,
    DiningTable,
    Order,
    OrderItem,
    TableReservation,
)


admin.site.register(Category)
admin.site.register(MenuItem)
admin.site.register(DiningTable)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(TableReservation)