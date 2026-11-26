# RestoManager — Development Log

Maintained by Bat (Muse) from 2026-11-21. NK's rules apply: inspect before editing,
never reset the database, preserve URLs and structure, test after every feature.

---

## Session 1 — 2026-11-21 (Bat takes over)

### Inspection (code received as rs.zip from NK's PC)
- Stack confirmed: Django 6.1.2, Python, SQLite, Bootstrap-style custom CSS in templates.
- Project package is named `config`; app is `restaurant`.
- **The code is FURTHER AHEAD than the handover notes.** The handover said the next
  task was "integrate the Orders card/link into the dashboard" — that is already done
  (sidebar link, hero buttons, stat cards, operation cards all link to Orders).
- Models in the code: SIX, not five — Category, MenuItem, DiningTable,
  **TableReservation** (migration 0002), Order, OrderItem.
- `python manage.py check` → no issues. Migrations in sync with models.
- Database contents at handover: 2 categories, 3 menu items, 2 tables, 3 orders
  (all completed), 8 order items, 2 reservations, 1 admin user. **Database preserved
  exactly as received** (all testing was done on the sandbox copy and rolled back).

### Live test results (every route and flow exercised)
- All 13 GET routes return HTTP 200; /admin/ redirects to login (302) as expected.
- Add menu item ✓ · Add table ✓ · Duplicate table number correctly rejected with
  an error message ✓ · Create order with 2 items: total ₹550.00 computed correctly,
  table marked occupied ✓ · Completing the order frees the table again ✓ ·
  Past-date reservation correctly rejected ✓ · Valid reservation created ✓ ·
  Menu search is a working client-side filter ✓ · Receipt page has print support ✓.

### Bugs found
1. **Delete menu item crash (FIXED):** deleting a dish that appears in any order
   crashed with `ProtectedError` (a 500 error page), because `OrderItem.menu_item`
   uses `on_delete=PROTECT` and the view deleted without checking.
