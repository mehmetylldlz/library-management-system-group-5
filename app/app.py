"""CMPE341 - Library Management System (Flask + PostgreSQL).

Roles
-----
ADMIN      : everything, including DELETE operations and staff management.
LIBRARIAN  : view everything; insert and update books, copies, members,
             loans, reservations and fines. Cannot delete or manage staff.
"""
import os
import secrets
from datetime import date, timedelta
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from db import DBError, close_db, execute, query

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-me-in-production")
app.teardown_appcontext(close_db)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def form_value(name):
    """Return a trimmed form value, or None for empty input."""
    value = request.form.get(name, "").strip()
    return value or None


def run(sql, params=(), success=None):
    """Execute a statement, flash the outcome and return True on success."""
    try:
        row = execute(sql, params)
    except DBError as exc:
        msg = str(exc)
        if "violates foreign key constraint" in msg and sql.lstrip().upper().startswith("DELETE"):
            msg += " (this record is still used by other records, e.g. loans or books)"
        flash(f"Database error: {msg}", "error")
        return False
    if success:
        flash(success, "success")
    return row if row is not None else True


def options(sql):
    return query(sql)


# ---------------------------------------------------------------------------
# Authentication, authorization and CSRF protection
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "ADMIN":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def load_user_and_check_csrf():
    g.user = None
    if "staff_id" in session:
        g.user = query(
            "SELECT staff_id, username, first_name, last_name, role "
            "FROM staff WHERE staff_id = %s AND is_active",
            (session["staff_id"],), one=True)
        if g.user is None:
            session.clear()
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf"]:
            abort(400, "Invalid CSRF token")


# A Jinja *global* (not a context variable) so that imported macros can use it.
app.jinja_env.globals["csrf_token"] = lambda: session.get("csrf", "")


@app.context_processor
def inject_globals():
    return {
        "is_admin": bool(g.get("user") and g.user["role"] == "ADMIN"),
        "today": date.today(),
    }


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query("SELECT staff_id, password_hash, is_active FROM staff WHERE username = %s",
                     (request.form.get("username", "").strip(),), one=True)
        if user and user["is_active"] and check_password_hash(
                user["password_hash"], request.form.get("password", "")):
            csrf = session.get("csrf")
            session.clear()
            session["staff_id"] = user["staff_id"]
            session["csrf"] = csrf or secrets.token_hex(16)
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//")
                            else url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403,
                           message="Only administrators can perform this action."), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, message="Page not found."), 404


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/")
@login_required
def dashboard():
    stats = query("""
        SELECT (SELECT COUNT(*) FROM book)                                   AS titles,
               (SELECT COUNT(*) FROM book_copy)                              AS copies,
               (SELECT COUNT(*) FROM book_copy WHERE status = 'AVAILABLE')   AS available,
               (SELECT COUNT(*) FROM member WHERE status = 'ACTIVE')         AS members,
               (SELECT COUNT(*) FROM loan WHERE return_date IS NULL)         AS open_loans,
               (SELECT COUNT(*) FROM loan WHERE return_date IS NULL
                                            AND due_date < CURRENT_DATE)     AS overdue,
               (SELECT COALESCE(SUM(amount), 0) FROM fine WHERE paid_date IS NULL) AS unpaid
    """, one=True)
    overdue = query("""
        SELECT l.loan_id, m.member_id, m.first_name || ' ' || m.last_name AS member,
               b.title, c.barcode, l.due_date, CURRENT_DATE - l.due_date AS days
        FROM loan l JOIN member m ON m.member_id = l.member_id
                    JOIN book_copy c ON c.copy_id = l.copy_id
                    JOIN book b ON b.isbn = c.isbn
        WHERE l.return_date IS NULL AND l.due_date < CURRENT_DATE
        ORDER BY days DESC""")
    return render_template("dashboard.html", stats=stats, overdue=overdue)


# ---------------------------------------------------------------------------
# Books and copies
# ---------------------------------------------------------------------------
BOOK_FIELDS = ["title", "publication_year", "edition", "page_count", "language",
               "publisher_id", "category_id"]


def book_form_options():
    return {
        "publishers": options("SELECT publisher_id AS id, name FROM publisher ORDER BY name"),
        "categories": options("SELECT category_id AS id, name FROM category ORDER BY name"),
        "authors": options("SELECT author_id AS id, first_name || ' ' || last_name AS name "
                           "FROM author ORDER BY last_name, first_name"),
    }


