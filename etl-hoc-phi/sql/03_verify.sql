USE etl_report;

-- Đếm số dòng trong hai bảng đích
SELECT 'students' AS table_name, COUNT(*) AS row_count
FROM students;

SELECT 'payments' AS table_name, COUNT(*) AS row_count
FROM payments;

-- Kiểm tra giao dịch của SV001
SELECT
    s.student_id,
    s.full_name,
    p.payment_id,
    p.paid_date,
    p.amount_vnd
FROM students s
JOIN payments p
    ON s.student_id = p.student_id
WHERE s.student_id = 'SV001'
ORDER BY p.payment_id;

-- Tính tổng học phí của SV001
SELECT
    student_id,
    COUNT(*) AS payment_count,
    COALESCE(SUM(amount_vnd), 0) AS total_amount_vnd
FROM payments
WHERE student_id = 'SV001'
GROUP BY student_id;

-- Kiểm tra khóa giao dịch bị trùng
SELECT
    payment_id,
    COUNT(*) AS duplicate_count
FROM payments
GROUP BY payment_id
HAVING COUNT(*) > 1;