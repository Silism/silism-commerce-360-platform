"""
Configuration module for Silism Ecom 360 Pipeline

Reads and validates environment variables for:
- Data warehouse selection (Snowflake, Databricks, DuckDB)
- Data quality tool selection (Soda on/off)
- Warehouse-specific credentials
"""

import os
from typing import Literal
from pathlib import Path


class PipelineConfig:
    """Main configuration class for the pipeline"""

    def __init__(self):
        # Load configuration from environment
        self.dbt_target: Literal["snowflake", "databricks", "duckdb"] = self._get_dbt_target()
        self.use_soda: bool = self._get_use_soda()

        # Validate configuration
        self._validate_config()

        print(f"✅ Pipeline Configuration Loaded:")
        print(f"   📦 Data Warehouse: {self.dbt_target}")
        print(f"   🧪 Data Quality (Soda): {'Enabled' if self.use_soda else 'Disabled'}")

    def _get_dbt_target(self) -> str:
        """Get and validate DBT_TARGET from environment"""
        target = os.getenv("DBT_TARGET", "duckdb").lower()

        if target not in ["snowflake", "databricks", "duckdb"]:
            raise ValueError(
                f"Invalid DBT_TARGET: {target}. "
                "Must be one of: snowflake, databricks, duckdb"
            )

        return target

    def _get_use_soda(self) -> bool:
        """Get and validate USE_SODA from environment"""
        use_soda = os.getenv("USE_SODA", "false").lower()

        if use_soda not in ["true", "false", "yes", "no", "1", "0"]:
            raise ValueError(
                f"Invalid USE_SODA: {use_soda}. "
                "Must be one of: true, false, yes, no, 1, 0"
            )

        return use_soda in ["true", "yes", "1"]

    def _validate_config(self):
        """Validate that required credentials are provided for chosen warehouse"""

        if self.dbt_target == "snowflake":
            required_vars = [
                "SNOWFLAKE_ACCOUNT",
                "SNOWFLAKE_USER",
                "SNOWFLAKE_PASSWORD",
                "SNOWFLAKE_WAREHOUSE",
                "SNOWFLAKE_DATABASE",
                "SNOWFLAKE_SCHEMA",
                "SNOWFLAKE_ROLE",
            ]

            missing = [var for var in required_vars if not os.getenv(var)]
            if missing:
                raise ValueError(
                    f"Missing Snowflake credentials: {', '.join(missing)}"
                )

        elif self.dbt_target == "databricks":
            required_vars = [
                "DATABRICKS_HOST",
                "DATABRICKS_TOKEN",
                "DATABRICKS_CATALOG",
                "DATABRICKS_TARGET_SCHEMA",
            ]

            missing = [var for var in required_vars if not os.getenv(var)]
            if missing:
                raise ValueError(
                    f"Missing Databricks credentials: {', '.join(missing)}"
                )

        elif self.dbt_target == "duckdb":
            # DuckDB is optional - path defaults to ./dbt_data/duckdb_data.duckdb
            pass

        if self.use_soda:
            required_vars = [
                "SODA_CLOUD_HOST",
                "SODA_CLOUD_API_KEY_ID",
                "SODA_CLOUD_API_KEY_SECRET",
            ]

            missing = [var for var in required_vars if not os.getenv(var)]
            if missing:
                raise ValueError(
                    f"Soda is enabled but missing credentials: {', '.join(missing)}"
                )

    # ========================================
    # Snowflake Configuration
    # ========================================

    @property
    def snowflake_account(self) -> str:
        return os.getenv("SNOWFLAKE_ACCOUNT", "")

    @property
    def snowflake_user(self) -> str:
        return os.getenv("SNOWFLAKE_USER", "")

    @property
    def snowflake_password(self) -> str:
        return os.getenv("SNOWFLAKE_PASSWORD", "")

    @property
    def snowflake_warehouse(self) -> str:
        return os.getenv("SNOWFLAKE_WAREHOUSE", "")

    @property
    def snowflake_database(self) -> str:
        return os.getenv("SNOWFLAKE_DATABASE", "")

    @property
    def snowflake_schema(self) -> str:
        return os.getenv("SNOWFLAKE_SCHEMA", "")

    @property
    def snowflake_role(self) -> str:
        return os.getenv("SNOWFLAKE_ROLE", "")

    @property
    def source_snowflake_warehouse(self) -> str:
        return os.getenv("SOURCE_SNOWFLAKE_WAREHOUSE", self.snowflake_warehouse)

    @property
    def source_snowflake_database(self) -> str:
        return os.getenv("SOURCE_SNOWFLAKE_DATABASE", "snowflake_sample_data")

    @property
    def source_snowflake_schema(self) -> str:
        return os.getenv("SOURCE_SNOWFLAKE_SCHEMA", "tpch_sf1")

    @property
    def source_snowflake_role(self) -> str:
        return os.getenv("SOURCE_SNOWFLAKE_ROLE", self.snowflake_role)

    # ========================================
    # Databricks Configuration
    # ========================================

    @property
    def databricks_host(self) -> str:
        return os.getenv("DATABRICKS_HOST", "")

    @property
    def databricks_token(self) -> str:
        return os.getenv("DATABRICKS_TOKEN", "")

    @property
    def databricks_catalog(self) -> str:
        return os.getenv("DATABRICKS_CATALOG", "hive")

    @property
    def databricks_source_schema(self) -> str:
        return os.getenv("DATABRICKS_SOURCE_SCHEMA", "tpch_sample")

    @property
    def databricks_target_schema(self) -> str:
        return os.getenv("DATABRICKS_TARGET_SCHEMA", "data_pipeline")

    # ========================================
    # DuckDB Configuration
    # ========================================

    # @property
    # def duckdb_path(self) -> str:
    #     return os.getenv("DUCKDB_PATH", "./dbt_data/duckdb_data.duckdb")
    @property
    def duckdb_path(self) -> str:
        """Get DuckDB path with container support."""
        path = os.getenv("DUCKDB_PATH")
        if not path:
            # Default to container path where DuckDB data is mounted
            path = "/data/warehouse.duckdb"
        return path

    @property
    def duckdb_schema(self) -> str:
        return os.getenv("DUCKDB_SCHEMA", "main")

    # ========================================
    # Soda Configuration
    # ========================================

    @property
    def soda_cloud_host(self) -> str:
        return os.getenv("SODA_CLOUD_HOST", "cloud.soda.io")

    @property
    def soda_cloud_api_key_id(self) -> str:
        return os.getenv("SODA_CLOUD_API_KEY_ID", "")

    @property
    def soda_cloud_api_key_secret(self) -> str:
        return os.getenv("SODA_CLOUD_API_KEY_SECRET", "")

    # ========================================
    # Utility Methods
    # ========================================

    def get_dbt_profile_target_name(self) -> str:
        """Get the dbt profile target name based on selected warehouse"""
        return self.dbt_target

    def create_dbt_profiles_yml(self) -> str:
        """Generate profiles.yml content based on configuration"""

        profiles = {
            "data_pipeline": {
                "target": self.dbt_target,
                "outputs": {},
            }
        }

        if self.dbt_target == "snowflake":
            profiles["data_pipeline"]["outputs"]["snowflake"] = {
                "type": "snowflake",
                "account": self.snowflake_account,
                "user": self.snowflake_user,
                "password": self.snowflake_password,
                "warehouse": self.snowflake_warehouse,
                "database": self.snowflake_database,
                "schema": self.snowflake_schema,
                "role": self.snowflake_role,
                "threads": 10,
            }

        elif self.dbt_target == "databricks":
            profiles["data_pipeline"]["outputs"]["databricks"] = {
                "type": "databricks",
                "host": self.databricks_host,
                "token": self.databricks_token,
                "catalog": self.databricks_catalog,
                "schema": self.databricks_target_schema,
                "threads": 8,
            }

        elif self.dbt_target == "duckdb":
            profiles["data_pipeline"]["outputs"]["duckdb"] = {
                "type": "duckdb",
                "path": self.duckdb_path,
                "schema": self.duckdb_schema,
                "threads": 4,
            }

        # Convert to YAML format manually
        yaml_content = "data_pipeline:\n"
        yaml_content += f"  target: {self.dbt_target}\n"
        yaml_content += "  outputs:\n"

        if self.dbt_target == "snowflake":
            yaml_content += "    snowflake:\n"
            yaml_content += f"      type: snowflake\n"
            yaml_content += f"      account: {self.snowflake_account}\n"
            yaml_content += f"      user: {self.snowflake_user}\n"
            yaml_content += f"      password: {self.snowflake_password}\n"
            yaml_content += f"      warehouse: {self.snowflake_warehouse}\n"
            yaml_content += f"      database: {self.snowflake_database}\n"
            yaml_content += f"      schema: {self.snowflake_schema}\n"
            yaml_content += f"      role: {self.snowflake_role}\n"
            yaml_content += "      threads: 10\n"

        elif self.dbt_target == "databricks":
            yaml_content += "    databricks:\n"
            yaml_content += f"      type: databricks\n"
            yaml_content += f"      host: {self.databricks_host}\n"
            yaml_content += f"      token: {self.databricks_token}\n"
            yaml_content += f"      catalog: {self.databricks_catalog}\n"
            yaml_content += f"      schema: {self.databricks_target_schema}\n"
            yaml_content += "      threads: 8\n"

        elif self.dbt_target == "duckdb":
            yaml_content += "    duckdb:\n"
            yaml_content += f"      type: duckdb\n"
            yaml_content += f"      path: {self.duckdb_path}\n"
            yaml_content += f"      schema: {self.duckdb_schema}\n"
            yaml_content += "      threads: 4\n"

        return yaml_content


# Global configuration instance
_config = None


def get_config() -> PipelineConfig:
    """Get or create the global configuration instance"""
    global _config
    if _config is None:
        _config = PipelineConfig()
    return _config
