#!/usr/bin/env python3
"""
Airflow initialization script that properly initializes FAB and creates admin user.
This script ensures roles are created before attempting to create users.
"""
import os
import sys
import time
import logging
from sqlalchemy import create_engine, text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] {%(filename)s:%(lineno)d} %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def wait_for_db(db_url, max_retries=30, retry_interval=2):
    """Wait for database to be ready."""
    logger.info("Waiting for database to be ready...")
    engine = create_engine(db_url)
    
    for attempt in range(max_retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database is ready!")
            return True
        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(f"Database not ready (attempt {attempt + 1}/{max_retries}): {e}")
                time.sleep(retry_interval)
            else:
                logger.error(f"Database not ready after {max_retries} attempts")
                return False
    return False


def check_roles_exist(db_url):
    """Check if roles exist in the database."""
    engine = create_engine(db_url)
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM ab_role"))
            count = result.scalar()
            logger.info(f"Found {count} roles in database")
            return count > 0
    except Exception as e:
        logger.error(f"Error checking roles: {e}")
        return False


def initialize_fab_and_create_user():
    """Initialize Flask-AppBuilder and create admin user."""
    try:
        # Import Airflow modules - this will initialize FAB
        logger.info("Initializing Airflow and Flask-AppBuilder...")
        from airflow.www import app as application
        
        # Create the Flask app - this initializes FAB and creates roles
        logger.info("Creating Flask application (this initializes FAB roles)...")
        flask_app = application.create_app(testing=False)
        
        with flask_app.app_context():
            # Get the security manager - don't import models directly to avoid metadata conflicts
            appbuilder = flask_app.appbuilder
            security_manager = appbuilder.sm
            
            # Sync the database - this creates roles and permissions
            logger.info("Syncing FAB database (creating roles and permissions)...")
            security_manager.sync_roles()
            
            # Check if roles were created
            admin_role = security_manager.find_role("Admin")
            if not admin_role:
                logger.error("Admin role not found after FAB sync!")
                # List available roles for debugging
                from sqlalchemy import select
                from flask_appbuilder.security.sqla.models import Role
                session = security_manager.get_session
                roles = session.execute(select(Role)).scalars().all()
                logger.error(f"Available roles: {[r.name for r in roles]}")
                return False
            
            logger.info(f"FAB initialized successfully. Admin role found: {admin_role.name}")
            
            # Get user details from environment
            username = os.getenv('AIRFLOW_ADMIN_USERNAME', 'admin')
            password = os.getenv('AIRFLOW_ADMIN_PASSWORD', 'admin')
            email = os.getenv('AIRFLOW_ADMIN_EMAIL', 'admin@example.com')
            firstname = os.getenv('AIRFLOW_ADMIN_FIRSTNAME', 'Admin')
            lastname = os.getenv('AIRFLOW_ADMIN_LASTNAME', 'User')
            
            # Check if user already exists
            existing_user = security_manager.find_user(username=username)
            if existing_user:
                logger.info(f"User '{username}' already exists, updating password...")
                security_manager.reset_password(existing_user.id, password)
                logger.info(f"Password updated for user '{username}'")
            else:
                # Create the admin user
                logger.info(f"Creating admin user '{username}'...")
                user = security_manager.add_user(
                    username=username,
                    first_name=firstname,
                    last_name=lastname,
                    email=email,
                    role=admin_role,
                    password=password
                )
                
                if user:
                    logger.info(f"✅ Admin user '{username}' created successfully!")
                else:
                    logger.error(f"Failed to create user '{username}'")
                    return False
            
            return True
            
    except Exception as e:
        logger.error(f"Error initializing FAB and creating user: {e}", exc_info=True)
        return False


def main():
    """Main initialization function."""
    logger.info("=" * 80)
    logger.info("Starting Airflow Initialization")
    logger.info("=" * 80)
    
    # Get database URL from environment
    db_url = os.getenv(
        'AIRFLOW__DATABASE__SQL_ALCHEMY_CONN',
        os.getenv('AIRFLOW__CORE__SQL_ALCHEMY_CONN', '')
    )
    
    if not db_url:
        logger.error("Database URL not found in environment variables!")
        sys.exit(1)
    
    # Wait for database
    if not wait_for_db(db_url):
        logger.error("Database is not ready. Exiting.")
        sys.exit(1)
    
    # Initialize FAB and create user
    logger.info("Initializing Flask-AppBuilder and creating admin user...")
    if initialize_fab_and_create_user():
        logger.info("=" * 80)
        logger.info("✅ Airflow initialization completed successfully!")
        logger.info("=" * 80)
        sys.exit(0)
    else:
        logger.error("=" * 80)
        logger.error("❌ Airflow initialization failed!")
        logger.error("=" * 80)
        sys.exit(1)


if __name__ == "__main__":
    main()