def save_book_authors(isbn):
    author_ids = [a for a in request.form.getlist("authors") if a]
    run("DELETE FROM book_author WHERE isbn = %s", (isbn,))
    for order, author_id in enumerate(author_ids, start=1):
        run("INSERT INTO book_author (isbn, author_id, author_order) VALUES (%s, %s, %s)",
            (isbn, author_id, order))


@app.route("/books")
@login_required
def books():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    sql = """
        SELECT b.isbn, b.title, b.publication_year, p.name AS publisher, cat.name AS category,
               COALESCE(STRING_AGG(a.first_name || ' ' || a.last_name, ', '
                                   ORDER BY ba.author_order), '') AS authors,
               (SELECT COUNT(*) FROM book_copy c WHERE c.isbn = b.isbn) AS copies,
               (SELECT COUNT(*) FROM book_copy c WHERE c.isbn = b.isbn
                                                  AND c.status = 'AVAILABLE') AS available
        FROM book b
        JOIN publisher p ON p.publisher_id = b.publisher_id
        JOIN category cat ON cat.category_id = b.category_id
        LEFT JOIN book_author ba ON ba.isbn = b.isbn
        LEFT JOIN author a ON a.author_id = ba.author_id
        WHERE (%s = '' OR b.title ILIKE %s OR b.isbn LIKE %s
               OR a.first_name || ' ' || a.last_name ILIKE %s)
          AND (%s = '' OR b.category_id::text = %s)
        GROUP BY b.isbn, b.title, b.publication_year, p.name, cat.name
        ORDER BY b.title"""
    like = f"%{q}%"
    rows = query(sql, (q, like, like, like, category, category))
    cats = options("SELECT category_id AS id, name FROM category ORDER BY name")
    return render_template("books.html", books=rows, q=q, category=category, categories=cats)


@app.route("/books/new", methods=["GET", "POST"])
@login_required
def book_new():
    if request.method == "POST":
        values = [form_value(f) for f in ["isbn"] + BOOK_FIELDS]
        ok = run("INSERT INTO book (isbn, title, publication_year, edition, page_count, "
                 "language, publisher_id, category_id) VALUES "
                 "(%s, %s, %s, COALESCE(%s::smallint, 1), %s, COALESCE(%s, 'English'), %s, %s)",
                 values, "Book added.")
        if ok:
            save_book_authors(values[0])
            return redirect(url_for("book_detail", isbn=values[0]))
    return render_template("book_form.html", book=request.form, selected=[
        int(a) for a in request.form.getlist("authors") if a], **book_form_options())


@app.route("/books/<isbn>")
@login_required
def book_detail(isbn):
    book = query("""
        SELECT b.*, p.name AS publisher, cat.name AS category
        FROM book b JOIN publisher p ON p.publisher_id = b.publisher_id
                    JOIN category cat ON cat.category_id = b.category_id
        WHERE b.isbn = %s""", (isbn,), one=True)
    if not book:
        abort(404)
    authors = query("""SELECT a.first_name || ' ' || a.last_name AS name
                       FROM book_author ba JOIN author a ON a.author_id = ba.author_id
                       WHERE ba.isbn = %s ORDER BY ba.author_order""", (isbn,))
    copies = query("""
        SELECT c.*, l.loan_id, l.due_date, m.first_name || ' ' || m.last_name AS borrower
        FROM book_copy c
        LEFT JOIN loan l ON l.copy_id = c.copy_id AND l.return_date IS NULL
        LEFT JOIN member m ON m.member_id = l.member_id
        WHERE c.isbn = %s ORDER BY c.barcode""", (isbn,))
    reservations = query("""
        SELECT r.*, m.first_name || ' ' || m.last_name AS member
        FROM reservation r JOIN member m ON m.member_id = r.member_id
        WHERE r.isbn = %s AND r.status IN ('WAITING', 'READY')
        ORDER BY r.reservation_date""", (isbn,))
    return render_template("book_detail.html", book=book, authors=authors,
                           copies=copies, reservations=reservations)


