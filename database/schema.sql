
-- ============================================================
-- د محکمې د دوسیو مدیریت
-- Professional Offline Court Case Management Database
-- SQLite Database Schema
-- Version: 1.0
-- ============================================================

PRAGMA foreign_keys = ON;

-- ============================================================
-- 1. COURT CONFIGURATION
-- ============================================================

CREATE TABLE IF NOT EXISTS court_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT DEFAULT 'افغانستان',
    province TEXT,
    court_name TEXT,
    judicial_zone TEXT,
    court_division TEXT,
    section TEXT,
    department TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 2. USERS AND ROLES
-- ============================================================

CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_name TEXT NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role_id INTEGER,
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0,1)),
    last_login TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (role_id) REFERENCES roles(id)
        ON DELETE RESTRICT
);

-- ============================================================
-- 3. CASE CATEGORIES AND SUBCATEGORIES
-- ============================================================

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    parent_id INTEGER,
    sort_order INTEGER DEFAULT 0,
    is_system INTEGER NOT NULL DEFAULT 0
        CHECK (is_system IN (0,1)),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0,1)),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES categories(id)
        ON DELETE RESTRICT,
    UNIQUE(parent_id, name)
);

-- ============================================================
-- 4. SOLAR HIJRI MONTHS
-- ============================================================

CREATE TABLE IF NOT EXISTS solar_months (
    id INTEGER PRIMARY KEY,
    month_number INTEGER NOT NULL UNIQUE
        CHECK (month_number BETWEEN 1 AND 12),
    month_name TEXT NOT NULL UNIQUE
);

-- ============================================================
-- 5. CASE NUMBER RANGES
-- ============================================================

CREATE TABLE IF NOT EXISTS case_number_ranges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER,
    month_id INTEGER,
    solar_year INTEGER,
    range_start INTEGER NOT NULL,
    range_end INTEGER NOT NULL,
    range_name TEXT,
    is_active INTEGER DEFAULT 1
        CHECK (is_active IN (0,1)),
    CHECK (range_end >= range_start),
    FOREIGN KEY (category_id) REFERENCES categories(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (month_id) REFERENCES solar_months(id)
        ON DELETE RESTRICT
);

-- ============================================================
-- 6. MAIN CASE RECORDS
-- ============================================================

CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    case_number TEXT NOT NULL UNIQUE,
    registration_number TEXT,
    reference_number TEXT,
    case_title TEXT NOT NULL,

    category_id INTEGER,
    subcategory_id INTEGER,

    case_type TEXT,
    case_subject TEXT,
    description TEXT,

    registration_date TEXT,
    solar_year INTEGER,
    solar_month_id INTEGER,
    number_range_id INTEGER,

    procedural_status TEXT DEFAULT 'new',
    priority TEXT DEFAULT 'normal',

    country TEXT,
    province TEXT,
    court_name TEXT,
    judicial_zone TEXT,
    court_division TEXT,
    section TEXT,
    department TEXT,

    assigned_judge TEXT,
    assigned_employee TEXT,

    current_location TEXT,

    is_favorite INTEGER DEFAULT 0
        CHECK (is_favorite IN (0,1)),

    is_closed INTEGER DEFAULT 0
        CHECK (is_closed IN (0,1)),

    is_deleted INTEGER DEFAULT 0
        CHECK (is_deleted IN (0,1)),

    deleted_at TEXT,

    created_by INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (category_id) REFERENCES categories(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (subcategory_id) REFERENCES categories(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (solar_month_id) REFERENCES solar_months(id),
    FOREIGN KEY (number_range_id) REFERENCES case_number_ranges(id),
    FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 7. PEOPLE DATABASE
-- ============================================================

CREATE TABLE IF NOT EXISTS persons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    father_name TEXT,
    grandfather_name TEXT,
    national_id TEXT,
    phone TEXT,
    address TEXT,
    notes TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    is_deleted INTEGER DEFAULT 0
        CHECK (is_deleted IN (0,1)),
    deleted_at TEXT
);

-- ============================================================
-- 8. CASE PARTIES AND REPRESENTATIVES
-- ============================================================

CREATE TABLE IF NOT EXISTS case_parties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL,
    person_id INTEGER NOT NULL,

    party_type TEXT NOT NULL
        CHECK (party_type IN (
            'plaintiff',
            'defendant',
            'lawyer',
            'representative',
            'witness',
            'other'
        )),

    notes TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (person_id) REFERENCES persons(id)
        ON DELETE RESTRICT,

    UNIQUE(case_id, person_id, party_type)
);

-- ============================================================
-- 9. CLAIM INFORMATION
-- ============================================================

CREATE TABLE IF NOT EXISTS case_claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL,
    claim_amount REAL,
    currency TEXT DEFAULT 'AFN',
    claim_subject TEXT,
    claim_reason TEXT,
    transaction_details TEXT,
    explanation TEXT,
    notes TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT
);

