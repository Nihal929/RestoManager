

from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),

    # Menu
    path("menu/", views.menu_list, name="menu_list"),
    path("menu/add/", views.add_menu_item, name="add_menu_item"),
    path(
        "menu/edit/<int:item_id>/",
        views.edit_menu_item,
        name="edit_menu_item",
    ),
    path(
        "menu/delete/<int:item_id>/",
        views.delete_menu_item,
        name="delete_menu_item",
    ),

    # Categories
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.add_category, name="add_category"),
    path(
        "categories/<int:category_id>/edit/",
        views.edit_category,
        name="edit_category",
    ),
    path(
        "categories/<int:category_id>/delete/",
        views.delete_category,
        name="delete_category",
    ),

    # Orders
    path("orders/", views.order_list, name="order_list"),
    path("orders/create/", views.create_order, name="create_order"),
    path(
        "orders/<int:order_id>/receipt/",
        views.order_receipt,
        name="order_receipt",
    ),
    path(
        "orders/<int:order_id>/update-status/",
        views.update_order_status,
        name="update_order_status",
    ),
    path(
        "orders/<int:order_id>/edit/",
        views.edit_order,
        name="edit_order",
    ),
    path(
        "orders/<int:order_id>/payment/",
        views.update_payment_method,
        name="update_payment_method",
    ),

    # Earnings
    path("earnings/", views.earnings, name="earnings"),

    # Tables
    path("tables/", views.table_list, name="table_list"),
    path("tables/add/", views.add_table, name="add_table"),
    path(
        "tables/<int:table_id>/edit/",
        views.edit_table,
        name="edit_table",
    ),
    path(
        "tables/<int:table_id>/toggle-availability/",
        views.toggle_table_availability,
        name="toggle_table_availability",
    ),

    # Table Reservations
    path(
        "reservations/",
        views.reservation_list,
        name="reservation_list",
    ),
    path(
        "reservations/create/",
        views.create_reservation,
        name="create_reservation",
    ),
    path(
        "reservations/<int:reservation_id>/update-status/",
        views.update_reservation_status,
        name="update_reservation_status",
    ),
]