@app.route("/books/<isbn>/edit", methods=["GET", "POST"])
@login_required
def book_edit(isbn):
    book = query("SELECT * FROM book WHERE isbn = %s", (isbn,), one=True)
    if not book:
        abort(404)
    if request.method == "POST":
        values = [form_value(f) for f in BOOK_FIELDS]
        if run("UPDATE book SET title = %s, publication_year = %s, edition = %s, "
               "page_count = %s, language = %s, publisher_id = %s, category_id = %s "
               "WHERE isbn = %s", values + [isbn], "Book updated."):
            save_book_authors(isbn)
            return redirect(url_for("book_detail", isbn=isbn))
        book = request.form
    selected = [r["author_id"] for r in query(
        "SELECT author_id FROM book_author WHERE isbn = %s ORDER BY author_order", (isbn,))]
    return render_template("book_form.html", book=book, edit=True, isbn=isbn,
                           selected=selected, **book_form_options())


@app.route("/books/<isbn>/delete", methods=["POST"])
@admin_required
def book_delete(isbn):
    if run("DELETE FROM book WHERE isbn = %s", (isbn,), "Book deleted."):
        return redirect(url_for("books"))
    return redirect(url_for("book_detail", isbn=isbn))


@app.route("/books/<isbn>/copies", methods=["POST"])
@login_required
def copy_new(isbn):
    run("INSERT INTO book_copy (isbn, barcode, shelf_location, condition) "
        "VALUES (%s, %s, %s, COALESCE(%s, 'NEW'))",
        (isbn, form_value("barcode"), form_value("shelf_location"), form_value("condition")),
        "Copy added.")
    return redirect(url_for("book_detail", isbn=isbn))


@app.route("/copies/<int:copy_id>/update", methods=["POST"])
@login_required
def copy_update(copy_id):
    copy = query("SELECT isbn, status FROM book_copy WHERE copy_id = %s", (copy_id,), one=True)
    if not copy:
        abort(404)
    status = form_value("status")
    if copy["status"] == "ON_LOAN" and status != "ON_LOAN":
        flash("This copy is on loan. Register the return from the Loans page first.", "error")
    elif copy["status"] != "ON_LOAN" and status == "ON_LOAN":
        flash("Use 'New loan' to lend a copy.", "error")
    else:
        run("UPDATE book_copy SET shelf_location = %s, condition = %s, status = %s "
            "WHERE copy_id = %s",
            (form_value("shelf_location"), form_value("condition"), status, copy_id),
            "Copy updated.")
    return redirect(url_for("book_detail", isbn=copy["isbn"]))


@app.route("/copies/<int:copy_id>/delete", methods=["POST"])
@admin_required
def copy_delete(copy_id):
    copy = query("SELECT isbn FROM book_copy WHERE copy_id = %s", (copy_id,), one=True)
    if not copy:
        abort(404)
    run("DELETE FROM book_copy WHERE copy_id = %s", (copy_id,), "Copy deleted.")
    return redirect(url_for("book_detail", isbn=copy["isbn"]))


# ---------------------------------------------------------------------------
# Members
# ---------------------------------------------------------------------------
MEMBER_FIELDS = ["first_name", "last_name", "email", "phone", "address",
                 "member_type", "max_loans", "status"]


@app.route("/members")
@login_required
def members():
    q = request.args.get("q", "").strip()
    like = f"%{q}%"
    rows = query("""
        SELECT m.*,
               (SELECT COUNT(*) FROM loan l WHERE l.member_id = m.member_id
                                             AND l.return_date IS NULL) AS open_loans,
               (SELECT COALESCE(SUM(f.amount), 0) FROM fine f JOIN loan l ON l.loan_id = f.loan_id
                 WHERE l.member_id = m.member_id AND f.paid_date IS NULL) AS debt
        FROM member m
        WHERE %s = '' OR m.first_name || ' ' || m.last_name ILIKE %s OR m.email ILIKE %s
        ORDER BY m.last_name, m.first_name""", (q, like, like))
    return render_template("members.html", members=rows, q=q)


@app.route("/members/new", methods=["GET", "POST"])
@login_required
def member_new():
    if request.method == "POST":
        row = run("INSERT INTO member (first_name, last_name, email, phone, address, "
                  "member_type, max_loans, status) VALUES (%s, %s, %s, %s, %s, %s, "
                  "COALESCE(%s::smallint, 3), COALESCE(%s, 'ACTIVE')) RETURNING member_id",
                  [form_value(f) for f in MEMBER_FIELDS], "Member added.")
        if row:
            return redirect(url_for("member_detail", member_id=row["member_id"]))
    return render_template("member_form.html", member=request.form)


