
-- Initial Court Case Categories

INSERT OR IGNORE INTO categories (name, parent_id, sort_order)
VALUES
('نوي دوسيې', NULL, 1),
('صلحې ته تللي دوسيې', NULL, 2),
('صورت الدعوی', NULL, 3),
('دفع الدعوی', NULL, 4),
('جلب شوي', NULL, 5),
('زنګ ورته شوی', NULL, 6),
('نقض شوي', NULL, 7),
('خارج شوې دوسيې', NULL, 8);

-- Closed case subcategories

INSERT OR IGNORE INTO categories (name, parent_id, sort_order)
SELECT 'فيصله شوي', id, 1 FROM categories
WHERE name = 'خارج شوې دوسيې';

INSERT OR IGNORE INTO categories (name, parent_id, sort_order)
SELECT 'قرار تائيد صلح', id, 2 FROM categories
WHERE name = 'خارج شوې دوسيې';

INSERT OR IGNORE INTO categories (name, parent_id, sort_order)
SELECT 'قرار ترک خصومت', id, 3 FROM categories
WHERE name = 'خارج شوې دوسيې';

INSERT OR IGNORE INTO categories (name, parent_id, sort_order)
SELECT 'قرار عدم صلاحیت موضوعي', id, 4 FROM categories
WHERE name = 'خارج شوې دوسيې';

INSERT OR IGNORE INTO categories (name, parent_id, sort_order)
SELECT 'قرار عدم صلاحیت حوزوي', id, 5 FROM categories
WHERE name = 'خارج شوې دوسيې';
