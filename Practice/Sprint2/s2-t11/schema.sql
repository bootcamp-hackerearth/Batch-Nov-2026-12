CREATE DATABASE library_db;

USE library_db;

CREATE TABLE books (
    book_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    author VARCHAR(100) NOT NULL,
    isbn VARCHAR(13) NOT NULL UNIQUE,
    published_year INT
);

CREATE TABLE members (
    member_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(15)
);

CREATE TABLE loans (
    loan_id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT NOT NULL,
    member_id INT NOT NULL,
    loan_date DATE NOT NULL,
    due_date DATE NOT NULL,
    return_date DATE,

    CONSTRAINT fk_loan_book
        FOREIGN KEY (book_id)
        REFERENCES books(book_id),

    CONSTRAINT fk_loan_member
        FOREIGN KEY (member_id)
        REFERENCES members(member_id)
);

ALTER TABLE books
ADD CONSTRAINT chk_published_year
CHECK (
    published_year IS NULL OR
    published_year BETWEEN 1000 AND 2026
);

ALTER TABLE members
ADD CONSTRAINT chk_member_name
CHECK (TRIM(name) <> '');

ALTER TABLE loans
ADD CONSTRAINT chk_due_date
CHECK (due_date >= loan_date);

ALTER TABLE loans
ADD CONSTRAINT chk_return_date
CHECK (
    return_date IS NULL OR
    return_date >= loan_date
);

INSERT INTO books (title, author, isbn, published_year)
VALUES
('Python Crash Course', 'Eric Matthes', '9781593279288', 2019),
('Database System Concepts', 'Abraham Silberschatz', '9780078022159', 2019),
('Fluent Python', 'Luciano Ramalho', '9781492056355', 2022);

INSERT INTO members (name, email, phone)
VALUES
('Rahul', 'rahul@example.com', '9876543210'),
('Arun', 'arun@example.com', '9876543211');

INSERT INTO loans (book_id, member_id, loan_date, due_date)
VALUES
(1, 1, '2026-12-01', '2026-12-15'),
(2, 2, '2026-12-02', '2026-12-16');

-- INSERT INTO books (title, author, isbn, published_year)
-- VALUES ('Another Python Book', 'Author A',
--         '9781593279288', 2020);

-- INSERT INTO members (name, email)
-- VALUES ('John', 'rahul@example.com');

-- (book_id, member_id, loan_date, due_date)
-- VALUES
-- (999, 1, '2026-12-01', '2026-12-15');