-- ============================================================
-- 10. HEARINGS
-- ============================================================

CREATE TABLE IF NOT EXISTS hearings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL,
    hearing_number INTEGER,
    hearing_date TEXT NOT NULL,
    hearing_time TEXT,
    hearing_summary TEXT,
    judge_instructions TEXT,
    judicial_decision TEXT,
    next_hearing_date TEXT,
    absence_details TEXT,
    notes TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 11. HEARING ATTENDANCE
-- ============================================================

CREATE TABLE IF NOT EXISTS hearing_attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hearing_id INTEGER NOT NULL,
    person_id INTEGER NOT NULL,
    attendance_status TEXT NOT NULL
        CHECK (attendance_status IN (
            'present',
            'absent',
            'excused',
            'unknown'
        )),
    attendance_role TEXT,
    notes TEXT,

    FOREIGN KEY (hearing_id) REFERENCES hearings(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (person_id) REFERENCES persons(id)
        ON DELETE RESTRICT,

    UNIQUE(hearing_id, person_id)
);

-- ============================================================
-- 12. PROCEEDING TYPES
-- ============================================================

CREATE TABLE IF NOT EXISTS proceeding_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_name TEXT NOT NULL UNIQUE,
    is_system INTEGER DEFAULT 0
        CHECK (is_system IN (0,1)),
    is_active INTEGER DEFAULT 1
        CHECK (is_active IN (0,1))
);

-- ============================================================
-- 13. JUDICIAL PROCEEDINGS
-- ============================================================

