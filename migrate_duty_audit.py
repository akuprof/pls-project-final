
#!/usr/bin/env python3

from app import app, db
from sqlalchemy import text

def migrate_duty_table():
    """Add missing audit columns to duty table"""
    with app.app_context():
        try:
            # Check if columns already exist
            result = db.session.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'duty' 
                AND column_name IN ('audit_status', 'audit_notes', 'audited_by', 'audited_at', 'final_pay')
            """))
            existing_columns = [row[0] for row in result.fetchall()]
            
            # Add missing columns
            columns_to_add = {
                'audit_status': "ALTER TABLE duty ADD COLUMN audit_status VARCHAR(20) DEFAULT 'pending'",
                'audit_notes': "ALTER TABLE duty ADD COLUMN audit_notes TEXT",
                'audited_by': "ALTER TABLE duty ADD COLUMN audited_by INTEGER REFERENCES \"user\"(id)",
                'audited_at': "ALTER TABLE duty ADD COLUMN audited_at TIMESTAMP",
                'final_pay': "ALTER TABLE duty ADD COLUMN final_pay FLOAT"
            }
            
            for column_name, sql_command in columns_to_add.items():
                if column_name not in existing_columns:
                    print(f"Adding column: {column_name}")
                    db.session.execute(text(sql_command))
                else:
                    print(f"Column {column_name} already exists")
            
            db.session.commit()
            print("Migration completed successfully!")
            
        except Exception as e:
            print(f"Migration failed: {str(e)}")
            db.session.rollback()
            raise

if __name__ == '__main__':
    migrate_duty_table()
