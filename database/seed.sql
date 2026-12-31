
-- ============================================================
-- د محکمې د دوسیو مدیریت
-- Initial Database Seed Data
-- SQLite
-- Version: 1.1
-- ============================================================

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

-- ============================================================
-- 1. MAIN CASE CATEGORIES
-- Prevent duplicate root categories
-- ============================================================

INSERT INTO categories
(name, parent_id, sort_order, is_system)
SELECT
    v.name, NULL, v.sort_order, 1
FROM (
    SELECT 'صلحې ته تللي دوسيې' AS name, 1 AS sort_order
    UNION ALL SELECT 'صورت الدعوی', 2
    UNION ALL SELECT 'دفع الدعوی', 3
    UNION ALL SELECT 'جلب شوي', 4
    UNION ALL SELECT 'زنګ ورته شوی', 5
    UNION ALL SELECT 'نقض شوي', 6
    UNION ALL SELECT 'نوي دوسيې', 7
    UNION ALL SELECT 'خارج شوې دوسيې', 8
) AS v
WHERE NOT EXISTS (
    SELECT 1
    FROM categories c
    WHERE c.name = v.name
      AND c.parent_id IS NULL
);

-- ============================================================
-- 2. CLOSED CASE SUBCATEGORIES
-- ============================================================

INSERT INTO categories
(name, parent_id, sort_order, is_system)
SELECT
    v.name,
    parent.id,
    v.sort_order,
    1
FROM (
    SELECT 'فيصله شوي' AS name, 1 AS sort_order
    UNION ALL SELECT 'قرار تائيد صلح', 2
    UNION ALL SELECT 'قرار ترک خصومت', 3
    UNION ALL SELECT 'قرار عدم صلاحیت موضوعي', 4
    UNION ALL SELECT 'قرار عدم صلاحیت حوزوي', 5
) AS v
JOIN (
    SELECT MIN(id) AS id
    FROM categories
    WHERE name = 'خارج شوې دوسيې'
      AND parent_id IS NULL
) AS parent
WHERE parent.id IS NOT NULL
AND NOT EXISTS (
    SELECT 1
    FROM categories c
    WHERE c.name = v.name
      AND c.parent_id = parent.id
);

-- ============================================================
-- 3. AFGHAN SOLAR HIJRI MONTHS
-- ============================================================

INSERT OR IGNORE INTO solar_months
(id, month_number, month_name)
VALUES
(1, 1, 'حمل'),
(2, 2, 'ثور'),
(3, 3, 'جوزا'),
(4, 4, 'سرطان'),
(5, 5, 'اسد'),
(6, 6, 'سنبله'),
(7, 7, 'میزان'),
(8, 8, 'عقرب'),
(9, 9, 'قوس'),
(10, 10, 'جدی'),
(11, 11, 'دلو'),
(12, 12, 'حوت');

-- ============================================================
-- 4. USER ROLES
-- ============================================================

INSERT OR IGNORE INTO roles
(role_name, description)
VALUES
('administrator', 'د پروګرام بشپړ مدیریت'),
('court_employee', 'د دوسیو او قضایي اجراآتو مدیریت'),
('viewer', 'یوازې د معلوماتو کتلو اجازه');

-- ============================================================
-- 5. JUDICIAL PROCEEDING TYPES
-- ============================================================

INSERT OR IGNORE INTO proceeding_types
(type_name, is_system)
VALUES
('ثبت دوسیه', 1),
('جلب', 1),
('اطلاع', 1),
('حاضري', 1),
('غیابت', 1),
('ارائه اسناد', 1),
('دفاع', 1),
('تحقیق', 1),
('صلح', 1),
('تأجیل', 1),
('قرار', 1),
('فیصله', 1),
('انتقال', 1),
('ختم دوسیه', 1),
('سایر اجراآت', 1);

-- ============================================================
-- 6. DEFAULT APPLICATION SETTINGS
-- ============================================================

INSERT OR IGNORE INTO settings
(setting_key, setting_value, description)
VALUES
('application_name', 'د محکمې د دوسیو مدیریت',
 'د پروګرام نوم'),

('interface_language', 'ps',
 'اصلي ژبه'),

('interface_direction', 'rtl',
 'د انټرفېس لوری'),

('application_font', 'Arabic Typesetting',
 'اصلي فونټ'),

('calendar_type', 'afghan_solar_hijri',
 'د تقویم ډول'),

('default_currency', 'AFN',
 'اصلي اسعار'),

('date_display_format', 'YYYY/MM/DD',
 'د تاریخ د ښودلو بڼه'),

('backup_reminder', 'enabled',
 'د Backup یادونه'),

('offline_mode', 'enabled',
 'آفلاین فعالیت');

-- ============================================================
-- 7. DEFAULT COURT SETTINGS
-- ============================================================

INSERT OR IGNORE INTO court_settings
(
    id,
    country,
    province,
    court_name,
    judicial_zone,
    court_division,
    section
)
VALUES
(
    1,
    'افغانستان',
    'کابل',
    'کابل ولایت ښاري ابتدائیه محکمه',
    'پنځم زون',
    'د تجارت دیوان',
    'باء جزء'
);

-- ============================================================
-- 8. COMMIT TRANSACTION
-- ============================================================

COMMIT;

-- ============================================================
-- END OF SEED DATA
-- ============================================================