@app.route("/members/<int:member_id>")
@login_required
def member_detail(member_id):
    member = query("SELECT * FROM member WHERE member_id = %s", (member_id,), one=True)
    if not member:
        abort(404)
    loans = query("""
        SELECT l.*, b.title, c.barcode,
               (l.return_date IS NULL AND l.due_date < CURRENT_DATE) AS overdue
        FROM loan l JOIN book_copy c ON c.copy_id = l.copy_id JOIN book b ON b.isbn = c.isbn
        WHERE l.member_id = %s ORDER BY l.loan_date DESC""", (member_id,))
    fines = query("""
        SELECT f.*, b.title FROM fine f JOIN loan l ON l.loan_id = f.loan_id
        JOIN book_copy c ON c.copy_id = l.copy_id JOIN book b ON b.isbn = c.isbn
        WHERE l.member_id = %s ORDER BY f.issue_date DESC""", (member_id,))
    return render_template("member_detail.html", member=member, loans=loans, fines=fines)


@app.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
@login_required
def member_edit(member_id):
    member = query("SELECT * FROM member WHERE member_id = %s", (member_id,), one=True)
    if not member:
        abort(404)
    if request.method == "POST":
        if run("UPDATE member SET first_name = %s, last_name = %s, email = %s, phone = %s, "
               "address = %s, member_type = %s, max_loans = %s, status = %s "
               "WHERE member_id = %s",
               [form_value(f) for f in MEMBER_FIELDS] + [member_id], "Member updated."):
            return redirect(url_for("member_detail", member_id=member_id))
        member = request.form
    return render_template("member_form.html", member=member, edit=True, member_id=member_id)


@app.route("/members/<int:member_id>/delete", methods=["POST"])
@admin_required
def member_delete(member_id):
    if run("DELETE FROM member WHERE member_id = %s", (member_id,), "Member deleted."):
        return redirect(url_for("members"))
    return redirect(url_for("member_detail", member_id=member_id))


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------
@app.route("/loans")
@login_required
def loans():
    view = request.args.get("view", "open")
    where = {"open": "l.return_date IS NULL",
             "overdue": "l.return_date IS NULL AND l.due_date < CURRENT_DATE",
             "returned": "l.return_date IS NOT NULL"}.get(view, "TRUE")
    rows = query(f"""
        SELECT l.*, m.first_name || ' ' || m.last_name AS member, b.title, b.isbn, c.barcode,
               s.username AS staff,
               (l.return_date IS NULL AND l.due_date < CURRENT_DATE) AS overdue,
               GREATEST(CURRENT_DATE - l.due_date, 0) AS days_overdue
        FROM loan l
        JOIN member m ON m.member_id = l.member_id
        JOIN book_copy c ON c.copy_id = l.copy_id
        JOIN book b ON b.isbn = c.isbn
        LEFT JOIN staff s ON s.staff_id = l.staff_id
        WHERE {where}
        ORDER BY l.loan_date DESC, l.loan_id DESC""")
    return render_template("loans.html", loans=rows, view=view)


@app.route("/loans/new", methods=["GET", "POST"])
@login_required
def loan_new():
    if request.method == "POST":
        if run("INSERT INTO loan (copy_id, member_id, staff_id, loan_date, due_date) "
               "VALUES (%s, %s, %s, CURRENT_DATE, %s)",
               (form_value("copy_id"), form_value("member_id"), g.user["staff_id"],
                form_value("due_date")), "Loan registered."):
            run("UPDATE reservation SET status = 'FULFILLED' "
                "WHERE member_id = %s AND status IN ('WAITING', 'READY') "
                "AND isbn = (SELECT isbn FROM book_copy WHERE copy_id = %s)",
                (form_value("member_id"), form_value("copy_id")))
            return redirect(url_for("loans"))
    members_ = options("""
        SELECT m.member_id AS id,
               m.first_name || ' ' || m.last_name || ' (' || m.member_type || ', ' ||
               (SELECT COUNT(*) FROM loan l WHERE l.member_id = m.member_id
                                             AND l.return_date IS NULL)
               || '/' || m.max_loans || ' loans)' AS name
        FROM member m WHERE m.status = 'ACTIVE' ORDER BY m.last_name, m.first_name""")
    copies = options("""
        SELECT c.copy_id AS id, c.barcode || ' - ' || b.title AS name
        FROM book_copy c JOIN book b ON b.isbn = c.isbn
        WHERE c.status = 'AVAILABLE' ORDER BY b.title, c.barcode""")
    default_due = (date.today() + timedelta(days=14)).isoformat()
    return render_template("loan_form.html", members=members_, copies=copies,
                           form=request.form, default_due=default_due,
                           preselect_copy=request.args.get("copy_id", ""))


