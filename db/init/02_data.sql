-- =====================================================================
--  CMPE341 - Library Management System
--  02_data.sql : sample data (at least 3 records per table)
--  Rows are inserted in order, so SERIAL ids start at 1 for each table.
-- =====================================================================

-- STAFF -----------------------------------------------------------------
-- Test accounts:  admin / admin123   (ADMIN)
--                 librarian / librarian123   (LIBRARIAN)
-- Passwords are stored as salted scrypt hashes (werkzeug.security).
INSERT INTO staff (first_name, last_name, email, username, password_hash, role, hire_date) VALUES
('Ali',   'Yılmaz', 'ali.yilmaz@library.example',  'admin',
 'scrypt:32768:8:1$lQK6hYCsFrZngJzk$8f92bfc348b5f3ebebbf5e19dc65d2a660dfd0bbeb222eaf0359fa147093e7cb89969dde7c41d091c85d6bf34673277082a129691b0a30440a8dabd92546f48c',
 'ADMIN', '2021-02-01'),
('Fatma', 'Kara',   'fatma.kara@library.example',  'librarian',
 'scrypt:32768:8:1$lG9EVM6NCpnnAP9j$862093b69f46ac5d8f8a38d4aab6dada5e7a506e4bb184735309971ee3bdd894846c2048eed70abd50626a3dceb1f563d6a9ecd7e502dfeb2003acd4ff493486',
 'LIBRARIAN', '2022-09-12'),
('Emre',  'Doğan',  'emre.dogan@library.example',  'librarian2',
 'scrypt:32768:8:1$rNVt0IYFWeIZVKOX$540cc94f70501bd47656cc5632f8bc2f6a1c51885ac2991ca658823ce061a1fbf8d43d95e681ff950eb25dd283d34beae59e45e25ce902bace94c65e51f908ae',
 'LIBRARIAN', '2024-03-04');

-- MEMBER ----------------------------------------------------------------
INSERT INTO member (first_name, last_name, email, phone, address, member_type, max_loans, membership_date) VALUES
('Ahmet',  'Kaya',    'ahmet.kaya@student.example',  '0532 111 2233', 'Çankaya, Ankara',   'STUDENT',  3,  '2024-09-20'),
('Zeynep', 'Demir',   'zeynep.demir@student.example','0533 222 3344', 'Yenimahalle, Ankara','STUDENT', 3,  '2024-10-02'),
('Elif',   'Şahin',   'elif.sahin@uni.example',      '0312 586 8000', 'İncek, Ankara',     'ACADEMIC', 10, '2023-02-15'),
('Burak',  'Çelik',   'burak.celik@student.example', '0535 444 5566', 'Etimesgut, Ankara', 'STUDENT',  3,  '2025-09-18'),
('Ayşe',   'Arslan',  'ayse.arslan@mail.example',    '0536 555 6677', 'Keçiören, Ankara',  'PUBLIC',   2,  '2025-01-07'),
('Can',    'Öztürk',  'can.ozturk@student.example',  '0537 666 7788', 'Gölbaşı, Ankara',   'STUDENT',  3,  '2023-10-11'),
('Deniz',  'Aydın',   'deniz.aydin@uni.example',     '0312 586 8100', 'Çayyolu, Ankara',   'ACADEMIC', 10, '2022-09-01'),
('Selin',  'Koç',     'selin.koc@student.example',   '0538 777 8899', 'Eryaman, Ankara',   'STUDENT',  3,  '2026-09-25');

-- PUBLISHER -------------------------------------------------------------
INSERT INTO publisher (name, city, country, website) VALUES
('Pearson',              'London',    'United Kingdom', 'https://www.pearson.com'),
('McGraw-Hill',          'New York',  'USA',            'https://www.mheducation.com'),
('Addison-Wesley',       'Boston',    'USA',            'https://www.informit.com'),
('MIT Press',            'Cambridge', 'USA',            'https://mitpress.mit.edu'),
('Penguin Books',        'London',    'United Kingdom', 'https://www.penguin.co.uk'),
('Yapı Kredi Yayınları', 'İstanbul',  'Türkiye',        'https://www.yapikrediyayinlari.com.tr'),
('İletişim Yayınları',   'İstanbul',  'Türkiye',        'https://www.iletisim.com.tr'),
('Harper',               'New York',  'USA',            'https://www.harpercollins.com'),
('Bantam Books',         'New York',  'USA',            NULL),
('Prentice Hall',        'Upper Saddle River', 'USA',   NULL);

-- CATEGORY --------------------------------------------------------------
INSERT INTO category (name, description) VALUES
('Computer Science',     'Algorithms, databases, theory of computation'),
('Software Engineering', 'Software design, development practices and patterns'),
('Literature',           'Novels and literary works'),
('History',              'World and human history'),
('Science',              'Popular and natural science');