CREATE TABLE IF NOT EXISTS proceedings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL,
    hearing_id INTEGER,
    proceeding_type_id INTEGER,
    proceeding_title TEXT NOT NULL,
    proceeding_date TEXT NOT NULL,
    description TEXT,
    responsible_person TEXT,
    notes TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (hearing_id) REFERENCES hearings(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (proceeding_type_id)
        REFERENCES proceeding_types(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 14. CASE TRANSFER HISTORY
-- ============================================================

CREATE TABLE IF NOT EXISTS case_transfers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL,
    previous_category_id INTEGER,
    new_category_id INTEGER,
    previous_subcategory_id INTEGER,
    new_subcategory_id INTEGER,
    transfer_date TEXT NOT NULL,
    transfer_reason TEXT,
    transferred_by INTEGER,
    notes TEXT,

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (previous_category_id) REFERENCES categories(id),
    FOREIGN KEY (new_category_id) REFERENCES categories(id),
    FOREIGN KEY (previous_subcategory_id) REFERENCES categories(id),
    FOREIGN KEY (new_subcategory_id) REFERENCES categories(id),
    FOREIGN KEY (transferred_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 15. CASE CLOSURE INFORMATION
-- ============================================================

CREATE TABLE IF NOT EXISTS case_closures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL UNIQUE,
    closing_subcategory_id INTEGER,
    closing_type TEXT NOT NULL,
    closing_date TEXT NOT NULL,
    order_number TEXT,
    order_date TEXT,
    explanation TEXT,
    full_notes TEXT,
    judge_name TEXT,
    closed_by INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (closing_subcategory_id) REFERENCES categories(id),
    FOREIGN KEY (closed_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 16. DOCUMENT MANAGEMENT
-- ============================================================

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name TEXT NOT NULL,
    document_title TEXT NOT NULL,
    document_type TEXT,
    document_number TEXT,
    document_date TEXT,
    file_path TEXT NOT NULL,
    file_extension TEXT,
    file_size INTEGER,
    file_hash TEXT,
    description TEXT,
    notes TEXT,
    uploaded_by INTEGER,
    uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
    is_deleted INTEGER DEFAULT 0
        CHECK (is_deleted IN (0,1)),
    deleted_at TEXT,

    FOREIGN KEY (uploaded_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- A document can belong to a case, hearing, proceeding,
-- person or other supported record.

CREATE TABLE IF NOT EXISTS document_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    case_id INTEGER,
    hearing_id INTEGER,
    proceeding_id INTEGER,
    person_id INTEGER,
    relation_type TEXT,

    FOREIGN KEY (document_id) REFERENCES documents(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (hearing_id) REFERENCES hearings(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (proceeding_id) REFERENCES proceedings(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (person_id) REFERENCES persons(id)
        ON DELETE RESTRICT,

    CHECK (
        (case_id IS NOT NULL) +
        (hearing_id IS NOT NULL) +
        (proceeding_id IS NOT NULL) +
        (person_id IS NOT NULL) = 1
    )
);

-- ============================================================
-- 17. PERSONAL NOTES
-- ============================================================

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT,
    note_type TEXT DEFAULT 'general',
    case_id INTEGER,
    person_id INTEGER,
    is_private INTEGER DEFAULT 1
        CHECK (is_private IN (0,1)),
    created_by INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    is_deleted INTEGER DEFAULT 0
        CHECK (is_deleted IN (0,1)),

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (person_id) REFERENCES persons(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 18. OFFICE TASKS
-- ============================================================

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    case_id INTEGER,
    creation_date TEXT DEFAULT CURRENT_TIMESTAMP,
    due_date TEXT,
    priority TEXT DEFAULT 'normal',
    completion_status TEXT DEFAULT 'pending',
    notes TEXT,
    assigned_user_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    is_deleted INTEGER DEFAULT 0
        CHECK (is_deleted IN (0,1)),

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (assigned_user_id) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 19. REMINDERS
-- ============================================================

CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER,
    hearing_id INTEGER,
    task_id INTEGER,
    title TEXT NOT NULL,
    reminder_date TEXT NOT NULL,
    reminder_type TEXT,
    is_completed INTEGER DEFAULT 0
        CHECK (is_completed IN (0,1)),
    notes TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (hearing_id) REFERENCES hearings(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (task_id) REFERENCES tasks(id)
        ON DELETE RESTRICT
);

-- ============================================================
-- 20. FAVORITES
-- ============================================================

CREATE TABLE IF NOT EXISTS favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    case_id INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE RESTRICT,
    FOREIGN KEY (case_id) REFERENCES cases(id)
        ON DELETE RESTRICT,

    UNIQUE(user_id, case_id)
);

-- ============================================================
-- 21. COMPLETE AUDIT LOG
-- ============================================================

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    old_values TEXT,
    new_values TEXT,
    description TEXT,
    action_date TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 22. RECYCLE BIN
-- ============================================================

CREATE TABLE IF NOT EXISTS recycle_bin (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    original_data TEXT NOT NULL,
    deleted_by INTEGER,
    deleted_at TEXT DEFAULT CURRENT_TIMESTAMP,
    restored_at TEXT,
    is_restored INTEGER DEFAULT 0
        CHECK (is_restored IN (0,1)),

    FOREIGN KEY (deleted_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 23. APPLICATION SETTINGS
-- ============================================================

CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    setting_key TEXT NOT NULL UNIQUE,
    setting_value TEXT,
    description TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 24. BACKUP HISTORY
-- ============================================================

CREATE TABLE IF NOT EXISTS backup_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backup_name TEXT NOT NULL,
    backup_path TEXT NOT NULL,
    backup_type TEXT DEFAULT 'full',
    file_size INTEGER,
    file_hash TEXT,
    backup_date TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER,
    notes TEXT,

    FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- ============================================================
-- 25. DATABASE INDEXES
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_cases_number
ON cases(case_number);

CREATE INDEX IF NOT EXISTS idx_cases_registration
ON cases(registration_number);

CREATE INDEX IF NOT EXISTS idx_cases_category
ON cases(category_id, subcategory_id);

CREATE INDEX IF NOT EXISTS idx_cases_status
ON cases(procedural_status);

CREATE INDEX IF NOT EXISTS idx_cases_date
ON cases(registration_date);

CREATE INDEX IF NOT EXISTS idx_cases_deleted
ON cases(is_deleted);

CREATE INDEX IF NOT EXISTS idx_persons_name
ON persons(full_name);

CREATE INDEX IF NOT EXISTS idx_persons_national_id
ON persons(national_id);

CREATE INDEX IF NOT EXISTS idx_case_parties_case
ON case_parties(case_id);

CREATE INDEX IF NOT EXISTS idx_case_parties_person
ON case_parties(person_id);

CREATE INDEX IF NOT EXISTS idx_hearings_case
ON hearings(case_id);

CREATE INDEX IF NOT EXISTS idx_hearings_date
ON hearings(hearing_date);

CREATE INDEX IF NOT EXISTS idx_proceedings_case
ON proceedings(case_id);

CREATE INDEX IF NOT EXISTS idx_proceedings_date
ON proceedings(proceeding_date);

CREATE INDEX IF NOT EXISTS idx_documents_number
ON documents(document_number);

CREATE INDEX IF NOT EXISTS idx_document_links_case
ON document_links(case_id);

CREATE INDEX IF NOT EXISTS idx_transfers_case
ON case_transfers(case_id);

CREATE INDEX IF NOT EXISTS idx_closures_date
ON case_closures(closing_date);

CREATE INDEX IF NOT EXISTS idx_audit_entity
ON audit_logs(entity_type, entity_id);

CREATE INDEX IF NOT EXISTS idx_audit_date
ON audit_logs(action_date);

CREATE INDEX IF NOT EXISTS idx_tasks_due
ON tasks(due_date, completion_status);

CREATE INDEX IF NOT EXISTS idx_reminders_date
ON reminders(reminder_date);

CREATE INDEX IF NOT EXISTS idx_recycle_entity
ON recycle_bin(entity_type, entity_id);

-- ============================================================
-- END OF DATABASE SCHEMA
