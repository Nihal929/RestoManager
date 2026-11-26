
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Count, F, ProtectedError, Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_time

from .models import (
    Category,
    MenuItem,
    Order,
    OrderItem,
    DiningTable,
    TableReservation,
)


# HOME DASHBOARD

def home(request):
    context = {
        "total_menu_items": MenuItem.objects.count(),
        "total_orders": Order.objects.count(),
        "total_tables": DiningTable.objects.count(),
        "available_tables": DiningTable.objects.filter(
            is_available=True
        ).count(),
        "active_orders": Order.objects.exclude(
            status__in=["completed", "cancelled"]
        ).count(),
        "pending_orders": Order.objects.filter(
            status="pending"
        ).count(),
        "completed_orders": Order.objects.filter(
            status="completed"
        ).count(),
        "recent_orders": Order.objects.select_related(
            "table"
        ).prefetch_related(
            "items__menu_item"
        ).order_by("-created_at")[:5],
        "total_categories": Category.objects.count(),
        "total_reservations": TableReservation.objects.count(),
        "upcoming_reservations": TableReservation.objects.filter(
            reservation_date__gte=timezone.localdate(),
            status__in=["booked", "confirmed"],
        ).count(),
    }

    return render(request, "restaurant/home.html", context)


# MENU MANAGEMENT

def menu_list(request):
    categories = Category.objects.all().order_by("name")
    menu_items = MenuItem.objects.select_related(
        "category"
    ).all().order_by("name")

    return render(
        request,
        "restaurant/menu_list.html",
        {
            "categories": categories,
            "menu_items": menu_items,
        },
    )


def add_menu_item(request):
    if request.method == "POST":
        category_id = request.POST.get("category")
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        price = request.POST.get("price")
        is_available = request.POST.get("is_available") == "on"

        if category_id and name and price:
            try:
                category = Category.objects.get(id=category_id)
                MenuItem.objects.create(
                    category=category,
                    name=name,
                    description=description,
                    price=price,
                    is_available=is_available,
                    image=request.FILES.get("image"),
                )
                return redirect("menu_list")
            except (Category.DoesNotExist, ValueError):
                pass

    categories = Category.objects.all().order_by("name")

    return render(
        request,
        "restaurant/add_menu_item.html",
        {
            "categories": categories,
            "error": "Please enter valid menu item details.",
        } if request.method == "POST" else {
            "categories": categories,
        },
    )


def edit_menu_item(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)

    if request.method == "POST":
        category_id = request.POST.get("category")
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        price = request.POST.get("price")
        is_available = request.POST.get("is_available") == "on"

        if category_id and name and price:
            try:
                category = Category.objects.get(id=category_id)
                item.category = category
                item.name = name
                item.description = description
                item.price = price
                item.is_available = is_available

                new_image = request.FILES.get("image")
                if new_image:
                    item.image = new_image

                item.save()

                return redirect("menu_list")
            except (Category.DoesNotExist, ValueError):
                pass

    categories = Category.objects.all().order_by("name")

    return render(
        request,
        "restaurant/edit_menu_item.html",
        {
            "item": item,
            "categories": categories,
            **(
                {"error": "Please enter valid menu item details."}
                if request.method == "POST" else {}
            ),
        },
    )


def delete_menu_item(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)

    # A dish that appears in any order cannot be deleted: the
    # OrderItem foreign key uses PROTECT, so deleting it would
    # crash with a ProtectedError. Warn the user instead and
    # suggest marking the dish unavailable.
    in_orders = OrderItem.objects.filter(menu_item=item).exists()

    delete_error = (
        "This dish is part of existing orders and cannot be "
        "deleted. Edit the dish and mark it unavailable instead."
    )

    if request.method == "POST":
        if in_orders:
            return render(
                request,
                "restaurant/delete_menu_item.html",
                {
                    "item": item,
                    "in_orders": True,
                    "error": delete_error,
                },
            )

        try:
            item.delete()
        except ProtectedError:
            return render(
                request,
                "restaurant/delete_menu_item.html",
                {
                    "item": item,
                    "in_orders": True,
                    "error": delete_error,
                },
            )

        return redirect("menu_list")

    return render(
        request,
        "restaurant/delete_menu_item.html",
        {"item": item, "in_orders": in_orders},
    )


# CATEGORY MANAGEMENT