-- AUTHOR ----------------------------------------------------------------
INSERT INTO author (first_name, last_name, nationality, birth_year) VALUES
('Ramez',     'Elmasri',     'American', 1950),  -- 1
('Shamkant',  'Navathe',     'American', 1946),  -- 2
('Abraham',   'Silberschatz','American', 1947),  -- 3
('Henry',     'Korth',       'American', 1953),  -- 4
('S.',        'Sudarshan',   'Indian',   1966),  -- 5
('Robert C.', 'Martin',      'American', 1952),  -- 6
('Thomas H.', 'Cormen',      'American', 1956),  -- 7
('Charles E.','Leiserson',   'American', 1953),  -- 8
('Ronald L.', 'Rivest',      'American', 1947),  -- 9
('Clifford',  'Stein',       'American', 1965),  -- 10
('George',    'Orwell',      'British',  1903),  -- 11
('Sabahattin','Ali',         'Turkish',  1907),  -- 12
('Yuval Noah','Harari',      'Israeli',  1976),  -- 13
('Stephen',   'Hawking',     'British',  1942),  -- 14
('Oğuz',      'Atay',        'Turkish',  1934),  -- 15
('Andrew',    'Hunt',        'American', 1964),  -- 16
('David',     'Thomas',      'British',  1956),  -- 17
('Erich',     'Gamma',       'Swiss',    1961),  -- 18
('Richard',   'Helm',        'Australian',1960), -- 19
('Ralph',     'Johnson',     'American', 1955),  -- 20
('John',      'Vlissides',   'American', 1961);  -- 21

-- BOOK ------------------------------------------------------------------
INSERT INTO book (isbn, title, publication_year, edition, page_count, language, publisher_id, category_id) VALUES
('9780133970777', 'Fundamentals of Database Systems',             2016, 7, 1280, 'English', 1, 1),
('9780078022159', 'Database System Concepts',                      2019, 7, 1376, 'English', 2, 1),
('9780132350884', 'Clean Code',                                    2008, 1,  464, 'English', 10, 2),
('9780262046305', 'Introduction to Algorithms',                    2022, 4, 1312, 'English', 4, 1),
('9780451524935', '1984',                                          1961, 1,  328, 'English', 5, 3),
('9789753638029', 'Kürk Mantolu Madonna',                          1998, 1,  160, 'Turkish', 6, 3),
('9780062316097', 'Sapiens: A Brief History of Humankind',         2015, 1,  464, 'English', 8, 4),
('9780553380163', 'A Brief History of Time',                       1998, 1,  212, 'English', 9, 5),
('9789754700114', 'Tutunamayanlar',                                1984, 1,  724, 'Turkish', 7, 3),
('9780135957059', 'The Pragmatic Programmer',                      2019, 2,  352, 'English', 3, 2),
('9780201633610', 'Design Patterns: Elements of Reusable Object-Oriented Software', 1994, 1, 395, 'English', 3, 2);

-- BOOK_AUTHOR -----------------------------------------------------------
INSERT INTO book_author (isbn, author_id, author_order) VALUES
('9780133970777', 1, 1), ('9780133970777', 2, 2),
('9780078022159', 3, 1), ('9780078022159', 4, 2), ('9780078022159', 5, 3),
('9780132350884', 6, 1),
('9780262046305', 7, 1), ('9780262046305', 8, 2), ('9780262046305', 9, 3), ('9780262046305', 10, 4),
('9780451524935', 11, 1),
('9789753638029', 12, 1),
('9780062316097', 13, 1),
('9780553380163', 14, 1),
('9789754700114', 15, 1),
('9780135957059', 16, 1), ('9780135957059', 17, 2),
('9780201633610', 18, 1), ('9780201633610', 19, 2), ('9780201633610', 20, 3), ('9780201633610', 21, 4);