@app.route("/loans/<int:loan_id>/return", methods=["POST"])
@login_required
def loan_return(loan_id):
    row = run("UPDATE loan SET return_date = CURRENT_DATE "
              "WHERE loan_id = %s AND return_date IS NULL RETURNING copy_id, due_date",
              (loan_id,))
    if row is True or not row:
        flash("Loan not found or already returned.", "error")
        return redirect(url_for("loans"))
    msg = "Book returned."
    fine = query("SELECT amount FROM fine WHERE loan_id = %s AND fine_type = 'LATE' "
                 "AND issue_date = CURRENT_DATE", (loan_id,), one=True)
    if fine:
        msg += f" Returned late: a fine of {float(fine['amount']):.2f} TL was created."
    ready = query("""
        UPDATE reservation SET status = 'READY'
        WHERE reservation_id = (
            SELECT r.reservation_id FROM reservation r JOIN book_copy c ON c.isbn = r.isbn
            WHERE c.copy_id = %s AND r.status = 'WAITING'
            ORDER BY r.reservation_date, r.reservation_id LIMIT 1)
        RETURNING member_id""", (row["copy_id"],), one=True)
    if ready:
        msg += " The oldest waiting reservation for this title is now READY."
    flash(msg, "success")
    return redirect(request.form.get("back") or url_for("loans"))


@app.route("/loans/<int:loan_id>/extend", methods=["POST"])
@login_required
def loan_extend(loan_id):
    run("UPDATE loan SET due_date = due_date + 7 WHERE loan_id = %s AND return_date IS NULL",
        (loan_id,), "Due date extended by 7 days.")
    return redirect(url_for("loans"))


@app.route("/loans/<int:loan_id>/delete", methods=["POST"])
@admin_required
def loan_delete(loan_id):
    loan = query("SELECT copy_id, return_date FROM loan WHERE loan_id = %s", (loan_id,), one=True)
    if loan and run("DELETE FROM loan WHERE loan_id = %s", (loan_id,), "Loan record deleted."):
        if loan["return_date"] is None:
            run("UPDATE book_copy SET status = 'AVAILABLE' WHERE copy_id = %s", (loan["copy_id"],))
    return redirect(url_for("loans", view="all"))


# ---------------------------------------------------------------------------
# Fines
# ---------------------------------------------------------------------------
@app.route("/fines")
@login_required
def fines():
    view = request.args.get("view", "unpaid")
    where = {"unpaid": "f.paid_date IS NULL", "paid": "f.paid_date IS NOT NULL"}.get(view, "TRUE")
    rows = query(f"""
        SELECT f.*, m.member_id, m.first_name || ' ' || m.last_name AS member, b.title
        FROM fine f JOIN loan l ON l.loan_id = f.loan_id
        JOIN member m ON m.member_id = l.member_id
        JOIN book_copy c ON c.copy_id = l.copy_id JOIN book b ON b.isbn = c.isbn
        WHERE {where} ORDER BY f.issue_date DESC, f.fine_id DESC""")
    loans_ = options("""
        SELECT l.loan_id AS id, '#' || l.loan_id || ' - ' || m.first_name || ' ' || m.last_name
               || ' - ' || b.title AS name
        FROM loan l JOIN member m ON m.member_id = l.member_id
        JOIN book_copy c ON c.copy_id = l.copy_id JOIN book b ON b.isbn = c.isbn
        ORDER BY l.loan_id DESC""")
    return render_template("fines.html", fines=rows, view=view, loans=loans_)


@app.route("/fines/new", methods=["POST"])
@login_required
def fine_new():
    run("INSERT INTO fine (loan_id, fine_type, amount) VALUES (%s, %s, %s)",
        (form_value("loan_id"), form_value("fine_type"), form_value("amount")), "Fine added.")
    return redirect(url_for("fines"))


