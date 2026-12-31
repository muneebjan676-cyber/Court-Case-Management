
-- ============================================================
-- د محکمې د دوسیو مدیریت
-- Initial Database Seed Data
-- ============================================================

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

-- ============================================================
-- 1. MAIN CASE CATEGORIES
-- ============================================================

INSERT OR IGNORE INTO categories
(name, parent_id, sort_order, is_system)
VALUES
('صلحې ته تللي دوسيې', NULL, 1, 1),
('صورت الدعوی', NULL, 2, 1),
('دفع الدعوی', NULL, 3, 1),
('جلب شوي', NULL, 4, 1),
('زنګ ورته شوی', NULL, 5, 1),
('نقض شوي', NULL, 6, 1),
('نوي دوسيې', NULL, 7, 1),
('خارج شوې دوسيې', NULL, 8, 1);

-- ============================================================
-- 2. CLOSED CASE SUBCATEGORIES
-- ============================================================

INSERT OR IGNORE INTO categories
(name, parent_id, sort_order, is_system)
SELECT
    'فيصله شوي', id, 1, 1
FROM categories
WHERE name = 'خارج شوې دوسيې'
AND parent_id IS NULL;

INSERT OR IGNORE INTO categories
(name, parent_id, sort_order, is_system)
SELECT
    'قرار تائيد صلح', id, 2, 1
FROM categories
WHERE name = 'خارج شوې دوسيې'
AND parent_id IS NULL;

INSERT OR IGNORE INTO categories
(name, parent_id, sort_order, is_system)
SELECT
    'قرار ترک خصومت', id, 3, 1
FROM categories
WHERE name = 'خارج شوې دوسيې'
AND parent_id IS NULL;

INSERT OR IGNORE INTO categories
(name, parent_id, sort_order, is_system)
SELECT
    'قرار عدم صلاحیت موضوعي', id, 4, 1
FROM categories
WHERE name = 'خارج شوې دوسيې'
AND parent_id IS NULL;

INSERT OR IGNORE INTO categories
(name, parent_id, sort_order, is_system)
SELECT
    'قرار عدم صلاحیت حوزوي', id, 5, 1
FROM categories
WHERE name = 'خارج شوې دوسيې'
AND parent_id IS NULL;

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
(id, country, province, court_name, judicial_zone, court_division, section)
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

COMMIT;

-- ============================================================
-- END OF SEED DATA
-- ============================================================
