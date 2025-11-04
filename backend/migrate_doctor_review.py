#!/usr/bin/env python3
"""
Migration script to add doctor review columns to analysis_results table.
Run this script to add the new doctor review functionality to existing database.
"""

from sqlalchemy import create_engine, text
from config import DATABASE_URL
import sys

def run_migration():
    """Add doctor review columns to existing analysis_results table"""
    print("🔄 Starting doctor review columns migration...")
    
    engine = create_engine(DATABASE_URL)
    
    # SQL statements to add new columns
    migration_sql = [
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_reviewed_by INTEGER REFERENCES users(id);",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_reviewed_at TIMESTAMP WITH TIME ZONE;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_comments TEXT;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS doctor_tags JSON;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS is_verified BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS verification_status VARCHAR(50);",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS priority_level VARCHAR(20) DEFAULT 'normal';",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS follow_up_required BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS follow_up_notes TEXT;"
    ]
    
    try:
        with engine.connect() as conn:
            print("📋 Executing migration statements...")
            for i, sql in enumerate(migration_sql, 1):
                print(f"   {i}/{len(migration_sql)}: {sql}")
                conn.execute(text(sql))
            conn.commit()
        
        print("✅ Doctor review columns migration completed successfully!")
        print("\n🎉 New features available:")
        print("   - Doctor comments and professional notes")
        print("   - Analysis verification status")
        print("   - Priority levels (low, normal, high, urgent)")
        print("   - Follow-up requirements and notes")
        print("   - Professional tags for categorization")
        print("\n📊 Doctors can now:")
        print("   - Review and verify AI analysis results")
        print("   - Add professional comments and recommendations")
        print("   - Tag cases for better organization")
        print("   - Set priority levels for urgent cases")
        print("   - Mark cases requiring follow-up")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        print("\n🔍 Common issues:")
        print("   - Database connection failed")
        print("   - Table doesn't exist (run init_db.py first)")
        print("   - Permission denied (check database user permissions)")
        sys.exit(1)

if __name__ == "__main__":
    print("=" * 60)
    print("🏥 DermaDetectAISkinAI - Doctor Review Migration")
    print("=" * 60)
    run_migration()
    print("=" * 60) 