@app.route("/fines/<int:fine_id>/pay", methods=["POST"])
@login_required
def fine_pay(fine_id):
    run("UPDATE fine SET paid_date = CURRENT_DATE WHERE fine_id = %s AND paid_date IS NULL",
        (fine_id,), "Fine marked as paid.")
    return redirect(request.form.get("back") or url_for("fines"))


@app.route("/fines/<int:fine_id>/delete", methods=["POST"])
@admin_required
def fine_delete(fine_id):
    run("DELETE FROM fine WHERE fine_id = %s", (fine_id,), "Fine deleted.")
    return redirect(url_for("fines"))


# ---------------------------------------------------------------------------
# Reservations
# ---------------------------------------------------------------------------
@app.route("/reservations")
@login_required
def reservations():
    rows = query("""
        SELECT r.*, m.first_name || ' ' || m.last_name AS member, b.title,
               (SELECT COUNT(*) FROM book_copy c WHERE c.isbn = r.isbn
                                                  AND c.status = 'AVAILABLE') AS available
        FROM reservation r JOIN member m ON m.member_id = r.member_id
        JOIN book b ON b.isbn = r.isbn
        ORDER BY (r.status IN ('WAITING', 'READY')) DESC, r.reservation_date DESC""")
    members_ = options("SELECT member_id AS id, first_name || ' ' || last_name AS name "
                       "FROM member WHERE status = 'ACTIVE' ORDER BY last_name, first_name")
    books_ = options("SELECT isbn AS id, title AS name FROM book ORDER BY title")
    return render_template("reservations.html", reservations=rows,
                           members=members_, books=books_)


@app.route("/reservations/new", methods=["POST"])
@login_required
def reservation_new():
    run("INSERT INTO reservation (member_id, isbn, expiry_date) "
        "VALUES (%s, %s, CURRENT_DATE + 14)",
        (form_value("member_id"), form_value("isbn")), "Reservation created.")
    return redirect(url_for("reservations"))


@app.route("/reservations/<int:reservation_id>/status", methods=["POST"])
@login_required
def reservation_status(reservation_id):
    run("UPDATE reservation SET status = %s WHERE reservation_id = %s",
        (form_value("status"), reservation_id), "Reservation updated.")
    return redirect(url_for("reservations"))


@app.route("/reservations/<int:reservation_id>/delete", methods=["POST"])
@admin_required
def reservation_delete(reservation_id):
    run("DELETE FROM reservation WHERE reservation_id = %s", (reservation_id,),
        "Reservation deleted.")
    return redirect(url_for("reservations"))


# ---------------------------------------------------------------------------
# Catalogue look-up tables (authors, publishers, categories)
# Table and column names come from this fixed dictionary, never from user input.
# ---------------------------------------------------------------------------
LOOKUPS = {
    "authors": {
        "table": "author", "pk": "author_id", "title": "Authors", "singular": "author",
        "order": "last_name, first_name",
        "fields": [("first_name", "First name", "text", True),
                   ("last_name", "Last name", "text", True),
                   ("nationality", "Nationality", "text", False),
                   ("birth_year", "Birth year", "number", False)],
        "usage": "SELECT COUNT(*) AS n FROM book_author WHERE author_id = t.author_id",
    },
    "publishers": {
        "table": "publisher", "pk": "publisher_id", "title": "Publishers",
        "singular": "publisher", "order": "name",
        "fields": [("name", "Name", "text", True), ("city", "City", "text", False),
                   ("country", "Country", "text", False), ("website", "Website", "url", False)],
        "usage": "SELECT COUNT(*) AS n FROM book WHERE publisher_id = t.publisher_id",
    },
    "categories": {
        "table": "category", "pk": "category_id", "title": "Categories",
        "singular": "category", "order": "name",
        "fields": [("name", "Name", "text", True), ("description", "Description", "text", False)],
        "usage": "SELECT COUNT(*) AS n FROM book WHERE category_id = t.category_id",
    },
}


def lookup_cfg(kind):
    cfg = LOOKUPS.get(kind)
    if not cfg:
        abort(404)
    return cfg


@app.route("/catalog/<kind>")
@login_required
def lookup_list(kind):
    cfg = lookup_cfg(kind)
    rows = query(f"SELECT t.*, ({cfg['usage']}) AS books FROM {cfg['table']} t "
                 f"ORDER BY {cfg['order']}")
    return render_template("lookup_list.html", cfg=cfg, kind=kind, rows=rows)


