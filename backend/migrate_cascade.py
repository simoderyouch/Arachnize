#!/usr/bin/env python3
"""
Database migration script to add CASCADE DELETE constraints
Run this script to update the database schema
"""

import os
import sys
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def run_migration():
    """Run the database migration to add CASCADE DELETE constraints"""
    
    # Get database URL
    database_url = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/arachnize")
    
    try:
        # Create engine
        engine = create_engine(database_url)
        
        with engine.connect() as conn:
            # Start transaction
            trans = conn.begin()
            
            try:
                print("🔄 Starting database migration...")
                
                # Drop existing foreign key constraints
                print("📝 Dropping existing foreign key constraints...")
                conn.execute(text("""
                    ALTER TABLE workflow_executions 
                    DROP CONSTRAINT IF EXISTS workflow_executions_workflow_id_fkey;
                """))
                
                conn.execute(text("""
                    ALTER TABLE execution_phases 
                    DROP CONSTRAINT IF EXISTS execution_phases_workflow_execution_id_fkey;
                """))
                
                conn.execute(text("""
                    ALTER TABLE execution_logs 
                    DROP CONSTRAINT IF EXISTS execution_logs_execution_phase_id_fkey;
                """))
                
                # Add new foreign key constraints with CASCADE DELETE
                print("📝 Adding CASCADE DELETE constraints...")
                conn.execute(text("""
                    ALTER TABLE workflow_executions 
                    ADD CONSTRAINT workflow_executions_workflow_id_fkey 
                    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE;
                """))
                
                conn.execute(text("""
                    ALTER TABLE execution_phases 
                    ADD CONSTRAINT execution_phases_workflow_execution_id_fkey 
                    FOREIGN KEY (workflow_execution_id) REFERENCES workflow_executions(id) ON DELETE CASCADE;
                """))
                
                conn.execute(text("""
                    ALTER TABLE execution_logs 
                    ADD CONSTRAINT execution_logs_execution_phase_id_fkey 
                    FOREIGN KEY (execution_phase_id) REFERENCES execution_phases(id) ON DELETE CASCADE;
                """))
                
                # Commit transaction
                trans.commit()
                print("✅ Migration completed successfully!")
                
            except Exception as e:
                # Rollback on error
                trans.rollback()
                print(f"❌ Migration failed: {e}")
                raise
                
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_migration()
