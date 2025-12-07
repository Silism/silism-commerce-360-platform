from cosmos.config import ProfileConfig, ProjectConfig, ExecutionConfig
from pathlib import Path
import os
import sys

# Add parent directory to path to import config module
sys.path.insert(0, '/usr/local/airflow/include')

from config import get_config

# Load pipeline configuration
config = get_config()

# Generate profiles.yml based on selected warehouse
profile_yml_content = config.create_dbt_profiles_yml()

profiles_path = '/usr/local/airflow/include/dbt/profiles.yml'
with open(profiles_path, 'w') as f:
    f.write(profile_yml_content)

print(f"✅ Generated dbt profiles.yml for {config.dbt_target}")

# Configure Cosmos to use the generated profiles.yml
DBT_CONFIG = ProfileConfig(
    profile_name='data_pipeline',
    target_name=config.get_dbt_profile_target_name(),
    profiles_yml_filepath=Path(profiles_path)
)

DBT_PROJECT_CONFIG = ProjectConfig(
    dbt_project_path='/usr/local/airflow/include/dbt/',
)

EXECUTION_CONFIG = ExecutionConfig(
    dbt_executable_path="/usr/local/airflow/etl_venv/bin/dbt"
)

# Export configuration for DAG usage
__all__ = ['DBT_CONFIG', 'DBT_PROJECT_CONFIG', 'EXECUTION_CONFIG', 'config']