-- BOOK_COPY -------------------------------------------------------------
INSERT INTO book_copy (isbn, barcode, shelf_location, acquisition_date, condition) VALUES
('9780133970777', 'BC-0001', 'CS-A1',  '2023-01-10', 'GOOD'),   -- 1
('9780133970777', 'BC-0002', 'CS-A1',  '2023-01-10', 'GOOD'),   -- 2
('9780133970777', 'BC-0003', 'CS-A1',  '2024-02-05', 'NEW'),    -- 3
('9780078022159', 'BC-0004', 'CS-A2',  '2023-03-14', 'GOOD'),   -- 4
('9780078022159', 'BC-0005', 'CS-A2',  '2024-02-05', 'NEW'),    -- 5
('9780132350884', 'BC-0006', 'SE-B1',  '2022-11-20', 'WORN'),   -- 6
('9780132350884', 'BC-0007', 'SE-B1',  '2025-09-01', 'NEW'),    -- 7
('9780262046305', 'BC-0008', 'CS-A3',  '2023-06-30', 'GOOD'),   -- 8
('9780451524935', 'BC-0009', 'LIT-C1', '2021-05-12', 'WORN'),   -- 9
('9780451524935', 'BC-0010', 'LIT-C1', '2024-10-01', 'GOOD'),   -- 10
('9789753638029', 'BC-0011', 'LIT-C2', '2022-01-17', 'GOOD'),   -- 11
('9789753638029', 'BC-0012', 'LIT-C2', '2025-02-20', 'NEW'),    -- 12
('9780062316097', 'BC-0013', 'HIS-D1', '2023-08-08', 'GOOD'),   -- 13
('9780553380163', 'BC-0014', 'SCI-E1', '2022-04-04', 'GOOD'),   -- 14
('9789754700114', 'BC-0015', 'LIT-C2', '2023-12-01', 'GOOD'),   -- 15
('9780135957059', 'BC-0016', 'SE-B2',  '2025-09-01', 'NEW'),    -- 16
('9780201633610', 'BC-0017', 'SE-B2',  '2021-03-03', 'WORN'),   -- 17
('9780262046305', 'BC-0018', 'CS-A3',  '2025-09-01', 'NEW');    -- 18

-- LOAN ------------------------------------------------------------------
-- Returned (historical) loans
INSERT INTO loan (copy_id, member_id, staff_id, loan_date, due_date, return_date) VALUES
( 1, 1, 2, '2026-09-15', '2026-09-29', '2026-09-27'),  -- 1
( 9, 2, 2, '2026-09-20', '2026-10-04', '2026-10-10'),  -- 2  (6 days late)
( 6, 3, 3, '2026-09-25', '2026-10-25', '2026-10-20'),  -- 3
( 4, 4, 2, '2026-10-01', '2026-10-15', '2026-10-22'),  -- 4  (7 days late)
(11, 5, 3, '2026-10-05', '2026-10-19', '2026-10-18'),  -- 5
(13, 1, 2, '2026-10-10', '2026-10-24', '2026-10-30'),  -- 6  (6 days late)
( 2, 8, 3, '2026-10-12', '2026-10-26', '2026-10-25'),  -- 7
(17, 6, 2, '2026-09-01', '2026-09-15', '2026-09-20'),  -- 8  (5 days late, damaged)
(15, 3, 2, '2026-10-01', '2026-10-31', '2026-10-28'),  -- 9
(18, 7, 3, '2026-09-10', '2026-10-10', '2026-10-08');  -- 10

-- Open (not yet returned) loans; the trigger marks these copies ON_LOAN
INSERT INTO loan (copy_id, member_id, staff_id, loan_date, due_date, return_date) VALUES
( 3, 2, 2, '2026-11-02', '2026-11-16', NULL),  -- 11
( 7, 3, 3, '2026-11-05', '2026-12-05', NULL),  -- 12
(10, 4, 2, '2026-11-08', '2026-11-22', NULL),  -- 13
(14, 7, 3, '2026-10-10', '2026-11-09', NULL),  -- 14
( 8, 1, 2, '2026-11-12', '2026-11-26', NULL),  -- 15
(12, 8, 3, '2026-11-14', '2026-11-28', NULL),  -- 16
(16, 7, 2, '2026-11-15', '2026-12-15', NULL),  -- 17
( 5, 5, 3, '2026-11-03', '2026-11-17', NULL);  -- 18

-- FINE ------------------------------------------------------------------
INSERT INTO fine (loan_id, fine_type, amount, issue_date, paid_date) VALUES
(2, 'LATE',    30.00, '2026-10-10', '2026-10-12'),
(4, 'LATE',    35.00, '2026-10-22', NULL),
(6, 'LATE',    30.00, '2026-10-30', NULL),
(8, 'LATE',    25.00, '2026-09-20', NULL),
(8, 'DAMAGE', 150.00, '2026-09-20', NULL);

-- RESERVATION -----------------------------------------------------------
INSERT INTO reservation (member_id, isbn, reservation_date, expiry_date, status) VALUES
(2, '9780553380163', '2026-11-12', '2026-11-26', 'WAITING'),
(1, '9780135957059', '2026-11-16', '2026-11-30', 'WAITING'),
(8, '9780451524935', '2026-10-01', '2026-10-15', 'FULFILLED'),
(5, '9780062316097', '2026-10-20', '2026-11-03', 'CANCELLED'),
(4, '9780133970777', '2026-11-15', '2026-11-29', 'READY');

-- Later state changes ---------------------------------------------------
-- Copy 17 was damaged during loan 8 and sent to repair;
-- member 6 was suspended because of unpaid fines.
UPDATE book_copy SET condition = 'DAMAGED', status = 'REPAIR' WHERE copy_id = 17;
UPDATE member    SET status = 'SUSPENDED' WHERE member_id = 6;