def category_list(request):
    categories = Category.objects.annotate(
        item_count=Count("menu_items")
    ).order_by("name")

    context = {
        "categories": categories,
        "total_categories": categories.count(),
        "total_menu_items": MenuItem.objects.count(),
    }

    return render(request, "restaurant/category_list.html", context)


def add_category(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()

        error = None

        if not name:
            error = "Category name is required."
        elif Category.objects.filter(name__iexact=name).exists():
            error = "A category with this name already exists."

        if error:
            return render(
                request,
                "restaurant/add_category.html",
                {
                    "error": error,
                    "form_data": request.POST,
                },
            )

        Category.objects.create(name=name, description=description)

        return redirect("category_list")

    return render(request, "restaurant/add_category.html")


def edit_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()

        error = None

        if not name:
            error = "Category name is required."
        elif Category.objects.filter(
            name__iexact=name
        ).exclude(id=category.id).exists():
            error = "A category with this name already exists."

        if error:
            return render(
                request,
                "restaurant/edit_category.html",
                {
                    "category": category,
                    "error": error,
                    "form_data": request.POST,
                },
            )

        category.name = name
        category.description = description
        category.save(update_fields=["name", "description"])

        return redirect("category_list")

    return render(
        request,
        "restaurant/edit_category.html",
        {"category": category},
    )


def delete_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)

    # A category that still contains dishes cannot be deleted:
    # MenuItem.category uses PROTECT, so deleting it would crash
    # with a ProtectedError. Warn the user instead.
    item_count = category.menu_items.count()

    delete_error = (
        "This category still contains dishes and cannot be "
        "deleted. Move or delete those dishes first."
    )

    if request.method == "POST":
        if item_count:
            return render(
                request,
                "restaurant/delete_category.html",
                {
                    "category": category,
                    "item_count": item_count,
                    "error": delete_error,
                },
            )

        try:
            category.delete()
        except ProtectedError:
            return render(
                request,
                "restaurant/delete_category.html",
                {
                    "category": category,
                    "item_count": item_count,
                    "error": delete_error,
                },
            )

        return redirect("category_list")

    return render(
        request,
        "restaurant/delete_category.html",
        {"category": category, "item_count": item_count},
    )


# ORDER MANAGEMENT

def order_list(request):
    orders = Order.objects.select_related(
        "table"
    ).prefetch_related(
        "items__menu_item"
    ).order_by("-created_at")

    context = {
        "orders": orders,
        "total_orders": Order.objects.count(),
        "active_orders": Order.objects.exclude(
            status__in=["completed", "cancelled"]
        ).count(),
    }

    return render(
        request,
        "restaurant/order_list.html",
        context,
    )


def create_order(request):
    tables = DiningTable.objects.filter(
        is_available=True
    ).order_by("table_number")

    menu_items = MenuItem.objects.filter(
        is_available=True
    ).order_by("name")

    if request.method == "POST":
        customer_name = request.POST.get(
            "customer_name", ""
        ).strip()
        table_id = request.POST.get("table")
        menu_item_ids = request.POST.getlist("menu_items")
        quantities = request.POST.getlist("quantities")

        def order_error(message):
            return render(
                request,
                "restaurant/create_order.html",
                {
                    "tables": DiningTable.objects.filter(
                        is_available=True
                    ).order_by("table_number"),
                    "menu_items": menu_items,
                    "error": message,
                },
            )

        if not menu_item_ids or len(menu_item_ids) != len(quantities):
            return order_error("Please select at least one dish.")

        validated_items = []

        for item_id, quantity_value in zip(
            menu_item_ids, quantities
        ):
            try:
                quantity = int(quantity_value)
                if quantity < 1:
                    raise ValueError
            except (TypeError, ValueError):
                return order_error(
                    "Enter a valid quantity of at least 1."
                )

            menu_item = get_object_or_404(
                MenuItem,
                id=item_id,
                is_available=True,
            )
            validated_items.append((menu_item, quantity))

        with transaction.atomic():
            table = None

            if table_id:
                table = get_object_or_404(
                    DiningTable.objects.select_for_update(),
                    id=table_id,
                )

                if not table.is_available:
                    return order_error(
                        "This table is unavailable. "
                        "Please select another table."
                    )

            order = Order.objects.create(
                customer_name=customer_name,
                table=table,
            )

            for menu_item, quantity in validated_items:
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=quantity,
                    unit_price=menu_item.price,
                )

            if table:
                table.is_available = False
                table.save(update_fields=["is_available"])

        return redirect("order_list")

    return render(
        request,
        "restaurant/create_order.html",
        {
            "tables": tables,
            "menu_items": menu_items,
        },
    )