@app.route("/catalog/<kind>/new", methods=["GET", "POST"])
@app.route("/catalog/<kind>/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def lookup_form(kind, item_id=None):
    cfg = lookup_cfg(kind)
    cols = [f[0] for f in cfg["fields"]]
    item = {}
    if item_id is not None:
        item = query(f"SELECT * FROM {cfg['table']} WHERE {cfg['pk']} = %s", (item_id,), one=True)
        if not item:
            abort(404)
    if request.method == "POST":
        values = [form_value(c) for c in cols]
        if item_id is None:
            sql = (f"INSERT INTO {cfg['table']} ({', '.join(cols)}) "
                   f"VALUES ({', '.join(['%s'] * len(cols))})")
            ok = run(sql, values, f"{cfg['singular'].capitalize()} added.")
        else:
            sql = (f"UPDATE {cfg['table']} SET {', '.join(c + ' = %s' for c in cols)} "
                   f"WHERE {cfg['pk']} = %s")
            ok = run(sql, values + [item_id], f"{cfg['singular'].capitalize()} updated.")
        if ok:
            return redirect(url_for("lookup_list", kind=kind))
        item = request.form
    return render_template("lookup_form.html", cfg=cfg, kind=kind, item=item, item_id=item_id)


@app.route("/catalog/<kind>/<int:item_id>/delete", methods=["POST"])
@admin_required
def lookup_delete(kind, item_id):
    cfg = lookup_cfg(kind)
    run(f"DELETE FROM {cfg['table']} WHERE {cfg['pk']} = %s", (item_id,),
        f"{cfg['singular'].capitalize()} deleted.")
    return redirect(url_for("lookup_list", kind=kind))


# ---------------------------------------------------------------------------
# Staff management (ADMIN only)
# ---------------------------------------------------------------------------
@app.route("/staff")
@admin_required
def staff():
    rows = query("""
        SELECT s.*, (SELECT COUNT(*) FROM loan l WHERE l.staff_id = s.staff_id) AS loans
        FROM staff s ORDER BY s.role, s.last_name""")
    return render_template("staff.html", staff=rows)


@app.route("/staff/new", methods=["GET", "POST"])
@app.route("/staff/<int:staff_id>/edit", methods=["GET", "POST"])
@admin_required
def staff_form(staff_id=None):
    person = {}
    if staff_id is not None:
        person = query("SELECT * FROM staff WHERE staff_id = %s", (staff_id,), one=True)
        if not person:
            abort(404)
    if request.method == "POST":
        password = request.form.get("password", "")
        if staff_id is None:
            if len(password) < 6:
                flash("Password must be at least 6 characters.", "error")
                return render_template("staff_form.html", person=request.form, staff_id=None)
            ok = run("INSERT INTO staff (first_name, last_name, email, username, password_hash, "
                     "role) VALUES (%s, %s, %s, %s, %s, %s)",
                     (form_value("first_name"), form_value("last_name"), form_value("email"),
                      form_value("username"), generate_password_hash(password),
                      form_value("role")), "Staff account created.")
        else:
            active = request.form.get("is_active") == "on"
            if staff_id == g.user["staff_id"] and (not active or form_value("role") != "ADMIN"):
                flash("You cannot deactivate or demote your own account.", "error")
                return redirect(url_for("staff_form", staff_id=staff_id))
            ok = run("UPDATE staff SET first_name = %s, last_name = %s, email = %s, "
                     "role = %s, is_active = %s WHERE staff_id = %s",
                     (form_value("first_name"), form_value("last_name"), form_value("email"),
                      form_value("role"), active, staff_id), "Staff account updated.")
            if ok and password:
                if len(password) < 6:
                    flash("Password not changed: it must be at least 6 characters.", "error")
                else:
                    run("UPDATE staff SET password_hash = %s WHERE staff_id = %s",
                        (generate_password_hash(password), staff_id), "Password changed.")
        if ok:
            return redirect(url_for("staff"))
        person = request.form
    return render_template("staff_form.html", person=person, staff_id=staff_id)


@app.route("/staff/<int:staff_id>/delete", methods=["POST"])
@admin_required
def staff_delete(staff_id):
    if staff_id == g.user["staff_id"]:
        flash("You cannot delete your own account.", "error")
    else:
        run("DELETE FROM staff WHERE staff_id = %s", (staff_id,), "Staff account deleted.")
    return redirect(url_for("staff"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=True)
