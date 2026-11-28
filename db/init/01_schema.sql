-- =====================================================================
--  CMPE341 - Library Management System
--  01_schema.sql : final tables (relations) with constraints
--  Target DBMS   : PostgreSQL 16
-- =====================================================================

DROP TABLE IF EXISTS fine, reservation, loan, book_author, book_copy, book,
                     author, category, publisher, member, staff CASCADE;

-- ---------------------------------------------------------------------
-- STAFF : library employees who log in to the web application.
--         role = ADMIN (full rights) or LIBRARIAN (standard user)
-- ---------------------------------------------------------------------
CREATE TABLE staff (
    staff_id       SERIAL       PRIMARY KEY,
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    email          VARCHAR(100) NOT NULL UNIQUE,
    username       VARCHAR(30)  NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    role           VARCHAR(10)  NOT NULL DEFAULT 'LIBRARIAN'
                   CHECK (role IN ('ADMIN', 'LIBRARIAN')),
    hire_date      DATE         NOT NULL DEFAULT CURRENT_DATE,
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE
);

-- ---------------------------------------------------------------------
-- MEMBER : people who borrow books
-- ---------------------------------------------------------------------
CREATE TABLE member (
    member_id        SERIAL       PRIMARY KEY,
    first_name       VARCHAR(50)  NOT NULL,
    last_name        VARCHAR(50)  NOT NULL,
    email            VARCHAR(100) NOT NULL UNIQUE,
    phone            VARCHAR(20),
    address          VARCHAR(200),
    member_type      VARCHAR(10)  NOT NULL DEFAULT 'STUDENT'
                     CHECK (member_type IN ('STUDENT', 'ACADEMIC', 'PUBLIC')),
    max_loans        SMALLINT     NOT NULL DEFAULT 3
                     CHECK (max_loans BETWEEN 1 AND 20),
    membership_date  DATE         NOT NULL DEFAULT CURRENT_DATE,
    status           VARCHAR(10)  NOT NULL DEFAULT 'ACTIVE'
                     CHECK (status IN ('ACTIVE', 'SUSPENDED', 'EXPIRED'))
);

-- ---------------------------------------------------------------------
-- PUBLISHER, CATEGORY, AUTHOR : catalogue look-up entities
-- ---------------------------------------------------------------------
CREATE TABLE publisher (
    publisher_id  SERIAL       PRIMARY KEY,
    name          VARCHAR(100) NOT NULL UNIQUE,
    city          VARCHAR(50),
    country       VARCHAR(50),
    website       VARCHAR(150)
);

CREATE TABLE category (
    category_id  SERIAL      PRIMARY KEY,
    name         VARCHAR(50) NOT NULL UNIQUE,
    description  VARCHAR(255)
);

CREATE TABLE author (
    author_id    SERIAL      PRIMARY KEY,
    first_name   VARCHAR(50) NOT NULL,
    last_name    VARCHAR(50) NOT NULL,
    nationality  VARCHAR(50),
    birth_year   SMALLINT    CHECK (birth_year BETWEEN 1000 AND 2100)
);