def update_order_status(request, order_id):
    if request.method == "POST":
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update().select_related("table"),
                id=order_id,
            )

            new_status = request.POST.get("status")
            valid_statuses = [
                "pending",
                "preparing",
                "served",
                "completed",
                "cancelled",
            ]

            if new_status in valid_statuses:
                order.status = new_status
                order.save(update_fields=["status"])

                if order.table:
                    table = DiningTable.objects.select_for_update().get(
                        id=order.table_id
                    )

                    active_orders = Order.objects.filter(
                        table=table
                    ).exclude(
                        status__in=["completed", "cancelled"]
                    )

                    if new_status in ["completed", "cancelled"]:
                        if not active_orders.exists():
                            table.is_available = True
                            table.save(update_fields=["is_available"])
                    elif table.is_available:
                        table.is_available = False
                        table.save(update_fields=["is_available"])

    return redirect("order_list")


def edit_order(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related("table").prefetch_related(
            "items__menu_item"
        ),
        id=order_id,
    )

    # Completed and cancelled orders are closed records - the bill
    # is final - so their dishes can no longer be changed.
    locked = order.status in ["completed", "cancelled"]

    available_items = MenuItem.objects.filter(
        is_available=True
    ).order_by("name")

    existing_menu_ids = set(
        order.items.values_list("menu_item_id", flat=True)
    )
    addable_items = [
        item for item in available_items
        if item.id not in existing_menu_ids
    ]

    def render_edit(error=None):
        context = {
            "order": order,
            "locked": locked,
            "addable_items": addable_items,
        }
        if error:
            context["error"] = error
        return render(request, "restaurant/edit_order.html", context)

    if request.method == "POST" and not locked:
        order_items = list(order.items.all())

        updates = []
        removals = []

        for order_item in order_items:
            if request.POST.get(f"remove_{order_item.id}"):
                removals.append(order_item)
                continue

            quantity_value = request.POST.get(
                f"qty_{order_item.id}", ""
            )

            try:
                quantity = int(quantity_value)
                if quantity < 1:
                    raise ValueError
            except (TypeError, ValueError):
                return render_edit(
                    "Enter a valid quantity of at least 1 "
                    "for every dish."
                )

            updates.append((order_item, quantity))

        additions = []

        for menu_id in request.POST.getlist("add_items"):
            menu_item = available_items.filter(id=menu_id).first()

            if menu_item is None or menu_item.id in existing_menu_ids:
                continue

            quantity_value = request.POST.get(
                f"add_qty_{menu_item.id}", "1"
            )

            try:
                quantity = int(quantity_value)
                if quantity < 1:
                    raise ValueError
            except (TypeError, ValueError):
                return render_edit(
                    "Enter a valid quantity of at least 1 "
                    "for the dishes you add."
                )

            additions.append((menu_item, quantity))

        if not updates and not additions:
            return render_edit(
                "An order must have at least one dish. To remove "
                "everything, cancel the order instead."
            )

        with transaction.atomic():
            for order_item in removals:
                order_item.delete()

            for order_item, quantity in updates:
                if order_item.quantity != quantity:
                    order_item.quantity = quantity
                    order_item.save(update_fields=["quantity"])

            for menu_item, quantity in additions:
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=quantity,
                    unit_price=menu_item.price,
                )

        return redirect("order_list")

    return render_edit()


def order_receipt(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related(
            "table"
        ).prefetch_related(
            "items__menu_item"
        ),
        id=order_id,
    )

    return render(
        request,
        "restaurant/order_receipt.html",
        {"order": order},
    )


def update_payment_method(request, order_id):
    """Save how an order was paid: Cash, UPI or Card.

    Cancelled orders never take a payment, so they are left untouched.
    """
    order = get_object_or_404(Order, id=order_id)

    if request.method == "POST" and order.status != "cancelled":
        method = request.POST.get("payment_method", "")
        valid_methods = {code for code, _label in Order.PAYMENT_CHOICES}
        if method in valid_methods:
            order.payment_method = method
            order.save(update_fields=["payment_method"])

    return redirect("order_receipt", order_id=order.id)


# EARNINGS REPORT

