-- =====================================================================
--  CMPE341 - Library Management System
--  queries.sql : example queries used in the report (Chapter 5)
-- =====================================================================

-- Q1 (JOIN) -----------------------------------------------------------
-- Currently borrowed books: who has which book, which librarian issued it,
-- when it is due and how many days it is overdue.
SELECT  l.loan_id,
        m.first_name || ' ' || m.last_name           AS member_name,
        b.title,
        c.barcode,
        s.first_name || ' ' || s.last_name           AS issued_by,
        l.loan_date,
        l.due_date,
        GREATEST(CURRENT_DATE - l.due_date, 0)       AS days_overdue
FROM    loan l
        JOIN member    m ON m.member_id = l.member_id
        JOIN book_copy c ON c.copy_id   = l.copy_id
        JOIN book      b ON b.isbn      = c.isbn
        LEFT JOIN staff s ON s.staff_id = l.staff_id
WHERE   l.return_date IS NULL
ORDER BY days_overdue DESC, l.due_date;

-- Q2 (GROUP BY + HAVING + ORDER BY) -----------------------------------
-- Loan statistics per category: number of loans, number of distinct
-- borrowers and average loan length; only categories with >= 3 loans.
SELECT  cat.name                                    AS category,
        COUNT(l.loan_id)                            AS total_loans,
        COUNT(DISTINCT l.member_id)                 AS distinct_members,
        ROUND(AVG(COALESCE(l.return_date, CURRENT_DATE) - l.loan_date), 1)
                                                    AS avg_loan_days
FROM    category cat
        JOIN book      b ON b.category_id = cat.category_id
        JOIN book_copy c ON c.isbn        = b.isbn
        JOIN loan      l ON l.copy_id     = c.copy_id
GROUP BY cat.name
HAVING  COUNT(l.loan_id) >= 3
ORDER BY total_loans DESC, category;

-- Q3 (SUBQUERY) -------------------------------------------------------
-- Members who borrowed more books than the average member
-- (nested subquery in HAVING + derived table in FROM).
SELECT  m.member_id,
        m.first_name || ' ' || m.last_name AS member_name,
        m.member_type,
        COUNT(l.loan_id)                   AS loan_count
FROM    member m
        JOIN loan l ON l.member_id = m.member_id
GROUP BY m.member_id, m.first_name, m.last_name, m.member_type
HAVING  COUNT(l.loan_id) > (SELECT AVG(cnt)
                              FROM (SELECT COUNT(*) AS cnt
                                      FROM loan
                                     GROUP BY member_id) AS per_member)
ORDER BY loan_count DESC, member_name;

-- Q4 (correlated SUBQUERY with NOT EXISTS) ----------------------------
-- Titles for which no copy is available on the shelf right now,
-- together with the number of members waiting for them.
SELECT  b.isbn,
        b.title,
        (SELECT COUNT(*) FROM book_copy c WHERE c.isbn = b.isbn) AS total_copies,
        (SELECT COUNT(*) FROM reservation r
          WHERE r.isbn = b.isbn AND r.status = 'WAITING')         AS waiting_reservations
FROM    book b
WHERE   NOT EXISTS (SELECT 1 FROM book_copy c
                     WHERE c.isbn = b.isbn AND c.status = 'AVAILABLE')
ORDER BY waiting_reservations DESC, b.title;

-- Q5 (JOIN + GROUP BY + ORDER BY) -------------------------------------
-- Members with unpaid fines and their total debt.
SELECT  m.first_name || ' ' || m.last_name AS member_name,
        m.status,
        COUNT(f.fine_id)                   AS unpaid_fines,
        SUM(f.amount)                      AS total_debt_tl
FROM    fine f
        JOIN loan   l ON l.loan_id   = f.loan_id
        JOIN member m ON m.member_id = l.member_id
WHERE   f.paid_date IS NULL
GROUP BY m.member_id, m.first_name, m.last_name, m.status
ORDER BY total_debt_tl DESC;

-- Q6 (M:N JOIN + STRING_AGG) ------------------------------------------
-- Catalogue view: every book with its authors (in order), publisher,
-- category and number of available copies.
SELECT  b.title,
        STRING_AGG(a.first_name || ' ' || a.last_name, ', ' ORDER BY ba.author_order) AS authors,
        p.name   AS publisher,
        cat.name AS category,
        (SELECT COUNT(*) FROM book_copy c
          WHERE c.isbn = b.isbn AND c.status = 'AVAILABLE') AS available_copies
FROM    book b
        JOIN publisher   p   ON p.publisher_id  = b.publisher_id
        JOIN category    cat ON cat.category_id = b.category_id
        JOIN book_author ba  ON ba.isbn         = b.isbn
        JOIN author      a   ON a.author_id     = ba.author_id
GROUP BY b.isbn, b.title, p.name, cat.name
ORDER BY cat.name, b.title;
