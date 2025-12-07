# 🏗️ **Silism Commerce 360 — AI-Native Data Platform**

> **A complete, production-style data & AI platform for e-commerce analytics.**
> Local-first (DuckDB), cloud-ready (Databricks/Snowflake), fully orchestrated, observable, and AI-queryable via MCP.

---

## 📋 **Table of Contents**

* [🎯 Overview](#-overview)
* [🛒 Business Use Case](#-business-use-case)
* [🏗️ Architecture](#️-architecture)
* [✨ Key Features](#-key-features)
* [🚀 Quick Start](#-quick-start)
* [📊 Platform Components](#-platform-components)
* [📈 Monitoring & Observability](#-monitoring--observability)
* [🧪 Testing & Validation](#-testing--validation)
* [🔒 Security](#-security)
* [📚 Documentation Structure](#-documentation-structure)
* [🗺️ Roadmap](#️-roadmap)
* [🏢 About Silism](#-about-silism)

---

## 🎯 **Overview**

**Silism Commerce 360** is a full-featured, AI-native data platform that simulates how a real e-commerce company ingests, transforms, observes, and analyzes data.

It brings together:

* **Modern data engineering:** dlt, dbt, Airflow, DuckDB, Kafka
* **AI-native interfaces:** MCP server + local LLM (Ollama)
* **Real-time analytics UI:** Streamlit dashboard
* **Production-grade observability:** Prometheus, Grafana, Loki, Jaeger
* **Containerized orchestration:** Docker + Docker Compose

This project is designed as a **reference architecture** for modern data teams who want to learn or showcase:

* Lakehouse design patterns
* Real-time + batch pipelines
* End-to-end observability
* AI-assisted data exploration
* Production-ready monitoring

All **runnable locally** with zero cloud cost — and **deployable to Databricks/Snowflake** with minimal config changes.

---

## 🛒 **Business Use Case**

The platform simulates a real e-commerce business, providing data products that answer questions a leadership team might ask:

### **Examples of business questions supported**

* "How did checkout incidents affect yesterday's revenue?"
* "Show me daily revenue and AOV by country."
* "What is our conversion rate from page view → checkout → purchase?"
* "Which customers are most impacted by SEV1 incidents?"
* "How does marketing spend correlate with traffic and purchases?"
* "What are our top-performing products by category?"
* "Show customer cohort retention rates over time."

### **Sample data sources included**

* **Orders, products, customers** (PostgreSQL OLTP database)
* **Web events & incidents** (Kafka real-time streams)
* **Payments, order items** (PostgreSQL transactional data)
* **Support tickets & marketing spend** (External API simulated with dlt)

The full data model is processed through **dbt Bronze → Silver → Gold** layers, implementing dimensional modeling best practices.

---

## 🏗️ **Architecture**

A complete data & AI ecosystem following modern data stack principles:

```
Data Sources → Ingestion → Lakehouse → Transformations → AI Query → Dashboards → Monitoring
```

### **Architectural Layers**

#### **1. Data Ingestion Layer**
* **dlt pipelines** for Postgres tables and Kafka topics ingestion.

#### **2. Storage / Lakehouse Layer**
* **DuckDB** (local development & analytics)
* **PostgreSQL** (OLTP and staging)
* **Databricks / Snowflake** (optional production mode)

#### **3. Transformation Layer**
* **dbt Core** for SQL-based transformations
* **Staging layer:** Raw ingested data with minimal changes
* **Marts layer:** Business-ready analytical models
  * Monthly revenue analytics
  * Customer journey
  * Product performance
  * Funnel analysis
  * Cohort analysis

#### **4. Orchestration Layer**
* **Apache Airflow** for workflow management
* **Astronomer Cosmos** for dbt integration
* **Dynamic DAG generation** for scalability
* **Task dependencies** and error handling

#### **5. AI & Query Layer**
* **MCP Server** (Model Context Protocol)
* **Local LLM** via Ollama (llama3.2, mistral, etc.)
* **AI-powered SQL generation** from natural language
* **Semantic layer** for business logic
* **AI tools available:**
  * `run_sql` - Execute queries
  * `list_tables` - Discover schema
  * `describe_schema` - Get table metadata
  * `explain_model` - Understand transformations
  * `ask_question` - Natural language to SQL

#### **6. Visualization Layer**
* **Streamlit dashboards** with interactive analytics
* **AI Copilot** for conversational data exploration
* **Real-time metrics** and KPIs
* **Custom visualizations** with Plotly

#### **7. Observability & Infrastructure**
* **Prometheus** - Metrics collection and storage
* **Grafana** - Unified dashboards and alerting
* **Jaeger** - Distributed tracing
* **Loki** - Log aggregation and search
* **AlertManager** - Alert routing and deduplication
* **Uptime Kuma** - Service health monitoring

**Architecture Diagram:**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATA SOURCES                                      │
│  ┌──────────────┐    ┌──────────────┐                                       │
│  │ PostgreSQL   │    │    Kafka     │                                       │
│  │     OLTP     │    │   Streams    │                                       │
│  └──────┬───────┘    └──────┬───────┘                                       │
└─────────┼────────────────────┼──────────────────────────────────────────────┘
          │                    │                    
          ▼                    ▼                    
┌─────────────────────────────────────────────────────────────────────────────┐
│                        INGESTION LAYER                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                   │
│  │  dlt Postgres│    │ dlt Kafka    │    │   Airflow    │                   │
│  │  Pipelines   │    │  Pipleines   │    │     DAGs     │                   │
│  └──────┬───────┘    └──────┬───────┘    └──────────────┘                   │
└─────────┼───────────────────┼───────────────────────────────────────────────┘
          │                   │
          ▼                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    LAKEHOUSE - Staging LAYER                                │
│                      ┌──────────────┐                                       │
│                      │  Raw Tables  │                                       │
│                      └──────┬───────┘                                       │
└─────────────────────────────┼───────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    LAKEHOUSE - Marts LAYER                                  │
│         ┌──────────────┐              ┌──────────────┐                      │
│         │   Cleaned    │              │  Conformed   │                      │
│         │    Tables    │              │  Dimensions  │                      │
│         └──────┬───────┘              └──────┬───────┘                      │
│                │                             │                              │
│                │                             │                              │
│                ▼                             ▼                              │
│                                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                   │
│  │   Revenue    │    │   Customer   │    │   Product    │                   │
│  │    Marts     │    │    Marts     │    │    Marts     │                   │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘                   │
└─────────┼───────────────────┼───────────────────┼───────────────────────────┘
          │                   │                   │
          └───────────────────┼───────────────────┘
                               ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AI LAYER                                          │
│              ┌──────────────┐    ┌──────────────┐                           │
│              │  MCP Server  │───▶│  Ollama LLM  │                           │
│              └──────┬───────┘    └──────────────┘                           │
└─────────────────────┼───────────────────────────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      PRESENTATION LAYER                                     │
│         ┌──────────────┐              ┌──────────────┐                      │
│         │  Streamlit   │              │   Grafana    │                      │
│         │  Dashboard   │              │  Dashboards  │                      │
│         └──────────────┘              └──────▲───────┘                      │
└──────────────────────────────────────────────┼──────────────────────────────┘
                                               │
┌──────────────────────────────────────────────┼─────────────────────────────┐
│                      MONITORING LAYER        │                             │
│  ┌──────────────┐    ┌──────────────┐    ┌───┴───────────┐                 │
│  │  Prometheus  │───▶│    Jaeger    │───▶│     Loki      │                 │
│  └──────────────┘    └──────────────┘    └───────────────┘                 │
└────────────────────────────────────────────────────────────────────────────┘
```


---

## ✨ **Key Features**

### 🔄 **Data Ingestion**
* **Continuous ingestion** with dlt (data load tool)
* **Real-time streaming** with Kafka for web events
* **Data quality checks** at ingestion

### 🧹 **dbt Transformations **
* **Staging layer:** Raw ingested data with audit columns and cleaned and conformed data
  * Data type standardization
  * Deduplication
  * Null handling
  * Business rule application
* **Marte layer:** Analytical marts optimized for:
  * **Revenue analytics** - Monthly, daily, product-level
  * **Customer analytics** - Segmentation, CLV, cohorts
  * **Product performance** - Sales, inventory, trends
  * **Funnel analytics** - Conversion tracking

### 🤖 **AI x Data: MCP Server**
* **Natural language to SQL** generation
* **Semantic understanding** of business questions
* **Query execution** with result analysis
* **Schema discovery** and exploration
* **Business insights** generation
* **Chat-style interface** in Streamlit
* **Local LLM** (no API costs, privacy-first)
* **Tool-based architecture** for extensibility

### 🧩 **Production-Grade Observability**
* **Distributed tracing** for ingestion & dbt runs
* **Service metrics** (Airflow, dbt, MCP, Streamlit)
* **Error & latency monitoring** with alerting
* **Log aggregation** with Loki
* **Custom business metrics** tracking
* **SLA monitoring** and alerting
* **Performance profiling** and optimization

### 📊 **Interactive Dashboards**
* **Executive dashboard** - Key business metrics
* **Revenue trends** - Time-series analysis
* **Incident impact** - Real-time monitoring
* **Customer segmentation** - RFM analysis
* **Funnel analytics** - Conversion tracking
* **Product performance** - BCG matrix visualization
* **Cohort analysis** - Retention heatmaps
* **AI Copilot** - Conversational data exploration

### 🔧 **Developer Experience**
* **One-command startup** - Cross-platform scripts
* **Hot reload** for development
* **Documentation** - Inline and external
* **Health checks** for all services
* **Error handling** and logging

---

## 🚀 **Quick Start**

### **Requirements**

* **Docker** & **Docker Compose** (latest versions)
* **8GB RAM minimum** (12GB+ recommended for full stack)
* **20GB free disk space**
* **Operating Systems:**
  * ✅ macOS (Intel & Apple Silicon)
  * ✅ Linux (Ubuntu, Debian, RHEL, etc.)
  * ✅ Windows (WSL2, Git Bash, PowerShell, Command Prompt)

### **1. Clone and Setup**

```bash
# Clone the repository
git clone https://github.com/Silism/silism-commerce-360-platform.git
cd silism-commerce-360-platform

# Copy environment template (auto-created if missing)
cp .env.example .env

# Edit environment variables (IMPORTANT: Change default passwords!)
nano .env  # or use your preferred editor
```

### **2. Launch Platform**

**Cross-platform startup scripts:**

```bash
# Linux/macOS
./start-platform.sh

# Windows (Command Prompt or PowerShell)
start-platform.bat

# Windows (Git Bash or WSL)
./start-platform.sh
```

**Script features:**
* ✅ Automatic Docker health checks
* ✅ Service dependency management
* ✅ Ollama model download (first run)
* ✅ Database initialization
* ✅ Monitoring stack setup
* ✅ Comprehensive error handling

**Manual startup (if needed):**
```bash
# Start core services only
docker-compose up -d

# Start with full monitoring stack
docker-compose -f docker-compose.yaml -f docker-compose.monitoring.yml up -d
```

### **3. Verify Installation**

```bash

# Check service status
docker ps

# View service logs
docker-compose logs -f
```

### **4. Access Services**

| Component | URL | Credentials | Description |
|-----------|-----|-------------|-------------|
| **Streamlit Dashboard** | [http://localhost:8501](http://localhost:8501) | - | Main analytics UI |
| **Airflow** | [http://localhost:8080](http://localhost:8080) | admin / (check .env) | Workflow orchestration |
| **Grafana** | [http://localhost:3001](http://localhost:3001) | admin / (check .env) | Monitoring dashboards |
| **Jaeger** | [http://localhost:16686](http://localhost:16686) | - | Distributed tracing |
| **Kafka UI** | [http://localhost:8081](http://localhost:8081) | - | Kafka management |
| **MCP Server** | [http://localhost:5000/health](http://localhost:5000/health) | - | AI service API |
| **Prometheus** | [http://localhost:9090](http://localhost:9090) | - | Metrics database |
| **Uptime Kuma** | [http://localhost:3002](http://localhost:3002) | - | Service monitoring |

### **5. Initial Data Load**

After startup, the platform automatically:
1. ✅ Initializes PostgreSQL with sample e-commerce data
2. ✅ Starts Kafka event streams

Then you must start the Airflow dag which will:
1. ✅ Triggers dlt ingestion pipelines
2. ✅ Runs dbt transformations
3. ✅ Populates DuckDB analytics database

**Monitor progress:**
* Airflow UI: Check DAG runs
* Grafana: View pipeline metrics
* Streamlit: Explore data products

---

## 📊 **Platform Components**

### 🟦 **Core Data Layer**

| Component | Purpose | Technology | Storage |
|-----------|---------|------------|---------|
| **OLTP Database** | Transactional data | PostgreSQL 15 | Persistent volume |
| **Analytics Database** | Query engine | DuckDB 0.10+ | Local file |
| **Event Streaming** | Real-time events | Apache Kafka | Persistent topics |
| **Data Ingestion** | Pipeline framework | dlt (data load tool) | State management |
| **Data Transformation** | SQL modeling | dbt Core 1.8+ | Compiled SQL |

### 🟩 **Orchestration Layer**

| Component | Purpose | Technology | Features |
|-----------|---------|------------|----------|
| **Workflow Engine** | DAG orchestration | Apache Airflow 2.8+ | Scheduler, executor |
| **dbt Integration** | Model execution | Astronomer Cosmos | Task groups, dependencies |
| **Task Management** | Parallel execution | Celery executor | Distributed workers |
| **Metadata DB** | Airflow state | PostgreSQL | Connection pooling |

### 🟧 **AI & Access Layer**

| Component | Purpose | Technology | Capabilities |
|-----------|---------|------------|--------------|
| **MCP Server** | AI gateway | Python FastAPI | REST API, tool execution |
| **LLM Engine** | Text generation | Ollama | Local inference |
| **Models** | Language models | llama3.2, mistral | SQL generation, analysis |
| **Semantic Layer** | Business logic | Custom Python | Metric definitions |

### 🟥 **Monitoring Stack**

| Component | Purpose | Technology | Data Retention |
|-----------|---------|------------|----------------|
| **Metrics** | Time-series data | Prometheus | 15 days |
| **Dashboards** | Visualization | Grafana | Real-time |
| **Logs** | Aggregation | Loki | 7 days |
| **Traces** | Distributed tracing | Jaeger | 24 hours |
| **Alerts** | Notification routing | AlertManager | Real-time |
| **Uptime** | Service health | Uptime Kuma | Historical |

### 🟪 **Presentation Layer**

| Component | Purpose | Technology | Features |
|-----------|---------|------------|----------|
| **Analytics UI** | Interactive dashboards | Streamlit | Real-time updates |
| **AI Copilot** | Chat interface | Streamlit + MCP | NL to SQL |
| **Visualizations** | Charts & graphs | Plotly | Interactive |
| **Data Explorer** | Ad-hoc queries | SQL editor | Export to CSV |

---

## 📈 **Monitoring & Observability**

### **📊 Pre-built Grafana Dashboards**

#### **1. Data Platform Overview**
* Service health status (all components)
* Resource utilization (CPU, memory, disk, network)
* Request rates and latencies
* Error rates and types
* Active connections and queries

#### **2. Airflow DAG Performance**
* DAG run duration trends
* Task success/failure rates
* Queue depths and processing times
* Scheduler performance metrics
* Worker utilization

#### **3. MCP Server Monitoring**
* AI query latency (p50, p95, p99)
* SQL generation success rates
* Tool execution metrics
* LLM inference times
* Error tracking and debugging

#### **4. Streamlit Application Performance**
* Page load times
* User session metrics
* API response times
* Cache hit rates
* Component render times


### **🚨 Alerting Rules**

#### **Critical Alerts (PagerDuty/Slack)**
* ❌ Service down (any component)
* ❌ Pipeline failure (data ingestion or transformation)
* ❌ Database connection loss
* ❌ Disk space critical (>90%)
* ❌ Memory exhaustion

#### **Warning Alerts (Slack/Email)**
* ⚠️ Slow DAG runs (>2x baseline)
* ⚠️ High error rates (>5%)
* ⚠️ Data freshness violations (>4 hours)
* ⚠️ Resource usage high (>80%)
* ⚠️ Kafka consumer lag increasing

#### **Business Alerts (Email/Dashboard)**
* 📊 Revenue drop (>20% vs previous day)
* 📊 High incident count (>10 SEV1/day)
* 📊 Low order volume (anomaly detection)
* 📊 Customer churn spike
* 📊 Product stockout detected

### **📋 Metrics Collected**

#### **Infrastructure Metrics**
* CPU usage per service
* Memory consumption and limits
* Disk I/O and space utilization
* Network throughput and errors
* Container restart counts

#### **Application Metrics**
* HTTP request rates and latencies
* Database query performance
* Cache hit/miss ratios
* Background job execution times
* API endpoint response times

#### **Business Metrics**
* Revenue (real-time and historical)
* Order counts and values
* Customer counts (active, new, churned)
* Product sales and inventory
* Conversion funnel metrics

#### **Data Quality Metrics**
* Data freshness (last update timestamp)
* Completeness (null rates)
* Accuracy (validation pass rates)
* Consistency (cross-table checks)
* Schema evolution tracking

### **🔍 Distributed Tracing**

**Trace spans captured:**
* dlt ingestion pipeline execution
* dbt model compilation and execution
* Airflow DAG and task runs
* MCP tool invocations
* SQL query execution
* LLM inference requests
* API calls (internal and external)

**Trace analysis capabilities:**
* End-to-end latency breakdown
* Bottleneck identification
* Error propagation tracking
* Dependency mapping
* Performance regression detection

---

## 🧪 **Testing & Validation**

### **Automated Test Suite**

#### **1. Service Health Checks**
```bash
curl http://localhost:5000/health        # MCP Server
curl http://localhost:8501/_stcore/health # Streamlit
curl http://localhost:9090/-/healthy     # Prometheus
curl http://localhost:3001/api/health    # Grafana
```

#### **2. dbt Model Testing**
```bash
# Run all dbt tests
docker exec silism-airflow-scheduler dbt test --project-dir /opt/airflow/include/dbt

# Test specific model
docker exec silism-airflow-scheduler dbt test --select fct_monthly_revenue

# Run data quality tests
docker exec silism-airflow-scheduler dbt test --select test_type:data
```

#### **4. AI/MCP Functionality Tests**
```bash
# Test MCP server endpoints
curl -X POST http://localhost:5000/ai/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our total revenue?"}'

# Test SQL generation
curl -X POST http://localhost:5000/ai/generate-sql \
  -H "Content-Type: application/json" \
  -d '{"question": "Show top 10 customers by revenue"}'
```


---

## 🔒 **Security**

### **🔐 Authentication & Authorization**

#### **Implemented**
* ✅ Password-protected Airflow (username/password)
* ✅ Password-protected Grafana (admin user)
* ✅ PostgreSQL authentication (user/password)
* ✅ Environment-based secrets management
* ✅ Docker network isolation

#### **Recommended for Production**
* 🔒 OAuth2/OIDC for Streamlit
* 🔒 RBAC for Airflow (role-based access control)
* 🔒 Secret manager integration (AWS Secrets Manager, HashiCorp Vault)
* 🔒 Certificate-based authentication
* 🔒 API key management for external services

### **🌐 Network Security**

#### **Current Setup**
* Internal Docker network for service communication
* Exposed ports limited to necessary services
* Service-to-service communication via internal DNS
* No external database access (localhost only)

#### **Production Recommendations**
* Network segmentation (DMZ, private subnets)
* VPC/VNET isolation
* Firewall rules (ingress/egress)
* VPN or bastion host for admin access
* DDoS protection (CloudFlare, AWS Shield)

### **📁 Data Security**

#### **Current Implementation**
* Environment variables for sensitive configuration
* Volume mounts with restricted permissions
* Database connection encryption (TLS ready)
* Secrets isolated in `.env` file (gitignored)

#### **Production Best Practices**
* Encryption at rest (database, volumes)
* Encryption in transit (TLS/SSL everywhere)
* Data masking for PII
* Audit logging for data access
* Backup encryption
* GDPR/CCPA compliance measures

### **🔍 Security Monitoring**

#### **Monitored Events**
* Failed authentication attempts
* Unusual resource usage patterns
* Service availability anomalies
* Database connection failures
* Suspicious query patterns
* Container restart events

#### **Alert Triggers**
* Multiple failed login attempts (>5 in 5 min)
* Unauthorized access attempts
* Privilege escalation attempts
* Data exfiltration patterns
* Configuration changes

### **🛡️ Vulnerability Management**

* Regular dependency updates (Dependabot)
* Container image scanning (Trivy, Snyk)
* Security patch monitoring
* CVE tracking and remediation
* Penetration testing (recommended annually)

---

## 🏢 **About Silism**

**Silism** is an independent data & AI brand creating open-source, enterprise-grade platforms, tools, and reference architectures.

### **Mission**
Help engineers, analysts, and companies adopt **modern data practices with AI-native capabilities** through:
* 📚 Open-source reference implementations
* 🎓 Educational content and tutorials
* 🛠️ Production-ready tools and frameworks
* 🤝 Community-driven development

### **Core Values**
* **Open by default** - All code is open-source
* **Production-ready** - Enterprise-grade quality
* **AI-native** - Built for the AI era
* **Community-first** - Driven by user needs
* **Cloud-agnostic** - Works everywhere

### **Get Involved**
* 🌟 Star this repo on GitHub
* 🐛 Report issues and bugs
* 💡 Suggest features and improvements
* 🤝 Contribute code and documentation
* 📢 Share your success stories
* 💬 Join our community discussions

### **Connect**
* **Website**: [silism.com](https://silism.com)
* **GitHub**: [@silism](https://github.com/Silism)
* **LinkedIn**: [Silism Tech Innovation Sphere](https://linkedin.com/company/silism-tech-innovation-sphere)
* **Twitter**: [@silism](https://x.com/silism_)
* **Youtube**: [@silism](https://www.youtube.com/@Silism.)
---

## 📄 **License**

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

---

## 🙏 **Acknowledgments**

Built with amazing open-source technologies:
* [Apache Airflow](https://airflow.apache.org/) - Workflow orchestration
* [dbt](https://www.getdbt.com/) - Data transformation
* [DuckDB](https://duckdb.org/) - Analytics database
* [Ollama](https://ollama.ai/) - Local LLM inference
* [Streamlit](https://streamlit.io/) - Data apps
* [Prometheus](https://prometheus.io/) - Monitoring
* [Grafana](https://grafana.com/) - Visualization
* [Kafka](https://kafka.apache.org/) - Event streaming

Special thanks to the open-source community for making this possible.

---

**🎯 Built with ❤️ by Silism — Empowering Data Teams with AI-Native Platforms**