def earnings(request):
    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)

    # Only completed orders count as earnings: the customer has
    # been served and the bill is final. Pending, preparing,
    # served and cancelled orders are not earnings yet.
    completed_orders = Order.objects.filter(status="completed")

    def period_stats(start_date):
        orders = completed_orders

        if start_date is not None:
            orders = orders.filter(created_at__date__gte=start_date)

        totals = orders.annotate(
            order_total=Sum(F("items__unit_price") * F("items__quantity"))
        ).aggregate(period_total=Sum("order_total"))

        return {
            "amount": totals["period_total"] or Decimal("0.00"),
            "orders": orders.count(),
        }

    method_icons = {"cash": "💵", "upi": "📱", "card": "💳"}

    def method_rows(orders_qs):
        rows = []
        for code, label in Order.PAYMENT_CHOICES:
            subset = orders_qs.filter(payment_method=code)
            totals = subset.annotate(
                order_total=Sum(F("items__unit_price") * F("items__quantity"))
            ).aggregate(period_total=Sum("order_total"))
            rows.append({
                "label": label,
                "icon": method_icons.get(code, "💰"),
                "amount": totals["period_total"] or Decimal("0.00"),
                "count": subset.count(),
            })
        return rows

    today_rows = method_rows(completed_orders.filter(created_at__date=today))
    all_rows = method_rows(completed_orders)
    payment_breakdown = [
        {
            "label": t["label"],
            "icon": t["icon"],
            "today_amount": t["amount"],
            "today_count": t["count"],
            "all_amount": a["amount"],
            "all_count": a["count"],
        }
        for t, a in zip(today_rows, all_rows)
    ]

    context = {
        "payment_breakdown": payment_breakdown,
        "today_stats": period_stats(today),
        "week_stats": period_stats(week_start),
        "month_stats": period_stats(month_start),
        "year_stats": period_stats(year_start),
        "all_time_stats": period_stats(None),
        "today_date": today,
        "week_start": week_start,
        "recent_completed": completed_orders.select_related(
            "table"
        ).prefetch_related(
            "items__menu_item"
        ).order_by("-created_at")[:10],
    }

    return render(request, "restaurant/earnings.html", context)


# TABLE MANAGEMENT

def table_list(request):
    tables = DiningTable.objects.all().order_by("table_number")

    return render(
        request,
        "restaurant/table_list.html",
        {"tables": tables},
    )


def add_table(request):
    if request.method == "POST":
        table_number_value = request.POST.get(
            "table_number", ""
        ).strip()
        capacity_value = request.POST.get(
            "capacity", ""
        ).strip()

        if not table_number_value or not capacity_value:
            return render(
                request,
                "restaurant/add_table.html",
                {"error": "Please fill in all fields."},
            )

        try:
            table_number = int(table_number_value)
            capacity = int(capacity_value)

            if table_number < 1 or capacity < 1:
                raise ValueError
        except ValueError:
            return render(
                request,
                "restaurant/add_table.html",
                {
                    "error": (
                        "Table number and capacity must be "
                        "positive whole numbers."
                    )
                },
            )

        if DiningTable.objects.filter(
            table_number=table_number
        ).exists():
            return render(
                request,
                "restaurant/add_table.html",
                {"error": "This table number already exists."},
            )

        DiningTable.objects.create(
            table_number=table_number,
            capacity=capacity,
        )

        return redirect("table_list")

    return render(request, "restaurant/add_table.html")


def edit_table(request, table_id):
    table = get_object_or_404(DiningTable, id=table_id)

    if request.method == "POST":
        table_number_value = request.POST.get(
            "table_number", ""
        ).strip()
        capacity_value = request.POST.get(
            "capacity", ""
        ).strip()

        if not table_number_value or not capacity_value:
            return render(
                request,
                "restaurant/edit_table.html",
                {
                    "table": table,
                    "error": "Please fill in all fields.",
                },
            )

        try:
            table_number = int(table_number_value)
            capacity = int(capacity_value)

            if table_number < 1 or capacity < 1:
                raise ValueError
        except ValueError:
            return render(
                request,
                "restaurant/edit_table.html",
                {
                    "table": table,
                    "error": (
                        "Table number and capacity must be "
                        "positive whole numbers."
                    ),
                },
            )

        duplicate_table = DiningTable.objects.filter(
            table_number=table_number
        ).exclude(id=table.id).exists()

        if duplicate_table:
            return render(
                request,
                "restaurant/edit_table.html",
                {
                    "table": table,
                    "error": "This table number already exists.",
                },
            )

        table.table_number = table_number
        table.capacity = capacity
        table.save(update_fields=["table_number", "capacity"])

        return redirect("table_list")

    return render(
        request,
        "restaurant/edit_table.html",
        {"table": table},
    )