2. **edit_table.html junk line (FIXED):** the file literally started with a stray
   markdown line (```html) above the DOCTYPE.
3. **TableReservation missing from Django admin (FIXED)** — now registered.

### Changes made this session
1. `restaurant/views.py`
   - `delete_menu_item`: checks whether the dish is used in any order first; if so,
     re-renders the confirmation page with a clear error and a tip to mark the dish
     unavailable instead. A `ProtectedError` safety net is kept around the delete.
   - `home` (dashboard): added `pending_orders`, `completed_orders` counts and
     `recent_orders` (latest 5 orders with table + items) to the context — all
     fetched live from the database, nothing hardcoded.
2. `restaurant/templates/restaurant/delete_menu_item.html`
   - Shows the error/warning box; when a dish is used in orders the delete button
     is replaced by the explanation + a Back to Menu button.
3. `restaurant/templates/restaurant/edit_table.html` — removed the stray first line.
4. `restaurant/admin.py` — registered `TableReservation`.
5. `restaurant/templates/restaurant/home.html`
   - New stat cards: **Pending Orders** and **Completed Orders**.
   - New **Recent Orders** section: latest 5 orders with table, time, status and
     total; each row opens that order's receipt.
6. `config/settings.py` — `TIME_ZONE` changed from `UTC` to `Asia/Kolkata`
   (the restaurant is in India; "today" for reservations and the dashboard date
   now follow Indian time). One-line change, easy to revert.

### Re-tested after changes
- `manage.py check` → no issues.
- Delete-used-dish now returns the warning page (HTTP 200), dish preserved;
  deleting an unused dish still works.
- Dashboard renders the new cards and the Recent Orders section.
- All previous flows re-run and passing. Database restored to the exact
  handover state afterwards.

### What is still incomplete (honest status vs NK's roadmap)
- Phase 1 Dashboard — **complete** (dynamic stats, pending/completed, recent orders,
  Orders cards/links were already integrated).
- Phase 2 Menu Management — working CRUD + search. Missing: food images
  (MenuItem has no image field and there is no MEDIA setup), category filter.
- Phase 3 Category Management — **no custom pages yet**; categories are managed
  only through the Django admin (sidebar links point to /admin/). ← NEXT TASK
- Phase 4 Dining Tables — complete (list/add/edit/availability toggle with
  active-order protection).
- Phase 5 Orders — complete (create with multiple items, totals, status flow,
  table sync).
- Phase 6 Order Details — covered by the receipt page (items, quantities, prices,
  total, status, print).
- Phase 7 UI/UX — partially open: only 2 of 14 templates use `base.html`
  (reservations); every other page duplicates the full layout/CSS, and `home.html`
  is fully standalone. Success messages (Django messages framework) are not used
  yet — actions redirect silently. Consolidating templates is a bigger refactor;
  do it carefully, one page at a time, without breaking the working design.
- Phase 8 Advanced (reports, auth, inventory…) — not started, per roadmap order.

### Next session
**Phase 3 — Category Management pages** (list/add/edit/delete inside the app,
with the "cannot delete a category that still has dishes" protection that
`on_delete=PROTECT` already guarantees at the database level), and point the
sidebar/dashboard Category links to the new pages instead of the admin.

---

## Session 2 — 2026-11-21 (Phase 3: Category Management)

NK verified Session 1 live on his PC (dashboard Recent Orders visible).
Phase 3 built the same day.

### What was added
1. `restaurant/views.py` — four new views in the existing code style:
   `category_list` (with per-category dish counts via `Count("menu_items")`),
   `add_category`, `edit_category`, `delete_category`.
   - Names are required and unique **case-insensitively** ("tandoor" is blocked
     if "Tandoor" exists) — checked in the view with a friendly error, matching
     the model's `unique=True`.
   - `delete_category` checks the dish count first: a category that still
     contains dishes shows a protection message instead of crashing
     (`MenuItem.category` is PROTECT). A `ProtectedError` safety net is kept.
2. `restaurant/urls.py` — new routes, existing names untouched:
   `categories/`, `categories/add/`, `categories/<id>/edit/`,
   `categories/<id>/delete/` (names: category_list, add_category,
   edit_category, delete_category).
3. New templates (all extend `base.html`, same design language as Reservations):
   `category_list.html` (stats + table with dish counts + edit/delete actions +
   empty state), `add_category.html`, `edit_category.html`,
   `delete_category.html` (shows the protection message and hides the delete
   button when the category still has dishes).
4. Links repointed from the Django admin to the new pages:
   `base.html` sidebar Categories link (with active-state), and all three
   category links in `home.html` (sidebar, stat card, operation card).
   Categories are still also available in the admin as before.

### Tests (all passing, then database restored to handover state)
- GET list/add/edit/delete pages → 200; list shows dish counts.
- Add category → 302 and created; duplicate name (different case) → friendly
  error, no duplicate created; empty name → error.
- Edit rename works; renaming to an existing category's name → error.
- Delete a category WITH dishes → protection page, category preserved;
  delete an EMPTY category → works.
- Dashboard and sidebar now link to /categories/.
- Full Session-1 regression suite re-run: all flows still pass.
- `manage.py check` → no issues.

### Remaining roadmap
- Phase 2 leftover: menu item images (needs an ImageField + MEDIA setup) and a
  category filter on the menu page.
- Phase 7 leftover: migrate the remaining standalone templates onto base.html
  one page at a time; add Django success messages after actions.
- Phase 8 (reports, auth, inventory) — only after the above, per roadmap.

---

## Session 3 — 2026-11-21 (Menu dish photos)

NK chose this feature ("Menu dishes mein photo feature lagao").

### Model change (explained, per NK's rule)
- `restaurant/models.py` — `MenuItem` gained ONE optional field:
  `image = ImageField(upload_to="menu_items/", blank=True, null=True)`.
  Existing dishes keep working with no photo. Migration
  `restaurant/migrations/0003_menuitem_image.py` was generated and is included.
- **New dependency: Pillow** (Django's ImageField requires it). NK must run
  `pip install Pillow` once inside his venv. A `requirements.txt`
  (Django==6.1.2, Pillow>=10.0) was added to the project root.
- `config/settings.py` — `MEDIA_URL = 'media/'`, `MEDIA_ROOT = BASE_DIR / 'media'`.
- `config/urls.py` — media files are served in DEBUG mode via `static()`.

### Views and templates
- `add_menu_item` saves `request.FILES.get("image")`; `edit_menu_item` replaces
  the photo only when a new file is chosen (saving an edit without a file keeps
  the existing photo).
- `add_menu_item.html` / `edit_menu_item.html`: forms are now
  `enctype="multipart/form-data"` with a "Dish photo" file field; the edit page
  previews the current photo.
- `menu_list.html`: the dish cell shows the photo (40x40, rounded) when one
  exists, otherwise the existing 🍲 placeholder. Search/filter untouched.

### Tests (all passing)
- Add dish WITH photo → saved under media/menu_items/, file on disk, photo
  shown in the menu list, media URL serves the image (200, image/png).
- Edit WITHOUT a file → photo kept. Edit WITH a new file → photo replaced.
  Edit page previews the current photo.
- Add dish WITHOUT photo → works, placeholder shown.
- Session-1 regression suite re-run: all flows still pass; `manage.py check`
  clean.

### Delivery note
- The database inside this delivery is NK's original data with migration 0003
  already applied (image column present, all photos empty). If NK added test
  data on his PC in the meantime, he should keep his own db.sqlite3, skip the
  delivered one, and run `python manage.py migrate` himself instead — the
  migration file travels with the code either way.

---

## Session 4 — 2026-11-21 (Edit Order: add/remove dishes)

Requested by NK: in Order Management there was no way to change an order
after creating it when a customer wants dishes added or removed.

### What was added
1. `restaurant/views.py` — new `edit_order` view:
   - Change the quantity of any dish, remove a dish, and add new dishes
     (only available dishes not already in the order are offered).
   - New dishes are priced at the current menu price; dishes already in the
     order keep the price from when the order was placed.
   - Validation first, changes second (inside one transaction): quantities
     must be 1 or more, and an order can never be left empty — the page
     explains "cancel the order instead".
   - **Completed and cancelled orders are locked**: the bill is final, so
     their items cannot be changed. The edit page for such an order shows a
     lock message instead of the form, and a POST cannot change anything.
2. `restaurant/urls.py` — `orders/<id>/edit/` (name: edit_order).
3. `restaurant/templates/restaurant/edit_order.html` — new page (extends
   base.html): order summary, current dishes with quantity inputs and
   Remove ticks, an "Add more dishes" section, current total, and the
   locked-order notice.
4. `restaurant/templates/restaurant/order_list.html` — the Receipt column is
   now "Actions": View Bill plus an **Edit Items** button that appears only
   for active orders (pending / preparing / served).

### Tests (all passing, database restored afterwards)
- New order edited: quantity 2→3, one dish removed, one dish added x2 —
  items and total (₹960.00) correct.
- Removing every dish → error, order untouched. Quantity 0 → error.
- Completed order: edit page shows the lock, POST changes nothing.
- Order list shows exactly one Edit Items button per active order.
- Full regression suite re-run: all flows pass; `manage.py check` clean.

### Note for NK's own testing
All 3 orders in his current data are Completed, so no Edit Items button
appears on them (by design). Create a fresh order to try the feature.
- Correction found while verifying this fix: the Session-4 zip's database
  also lacked migration 0003 (it had been restored from the pre-photo
  backup), so NK's current database is missing the image column too.
  Running `python manage.py migrate` after extracting the code-only update
  fixes that as well — data untouched, only the empty column is added.

---

## Session 6 — 2026-11-21 (Earnings section)

Requested by NK: an Earnings section showing daily, weekly, monthly and
yearly earnings. (This is the first Phase 8 item, built on NK's request.)

### Definition used
Earnings = money from **Completed orders only**. Pending / preparing /
served bills are not final yet, and cancelled orders never earn — the page
states this openly at the top. Periods: Today; This Week (from Monday);
This Month; This Year; plus an All-Time strip. Each card also shows how
many completed orders make up the amount.

### What was added
1. `restaurant/views.py` — `earnings` view. Totals are computed in the
   database with an ORM annotation (Sum of unit_price x quantity per order,
   then summed per period); dates use Asia/Kolkata local dates.
2. `restaurant/urls.py` — `earnings/` (name: earnings). No model changes,
   so no migration was needed.
3. `restaurant/templates/restaurant/earnings.html` — new page (base.html
   style): 4 period cards, all-time strip, and a "Recent Completed Orders"
   list (each row opens the bill/receipt).
4. Links: sidebar entry in `base.html`, sidebar entry + an Earnings
   operation card in `home.html` (dashboard). Older standalone pages
   (Menu/Orders lists) have their own frozen sidebars without the link —
   they will be unified in the Phase 7 template consolidation.

### Tests (verified against an independent calculation)
Test orders were backdated to today / yesterday / last Sunday / October /
last year, plus a pending and a cancelled order for today:
Today Rs.200, Week Rs.500, Month Rs.680, Year Rs.3,100, All-time Rs.3,250 —
every figure matched the independently computed expectation, and the
pending (Rs.1,000) and cancelled orders were correctly excluded.
Regression suite re-run: all flows pass. Database restored to the original
handover data (+ migration 0003) afterwards.

### Delivery
CODE-ONLY zip (new rule): no db.sqlite3, no media/. NK only extracts and
restarts the server — no migrate or pip step this time.

---

## Session 7 — 2026-11-21 (Sidebar cleanup: Order Items link removed)

At NK's request: the "Order Items" sidebar link only opened the Django
admin login and served no purpose in the app (order items are managed
inside each order). The link was removed from all three sidebars that had
it — `home.html`, `base.html`, `menu_list.html`. OrderItem remains
registered in the Django admin (reachable via Admin Panel) if ever needed;
nothing else changed. Verified: no template references the link anymore,
all pages render, `manage.py check` clean.
Delivered in the FULL code-only zip (no db.sqlite3 / media), installed via
the `explorer .` method.

---

## Session 8 — 2026-11-21 (Payment methods: Cash / UPI / Card)

At NK's request (option 2: in-app payment feature, not a gateway):
- `Order.payment_method` added (choices cash/upi/card, default "cash";
  migration `0004_order_payment_method`). Existing orders show Cash until
  changed.
- Bill/receipt page: shows "Payment: X" (prints on the bill) plus a
  screen-only form to set/change the method (hidden for cancelled orders;
  the form does not print).
- Orders list: new Payment column.
- Earnings page: new "Payment Breakdown" panel — per method, Today's
  amount + order count and the All-Time amount (completed orders only).
- New route `orders/<id>/payment/` (update_payment_method); invalid
  values ignored, cancelled orders locked.
Verified by automated tests: breakdown math against mixed test orders
(pending ₹999 and cancelled ₹500 correctly excluded), receipt POST flow,
cancelled lock, invalid-value guard — all passed.
Delivered in the FULL code-only zip; NK must run `python manage.py migrate`
once (adds the column; data safe).
