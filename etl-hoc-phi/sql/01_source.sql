-- Bo du lieu gia lap cua TV1. Chay tren co so du lieu nguon cua demo.
CREATE DATABASE IF NOT EXISTS finance_source CHARACTER SET utf8mb4;
USE finance_source;

CREATE TABLE IF NOT EXISTS payments_raw (
    source_row INT UNSIGNED NOT NULL PRIMARY KEY,
    ma_gd VARCHAR(64) NOT NULL,
    ma_sv VARCHAR(64) NOT NULL,
    ngay_thu VARCHAR(32) NOT NULL,
    so_tien VARCHAR(64) NOT NULL
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

INSERT INTO payments_raw (source_row, ma_gd, ma_sv, ngay_thu, so_tien)
VALUES
  (1, 'GD001', 'SV001', '15/09/2026', '500000'),
  (2, 'GD002', 'SV001', '20/09/2026', '300000'),
  (3, 'GD003', 'SV002', '16/09/2026', '1200000'),
  (4, 'GD004', 'SV003', '18/09/2026', '750000'),
  (5, 'GD005', 'SV004', '21/09/2026', '500000'),
  (6, 'GD001', 'SV001', '15/09/2026', '500000'),
  (7, 'GD006', 'SV002', '17/09/2026', '-100000'),
  (8, 'GD007', 'SV003', '31/02/2026', '400000'),
  (9, 'GD008', 'SV999', '18/09/2026', '350000'),
  (10, 'GD009', 'SV007', '2026-09-09', '290000'),
  (11, 'GD010', 'SV008', '2026-09-10', '300000'),
  (12, 'GD011', 'SV009', '2026-09-11', '310000'),
  (13, 'GD012', 'SV010', '2026-09-12', '320000'),
  (14, 'GD013', 'SV011', '2026-09-13', '330000'),
  (15, 'GD014', 'SV012', '2026-09-14', '340000'),
  (16, 'GD015', 'SV013', '2026-09-15', '350000'),
  (17, 'GD016', 'SV014', '2026-09-16', '360000'),
  (18, 'GD017', 'SV015', '2026-09-17', '370000'),
  (19, 'GD018', 'SV016', '2026-09-18', '380000'),
  (20, 'GD019', 'SV017', '2026-09-19', '390000'),
  (21, 'GD020', 'SV018', '2026-09-20', '400000'),
  (22, 'GD021', 'SV019', '2026-09-21', '410000'),
  (23, 'GD022', 'SV020', '2026-09-22', '420000'),
  (24, 'GD023', 'SV021', '2026-09-23', '430000'),
  (25, 'GD024', 'SV022', '2026-09-24', '440000'),
  (26, 'GD025', 'SV023', '2026-09-25', '450000'),
  (27, 'GD026', 'SV024', '2026-09-26', '460000'),
  (28, 'GD027', 'SV025', '2026-09-27', '470000'),
  (29, 'GD028', 'SV026', '2026-09-28', '480000'),
  (30, 'GD003', 'SV002', '16/09/2026', '1200000') AS incoming
ON DUPLICATE KEY UPDATE
    ma_gd = incoming.ma_gd,
    ma_sv = incoming.ma_sv,
    ngay_thu = incoming.ngay_thu,
    so_tien = incoming.so_tien;
