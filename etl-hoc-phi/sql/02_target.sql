CREATE DATABASE IF NOT EXISTS etl_report
CHARACTER SET utf8mb4;

USE etl_report;

CREATE TABLE IF NOT EXISTS students (
    student_id VARCHAR(20) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    birth_date DATE NOT NULL,
    PRIMARY KEY (student_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
    payment_id VARCHAR(20) NOT NULL,
    student_id VARCHAR(20) NOT NULL,
    paid_date DATE NOT NULL,
    amount_vnd DECIMAL(15, 0) NOT NULL,
    PRIMARY KEY (payment_id),
    CONSTRAINT fk_payments_students
        FOREIGN KEY (student_id)
        REFERENCES students(student_id)
) ENGINE=InnoDB;