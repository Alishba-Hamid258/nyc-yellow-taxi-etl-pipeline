# NYC Yellow Taxi Data Engineering & Analytics Pipeline

An end-to-end data engineering and analytics solution designed to process, clean, and visualize multi-gigabyte NYC Yellow Taxi trip data. The pipeline handles large-scale CSV ingestion into PostgreSQL using memory-efficient chunking and provides an interactive Streamlit dashboard for real-time data exploration, containerized with Docker Compose.

---

## 📌 Features

- **Chunked ETL Processing**: Streams and ingests large datasets (~2 GB / 12M+ rows) in chunks of 100,000 to prevent out-of-memory (OOM) crashes.
- **Robust Data Cleaning & Validation**:
  - Normalizes column names and formats datetime columns (`tpep_pickup_datetime`, `tpep_dropoff_datetime`).
  - Cleans whitespace and handles missing/null values (`NaN`, `None`, empty strings).
  - Deduplicates records and filters invalid records (negative fares, passenger counts outside 1–8 range).
- **PostgreSQL Data Warehouse**: Efficient relational storage managed with SQLAlchemy and Psycopg2.
- **Interactive Streamlit Dashboard**:
  - Live summary statistics (total rows, column count, date range, average fare).
  - Data preview table.
  - Hourly trip distribution bar chart.
- **Fully Containerized**: Ready-to-run multi-container setup via Docker Compose uniting Postgres, pgAdmin 4, the data loader worker, and Streamlit.

---

## 🏗️ Architecture & Services

```
                                  +---------------------+
                                  |  Raw CSV Data       |
                                  |  (~2 GB Dataset)    |
                                  +----------+----------+
                                             |
                                    (Chunked ETL 100k)
                                             v
+-------------------+             +----------+----------+             +--------------------+
|                   |  Port 5433  |                     |  Port 5050  |                    |
|   Streamlit App   |<----------->|  PostgreSQL 16 DB   |<----------->|     pgAdmin 4      |
|    (Port 8501)    |             |   (taxi_db_data)    |             | (Web DB Management)|
+-------------------+             +---------------------+             +--------------------+
```

| Service | Container Name | Host Port | Description |
| :--- | :--- | :--- | :--- |
| **`postgres`** | `postgres_db` | `5433:5432` | PostgreSQL 16 relational database engine |
| **`loader`** | `taxi_loader` | - | Runs automated batch ETL to clean & load CSV data |
| **`app`** | `taxi_app` | `8501:8501` | Streamlit web application & exploratory dashboard |
| **`pgadmin`** | `pgadmin4_container2` | `5050:80` | Web-based database management interface |

---

## 📸 Visual Results & Streamlit Dashboard

### 1. Overview & Key Metrics
Displays live high-level summary metrics including total loaded rows, column counts, starting trip date, and average total fare amount.

![NYC Taxi Data Explorer - Key Metrics](assets/dashboard_metrics.png)

---

### 2. Cleaned Data Inspection Table
Interactive table providing a view of cleaned records stored in PostgreSQL with normalized column types, valid passenger counts, and verified fare values.

![Recent Rows Data Table](assets/recent_rows_table.png)

---

### 3. Analytics: Trip Frequency by Pickup Hour
Visual hourly trip distribution chart highlighting peak commute and travel hours across New York City.

![Trips by Pickup Hour Chart](assets/trips_by_hour_chart.png)

---

## 🗂️ Project Structure

```
NY_Taxi_Data_Project/
├── assets/                        # Screenshots & visual dashboard assets
│   ├── dashboard_metrics.png      # Key summary metrics
│   ├── recent_rows_table.png      # Cleaned data preview table
│   └── trips_by_hour_chart.png    # Trips by pickup hour bar chart
├── app.py                         # Streamlit dashboard & ETL pipeline script
├── Dockerfile                     # Docker configuration for app and ETL loader
├── docker-compose.yaml            # Multi-service container orchestration
├── requirements.txt               # Python package dependencies
├── test_data_exploration.py       # Helper script for exploratory data analysis
└── yellow_tripdata_2015-01.csv    # Raw NYC Yellow Taxi trip dataset (~2 GB)
```

---

## 🚀 Getting Started

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/) & [Docker Compose](https://docs.docker.com/compose/)
- *(Optional for local development)* Python 3.11+ and PostgreSQL installed locally.

---

### Option 1: Run with Docker Compose (Recommended)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/<your-username>/NY_Taxi_Data_Project.git
   cd NY_Taxi_Data_Project
   ```

2. **Place the raw data file:**
   Ensure `yellow_tripdata_2015-01.csv` is located in the root project directory.

3. **Start all services:**
   ```bash
   docker compose up --build
   ```

4. **Access the services:**
   - **Streamlit Web App**: [http://localhost:8501](http://localhost:8501)
   - **pgAdmin 4 Interface**: [http://localhost:5050](http://localhost:5050)
     - **Email:** `admin@admin.com`
     - **Password:** `root`
   - **PostgreSQL Direct Connection:** `localhost:5433` (User: `postgres`, Password: `postgres`, DB: `postgres`)

---

### Option 2: Run Locally (Without Docker)

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Set the connection variables (or ensure a PostgreSQL database is running):
   ```bash
   export DB_HOST="localhost"
   export DB_PORT="5432"
   export DB_NAME="postgres"
   export DB_USER="postgres"
   export DB_PASSWORD="postgres"
   ```

4. **Run the ETL Data Loader:**
   ```bash
   python app.py --load
   ```

5. **Launch the Streamlit Dashboard:**
   ```bash
   streamlit run app.py
   ```

---

## 📊 Exploratory Data Analysis (EDA)

You can run the lightweight exploration script to inspect summary statistics and sample schema:
```bash
python test_data_exploration.py
```

---

## 🛠️ Tech Stack

- **Language:** Python 3.11
- **Data Processing:** Pandas, NumPy
- **Database & ORM:** PostgreSQL 16, SQLAlchemy, Psycopg2
- **Dashboard UI:** Streamlit
- **DevOps & Containerization:** Docker, Docker Compose, pgAdmin 4