-- ---------------------------------------------------------------------
-- BOOK : a title (identified by its ISBN-13)
-- ---------------------------------------------------------------------
CREATE TABLE book (
    isbn              CHAR(13)     PRIMARY KEY
                      CHECK (isbn ~ '^[0-9]{13}$'),
    title             VARCHAR(200) NOT NULL,
    publication_year  SMALLINT     CHECK (publication_year BETWEEN 1450 AND 2100),
    edition           SMALLINT     NOT NULL DEFAULT 1 CHECK (edition >= 1),
    page_count        SMALLINT     CHECK (page_count > 0),
    language          VARCHAR(30)  NOT NULL DEFAULT 'English',
    publisher_id      INTEGER      NOT NULL
                      REFERENCES publisher (publisher_id)
                      ON UPDATE CASCADE ON DELETE RESTRICT,
    category_id       INTEGER      NOT NULL
                      REFERENCES category (category_id)
                      ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- BOOK_AUTHOR : M:N relationship WRITES between BOOK and AUTHOR
-- ---------------------------------------------------------------------
CREATE TABLE book_author (
    isbn          CHAR(13) NOT NULL
                  REFERENCES book (isbn) ON UPDATE CASCADE ON DELETE CASCADE,
    author_id     INTEGER  NOT NULL
                  REFERENCES author (author_id) ON UPDATE CASCADE ON DELETE CASCADE,
    author_order  SMALLINT NOT NULL DEFAULT 1 CHECK (author_order >= 1),
    PRIMARY KEY (isbn, author_id)
);

-- ---------------------------------------------------------------------
-- BOOK_COPY : a physical copy of a book on the shelves
-- ---------------------------------------------------------------------
CREATE TABLE book_copy (
    copy_id           SERIAL      PRIMARY KEY,
    isbn              CHAR(13)    NOT NULL
                      REFERENCES book (isbn) ON UPDATE CASCADE ON DELETE CASCADE,
    barcode           VARCHAR(20) NOT NULL UNIQUE,
    shelf_location    VARCHAR(20) NOT NULL,
    acquisition_date  DATE        NOT NULL DEFAULT CURRENT_DATE,
    condition         VARCHAR(10) NOT NULL DEFAULT 'GOOD'
                      CHECK (condition IN ('NEW', 'GOOD', 'WORN', 'DAMAGED')),
    status            VARCHAR(10) NOT NULL DEFAULT 'AVAILABLE'
                      CHECK (status IN ('AVAILABLE', 'ON_LOAN', 'LOST', 'REPAIR'))
);

-- ---------------------------------------------------------------------
-- LOAN : a member borrows a copy; processed by a staff member
-- ---------------------------------------------------------------------
CREATE TABLE loan (
    loan_id      SERIAL  PRIMARY KEY,
    copy_id      INTEGER NOT NULL
                 REFERENCES book_copy (copy_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    member_id    INTEGER NOT NULL
                 REFERENCES member (member_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    staff_id     INTEGER
                 REFERENCES staff (staff_id) ON UPDATE CASCADE ON DELETE SET NULL,
    loan_date    DATE    NOT NULL DEFAULT CURRENT_DATE,
    due_date     DATE    NOT NULL,
    return_date  DATE,
    CONSTRAINT chk_loan_due    CHECK (due_date > loan_date),
    CONSTRAINT chk_loan_return CHECK (return_date IS NULL OR return_date >= loan_date)
);

-- A copy can be in at most ONE open (not yet returned) loan at a time
CREATE UNIQUE INDEX ux_loan_one_open_per_copy
    ON loan (copy_id) WHERE return_date IS NULL;

-- ---------------------------------------------------------------------
-- RESERVATION : a member reserves a title (not a specific copy)
-- ---------------------------------------------------------------------
CREATE TABLE reservation (
    reservation_id    SERIAL      PRIMARY KEY,
    member_id         INTEGER     NOT NULL
                      REFERENCES member (member_id) ON UPDATE CASCADE ON DELETE CASCADE,
    isbn              CHAR(13)    NOT NULL
                      REFERENCES book (isbn) ON UPDATE CASCADE ON DELETE CASCADE,
    reservation_date  DATE        NOT NULL DEFAULT CURRENT_DATE,
    expiry_date       DATE        NOT NULL,
    status            VARCHAR(10) NOT NULL DEFAULT 'WAITING'
                      CHECK (status IN ('WAITING', 'READY', 'FULFILLED', 'CANCELLED')),
    CONSTRAINT chk_res_dates CHECK (expiry_date > reservation_date)
);

-- A member may have only one open reservation for the same title
CREATE UNIQUE INDEX ux_reservation_open
    ON reservation (member_id, isbn) WHERE status IN ('WAITING', 'READY');

-- ---------------------------------------------------------------------
-- FINE : penalty generated by a loan (late return, damage, loss)
-- ---------------------------------------------------------------------
CREATE TABLE fine (
    fine_id     SERIAL        PRIMARY KEY,
    loan_id     INTEGER       NOT NULL
                REFERENCES loan (loan_id) ON UPDATE CASCADE ON DELETE CASCADE,
    fine_type   VARCHAR(10)   NOT NULL DEFAULT 'LATE'
                CHECK (fine_type IN ('LATE', 'DAMAGE', 'LOST')),
    amount      NUMERIC(8, 2) NOT NULL CHECK (amount > 0),
    issue_date  DATE          NOT NULL DEFAULT CURRENT_DATE,
    paid_date   DATE,
    CONSTRAINT chk_fine_paid CHECK (paid_date IS NULL OR paid_date >= issue_date)
);

-- ---------------------------------------------------------------------
-- Helpful indexes on foreign keys used in joins
-- ---------------------------------------------------------------------
CREATE INDEX ix_book_publisher   ON book (publisher_id);
CREATE INDEX ix_book_category    ON book (category_id);
CREATE INDEX ix_copy_isbn        ON book_copy (isbn);
CREATE INDEX ix_loan_member      ON loan (member_id);
CREATE INDEX ix_reservation_isbn ON reservation (isbn);
CREATE INDEX ix_fine_loan        ON fine (loan_id);

-- ---------------------------------------------------------------------
-- Business rules enforced in the database with triggers
-- ---------------------------------------------------------------------

-- (1) Before a loan is opened: the copy must be AVAILABLE, the member must
--     be ACTIVE and must not exceed his/her max_loans limit.
CREATE OR REPLACE FUNCTION trg_loan_before_insert() RETURNS TRIGGER AS $$
DECLARE
    v_copy_status   VARCHAR(10);
    v_member_status VARCHAR(10);
    v_max_loans     SMALLINT;
    v_open_loans    INTEGER;
BEGIN
    SELECT status INTO v_copy_status FROM book_copy WHERE copy_id = NEW.copy_id;
    IF v_copy_status IS DISTINCT FROM 'AVAILABLE' THEN
        RAISE EXCEPTION 'Copy % is not available (status: %)', NEW.copy_id, v_copy_status;
    END IF;

    SELECT status, max_loans INTO v_member_status, v_max_loans
      FROM member WHERE member_id = NEW.member_id;
    IF v_member_status IS DISTINCT FROM 'ACTIVE' THEN
        RAISE EXCEPTION 'Member % is not active (status: %)', NEW.member_id, v_member_status;
    END IF;

    SELECT COUNT(*) INTO v_open_loans
      FROM loan WHERE member_id = NEW.member_id AND return_date IS NULL;
    IF v_open_loans >= v_max_loans THEN
        RAISE EXCEPTION 'Member % already has % open loans (limit %)',
                        NEW.member_id, v_open_loans, v_max_loans;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER loan_before_insert
    BEFORE INSERT ON loan
    FOR EACH ROW EXECUTE FUNCTION trg_loan_before_insert();

-- (2) Keep book_copy.status in sync with loans.
CREATE OR REPLACE FUNCTION trg_loan_sync_copy() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' AND NEW.return_date IS NULL THEN
        UPDATE book_copy SET status = 'ON_LOAN' WHERE copy_id = NEW.copy_id;
    ELSIF TG_OP = 'UPDATE' AND OLD.return_date IS NULL AND NEW.return_date IS NOT NULL THEN
        UPDATE book_copy SET status = 'AVAILABLE'
         WHERE copy_id = NEW.copy_id AND status = 'ON_LOAN';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER loan_sync_copy
    AFTER INSERT OR UPDATE OF return_date ON loan
    FOR EACH ROW EXECUTE FUNCTION trg_loan_sync_copy();

-- (3) When a book is returned late, a LATE fine is created automatically
--     (5.00 TL per overdue day).
CREATE OR REPLACE FUNCTION trg_loan_late_fine() RETURNS TRIGGER AS $$
BEGIN
    IF OLD.return_date IS NULL AND NEW.return_date IS NOT NULL
       AND NEW.return_date > NEW.due_date THEN
        INSERT INTO fine (loan_id, fine_type, amount, issue_date)
        VALUES (NEW.loan_id, 'LATE', (NEW.return_date - NEW.due_date) * 5.00, NEW.return_date);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER loan_late_fine
    AFTER UPDATE OF return_date ON loan
    FOR EACH ROW EXECUTE FUNCTION trg_loan_late_fine();
