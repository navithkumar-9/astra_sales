#!/usr/bin/env python3
"""
Import data from dump-astra_sales-202610091444.sql into the live MySQL database.
Ensures zero data loss, preserves valid django_migrations and token_blacklist,
and validates relational integrity.
"""
import os
import sys
import re
import MySQLdb

DB_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("MYSQL_PORT", "3306"))
DB_USER = os.getenv("MYSQL_USER", "astra_user")
DB_PASS = os.getenv("MYSQL_PASSWORD", "root@123")
DB_NAME = os.getenv("MYSQL_DB", "astra_sales")

DUMP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../dump-astra_sales-202610091444.sql"))

TABLES_TO_IMPORT = [
    "core_sbu",
    "core_division",
    "core_fg",
    "core_mail",
    "core_rfq",
    "core_customer",
    "core_user",
    "enquiries",
    "enquiry_fg_details",
]

def main():
    if not os.path.exists(DUMP_PATH):
        print(f"Error: Dump file not found at {DUMP_PATH}")
        sys.exit(1)

    print(f"Reading SQL dump from {DUMP_PATH}...")
    with open(DUMP_PATH, "r", encoding="utf-8") as f:
        sql_content = f.read()

    print(f"Connecting to MySQL database '{DB_NAME}' at {DB_HOST}:{DB_PORT} as {DB_USER}...")
    conn = MySQLdb.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        passwd=DB_PASS,
        db=DB_NAME,
        charset="utf8mb4"
    )
    conn.autocommit(False)
    cursor = conn.cursor()

    try:
        print("Disabling foreign key checks...")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

        print("Clearing test notifications...")
        cursor.execute("TRUNCATE TABLE user_notifications;")

        for table in TABLES_TO_IMPORT:
            print(f"Clearing old records from `{table}`...")
            cursor.execute(f"DELETE FROM `{table}`;")

        for table in TABLES_TO_IMPORT:
            pattern = r"INSERT INTO `" + table + r"` VALUES (.*?);\n"
            match = re.search(pattern, sql_content, re.DOTALL)
            if not match:
                print(f"Warning: No INSERT statement found for table `{table}`")
                continue

            insert_statement = f"INSERT INTO `{table}` VALUES " + match.group(1)
            print(f"Inserting rows into `{table}`...")
            cursor.execute(insert_statement)
            print(f"  -> Successfully inserted {cursor.rowcount} rows into `{table}`.")

        print("Re-enabling foreign key checks...")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

        print("Committing transaction...")
        conn.commit()
        print("Import successfully committed!")

    except Exception as e:
        print(f"ERROR encountered during import: {e}")
        conn.rollback()
        print("Transaction rolled back!")
        sys.exit(1)

    # Verification phase
    print("\n--- Verifying Row Counts ---")
    expected_counts = {
        "core_sbu": 4,
        "core_division": 50,
        "core_fg": 2,
        "core_mail": 21,
        "core_rfq": 7,
        "core_customer": 286,
        "core_user": 23,
        "enquiries": 2536,
        "enquiry_fg_details": 3502,
    }

    all_matched = True
    for table, expected in expected_counts.items():
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`;")
        actual = cursor.fetchone()[0]
        status = "OK" if actual == expected else "MISMATCH"
        print(f"Table `{table}`: {actual} rows (expected: {expected}) -> {status}")
        if actual != expected:
            all_matched = False

    print("\n--- Verifying Foreign Key Integrity ---")
    fk_checks = [
        ("enquiries.customer_id -> core_customer.id",
         "SELECT COUNT(*) FROM enquiries e LEFT JOIN core_customer c ON e.customer_id = c.id WHERE c.id IS NULL;"),
        ("enquiries.division_id -> core_division.id",
         "SELECT COUNT(*) FROM enquiries e LEFT JOIN core_division d ON e.division_id = d.id WHERE d.id IS NULL;"),
        ("enquiries.fg_type_id -> core_fg.id",
         "SELECT COUNT(*) FROM enquiries e LEFT JOIN core_fg f ON e.fg_type_id = f.id WHERE f.id IS NULL;"),
        ("enquiries.rfq_type_id -> core_rfq.id",
         "SELECT COUNT(*) FROM enquiries e LEFT JOIN core_rfq r ON e.rfq_type_id = r.id WHERE r.id IS NULL;"),
        ("enquiries.sales_rep_id -> core_user.id",
         "SELECT COUNT(*) FROM enquiries e LEFT JOIN core_user u ON e.sales_rep_id = u.id WHERE u.id IS NULL;"),
        ("enquiries.sbu_id -> core_sbu.id",
         "SELECT COUNT(*) FROM enquiries e LEFT JOIN core_sbu s ON e.sbu_id = s.id WHERE s.id IS NULL;"),
        ("enquiry_fg_details.enquiry_id -> enquiries.id",
         "SELECT COUNT(*) FROM enquiry_fg_details fg LEFT JOIN enquiries e ON fg.enquiry_id = e.id WHERE e.id IS NULL;"),
    ]

    for label, query in fk_checks:
        cursor.execute(query)
        orphans = cursor.fetchone()[0]
        print(f"{label}: {orphans} orphan records.")
        if orphans > 0:
            all_matched = False

    cursor.close()
    conn.close()

    if all_matched:
        print("\nAll checks passed successfully! Live database is fully synchronized.")
    else:
        print("\nVerification found discrepancies!")
        sys.exit(1)

if __name__ == "__main__":
    main()
