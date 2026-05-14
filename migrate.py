import sqlite3

def upgrade():
    try:
        conn = sqlite3.connect('instance/recipes.db')
        c = conn.cursor()
        c.execute("ALTER TABLE ingredient ADD COLUMN category VARCHAR(50) NOT NULL DEFAULT 'Other'")
        conn.commit()
        print("Category column added successfully.")
    except sqlite3.OperationalError as e:
        print(f"Migration error or column already exists: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == '__main__':
    upgrade()