def toggle_table_availability(request, table_id):
    if request.method == "POST":
        with transaction.atomic():
            table = get_object_or_404(
                DiningTable.objects.select_for_update(),
                id=table_id,
            )

            if table.is_available:
                table.is_available = False
            else:
                active_orders = Order.objects.filter(
                    table=table
                ).exclude(
                    status__in=["completed", "cancelled"]
                )

                if active_orders.exists():
                    return redirect("table_list")

                table.is_available = True

            table.save(update_fields=["is_available"])

    return redirect("table_list")


# TABLE RESERVATION MANAGEMENT

def reservation_list(request):
    reservations = TableReservation.objects.select_related(
        "table"
    ).order_by(
        "reservation_date",
        "reservation_time",
    )

    today = timezone.localdate()

    context = {
        "reservations": reservations,
        "total_reservations": reservations.count(),
        "upcoming_reservations": reservations.filter(
            reservation_date__gte=today,
            status__in=["booked", "confirmed"],
        ).count(),
        "confirmed_reservations": reservations.filter(
            status="confirmed"
        ).count(),
        "cancelled_reservations": reservations.filter(
            status="cancelled"
        ).count(),
    }

    return render(
        request,
        "restaurant/reservation_list.html",
        context,
    )


def create_reservation(request):
    tables = DiningTable.objects.order_by("table_number")

    if request.method == "POST":
        customer_name = request.POST.get(
            "customer_name", ""
        ).strip()
        customer_phone = request.POST.get(
            "customer_phone", ""
        ).strip()
        table_id = request.POST.get("table")
        reservation_date_value = request.POST.get(
            "reservation_date", ""
        )
        reservation_time_value = request.POST.get(
            "reservation_time", ""
        )
        guest_count_value = request.POST.get(
            "guest_count", "2"
        )
        notes = request.POST.get("notes", "").strip()

        def reservation_error(message):
            return render(
                request,
                "restaurant/create_reservation.html",
                {
                    "tables": tables,
                    "error": message,
                    "today": timezone.localdate().isoformat(),
                    "form_data": request.POST,
                },
            )

        if not customer_name or not table_id:
            return reservation_error(
                "Customer name and table are required."
            )

        reservation_date = parse_date(reservation_date_value)
        reservation_time = parse_time(reservation_time_value)

        if not reservation_date or not reservation_time:
            return reservation_error(
                "Please enter a valid reservation date and time."
            )

        if reservation_date < timezone.localdate():
            return reservation_error(
                "Reservation date cannot be in the past."
            )

        try:
            guest_count = int(guest_count_value)
            if guest_count < 1:
                raise ValueError
        except (TypeError, ValueError):
            return reservation_error(
                "Guest count must be at least 1."
            )

        with transaction.atomic():
            table = get_object_or_404(
                DiningTable.objects.select_for_update(),
                id=table_id,
            )

            if guest_count > table.capacity:
                return reservation_error(
                    f"This table can seat up to {table.capacity} guests."
                )

            if not table.is_available:
                return reservation_error(
                    "This table is currently marked unavailable."
                )

            conflicting_reservation = TableReservation.objects.filter(
                table=table,
                reservation_date=reservation_date,
                reservation_time=reservation_time,
                status__in=["booked", "confirmed"],
            ).exists()

            if conflicting_reservation:
                return reservation_error(
                    "This table already has a reservation "
                    "for that date and time."
                )

            TableReservation.objects.create(
                table=table,
                customer_name=customer_name,
                customer_phone=customer_phone,
                reservation_date=reservation_date,
                reservation_time=reservation_time,
                guest_count=guest_count,
                notes=notes,
                status="booked",
            )

        return redirect("reservation_list")

    return render(
        request,
        "restaurant/create_reservation.html",
        {
            "tables": tables,
            "today": timezone.localdate().isoformat(),
        },
    )


def update_reservation_status(request, reservation_id):
    if request.method == "POST":
        new_status = request.POST.get("status")
        valid_statuses = [
            "booked",
            "confirmed",
            "completed",
            "cancelled",
        ]

        if new_status in valid_statuses:
            reservation = get_object_or_404(
                TableReservation,
                id=reservation_id,
            )

            reservation.status = new_status
            reservation.save(update_fields=["status"])

    return redirect("reservation_list")









    

