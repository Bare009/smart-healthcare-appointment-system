# 🏥 Healthcare Appointment System

An AI-powered healthcare appointment management system built with **Streamlit**, **MySQL**, **Google Gemini AI**, and **Redis**. Patients describe their symptoms, Gemini AI predicts the disease & urgency, and the system auto-assigns a doctor and schedules an appointment based on priority.

---

## 📑 Table of Contents

- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Prerequisites](#-prerequisites)
- [Step-by-Step Setup](#-step-by-step-setup)
  - [1. Clone the Repository](#1-clone-the-repository)
  - [2. Create a Virtual Environment](#2-create-a-virtual-environment)
  - [3. Install Python Dependencies](#3-install-python-dependencies)
  - [4. Set Up MySQL Database](#4-set-up-mysql-database)
  - [5. Get a Gemini API Key](#5-get-a-gemini-api-key)
  - [6. Create the .env File](#6-create-the-env-file)
  - [7. (Optional) Install Redis](#7-optional-install-redis)
  - [8. Run the Application](#8-run-the-application)
- [Pages Overview](#-pages-overview)
- [Doctor Login Credentials](#-doctor-login-credentials)
- [Database Schema](#-database-schema)
- [Troubleshooting](#-troubleshooting)

---

## ✨ Features

| Feature | Description |
|---|---|
| **Patient Portal** | Register/login, describe symptoms, book appointments |
| **AI Diagnosis** | Google Gemini analyzes symptoms → predicts disease, urgency (1-10), suggests specialization |
| **Priority Queue** | Appointments sorted by urgency level (high → medium → low) |
| **Auto Doctor Assignment** | System picks the best-fit doctor based on specialization & availability |
| **Doctor Portal** | Doctors login, view assigned patients, write medical records & prescriptions |
| **Analytics Dashboard** | Charts for disease frequency, doctor workload, urgency distribution |
| **Audit Log** | MySQL triggers + application-level logging of all actions |
| **Redis Store** | All Gemini AI responses stored in Redis (viewable in UI) |
| **Feedback System** | Patients rate and review completed appointments |

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit (Python) |
| Backend Database | MySQL 8.0+ |
| AI Engine | Google Gemini 2.5 Flash |
| NoSQL Store | Redis |
| Language | Python 3.10+ |

---

## 📁 Project Structure

```
healthcare-appointment-system/
├── app.py                      # Main entry — Patient Portal (login/register + booking)
├── config.py                   # All configuration (DB, Gemini, Redis)
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (you create this)
│
├── database/
│   ├── connection.py           # MySQL connection pool & query helper
│   ├── schema.sql              # Core tables (10 tables)
│   ├── seed_data.sql           # Sample doctors, specializations, diseases
│   ├── migration_v2.sql        # Audit log table, password column, views
│   └── triggers.sql            # MySQL triggers for auto audit logging
│
├── services/
│   ├── patient_service.py      # Patient CRUD, registration, login
│   ├── symptom_service.py      # Save patient symptoms
│   ├── gemini_service.py       # Gemini AI analysis + Redis storage
│   ├── appointment_service.py  # Appointment creation, scheduling, queue
│   ├── medical_service.py      # Medical records, prescriptions, feedback
│   ├── analytics_service.py    # Analytics queries (charts/stats)
│   └── audit_service.py        # Audit log helper
│
└── pages/
    ├── 1_Appointments.py       # Live appointment queue (priority-sorted)
    ├── 2_Doctor_Portal.py      # Doctor login & dashboard
    ├── 4_Analytics.py          # Analytics & charts
    ├── 5_Audit_Log.py          # Audit log viewer
    └── 6_Redis_Store.py        # Redis data viewer
```

---

## 📋 Prerequisites

Make sure you have the following installed before starting:

| Software | Version | Download Link |
|---|---|---|
| **Python** | 3.10 or higher | https://www.python.org/downloads/ |
| **MySQL Server** | 8.0 or higher | https://dev.mysql.com/downloads/installer/ |
| **Git** | Any recent version | https://git-scm.com/downloads |
| **Redis** _(optional)_ | 5.0+ | See [Step 7](#7-optional-install-redis) |

> **Note:** During MySQL installation, remember the **root password** you set. You'll need it below.

---

## 🚀 Step-by-Step Setup

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd healthcare-appointment-system
```

Or if you already have the folder, just open a terminal inside it.

---

### 2. Create a Virtual Environment

**Windows (PowerShell/CMD):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

> You should see `(venv)` at the start of your terminal prompt after activation.

---

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs: `streamlit`, `mysql-connector-python`, `google-generativeai`, `python-dotenv`, `pandas`, `redis`

---

### 4. Set Up MySQL Database

#### 4a. Open MySQL CLI

```bash
mysql -u root -p
```
Enter your MySQL root password when prompted.

#### 4b. Create the database and user

Run these commands inside the MySQL shell:

```sql
CREATE DATABASE healthcare_db;

CREATE USER 'healthcare_user'@'localhost' IDENTIFIED BY 'your_password_here';
GRANT ALL PRIVILEGES ON healthcare_db.* TO 'healthcare_user'@'localhost';
FLUSH PRIVILEGES;

EXIT;
```

> **Important:** Replace `your_password_here` with any password you choose. You'll put this same password in the `.env` file later.

#### 4c. Run the SQL scripts (in this exact order)

Run these one-by-one from your **system terminal** (not MySQL shell). Each will ask for the password you set in 4b:

**Script 1 — Create all tables:**
```bash
mysql -u healthcare_user -p healthcare_db < database/schema.sql
```

**Script 2 — Insert sample doctors, specializations, diseases:**
```bash
mysql -u healthcare_user -p healthcare_db < database/seed_data.sql
```

**Script 3 — Add audit_log table, password column, and views:**
```bash
mysql -u healthcare_user -p healthcare_db < database/migration_v2.sql
```

**Script 4 — (Optional) Create triggers for auto audit logging:**
```bash
mysql -u root -p healthcare_db < database/triggers.sql
```
> Triggers require `SUPER` privilege, so use the **root** user here. If it fails, skip it — the app logs via application code instead.

#### 4d. Verify everything is set up

```bash
mysql -u healthcare_user -p healthcare_db -e "SHOW TABLES;"
```

You should see **11 tables**:
```
+-------------------------+
| Tables_in_healthcare_db |
+-------------------------+
| appointments            |
| audit_log               |
| diseases                |
| doctors                 |
| feedback                |
| medical_records         |
| patients                |
| predictions             |
| prescriptions           |
| specializations         |
| symptoms                |
+-------------------------+
```

---

### 5. Get a Gemini API Key

1. Go to **https://aistudio.google.com/apikey**
2. Sign in with your Google account
3. Click **"Create API Key"**
4. Copy the key — you'll need it in the next step

> This is **free** and provides generous usage for a lab project.

---

### 6. Create the `.env` File

Create a file named `.env` in the **project root** directory (same folder as `app.py`):

**Windows (PowerShell):**
```powershell
New-Item .env -ItemType File
notepad .env
```

**macOS / Linux:**
```bash
touch .env
nano .env
```

Paste this content into the `.env` file:

```env
# MySQL Database
DB_HOST=localhost
DB_USER=healthcare_user
DB_PASSWORD=your_password_here
DB_NAME=healthcare_db
DB_PORT=3306

# Google Gemini AI
GEMINI_API_KEY=your_gemini_api_key_here

# Redis (optional — app works without it)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
```

**Replace these two values:**
- `your_password_here` → the MySQL password from Step 4b
- `your_gemini_api_key_here` → the API key from Step 5

> **Do NOT** put quotes around the values. Just paste them directly.

---

### 7. (Optional) Install Redis

Redis stores all Gemini AI responses for viewing in the Redis Store page. **The app works fully without Redis** — it gracefully skips Redis storage if unavailable.

#### Option A: Windows Native Installer
1. Download the `.msi` from https://github.com/tporadowski/redis/releases
2. Install it — Redis runs automatically as a Windows service

#### Option B: Docker (Any OS)
```bash
docker run -d --name redis -p 6379:6379 redis:latest
```

#### Option C: WSL (Windows Subsystem for Linux)
```bash
wsl
sudo apt update && sudo apt install redis-server -y
sudo service redis-server start
```

#### Verify Redis is running
```bash
python -c "import redis; r = redis.Redis(); r.ping(); print('Redis is running!')"
```

If you see `Redis is running!`, you're good. If it fails, that's okay — the app still works.

---

### 8. Run the Application

```bash
streamlit run app.py
```

The app opens in your browser at **http://localhost:8501**.

You should see the **Patient Portal** login page. Register a new account to get started!

---

## 📄 Pages Overview

| # | Page | What it does |
|---|---|---|
| 🏠 | **Patient Portal** (Home) | Login / Register → Describe symptoms → AI analyzes → Auto-books appointment. View upcoming & past appointments. |
| 1 | **Appointments** | Live priority queue showing all appointments sorted by urgency (high → medium → low). |
| 2 | **Doctor Portal** | Doctor login → View assigned patients → Mark appointments complete → Write diagnosis & prescriptions. |
| 4 | **Analytics** | Interactive charts — disease frequency, doctor workload, urgency distribution, daily trends. |
| 5 | **Audit Log** | Full activity log with filters by action type, table, date range. |
| 6 | **Redis Store** | Browse all Gemini AI responses stored in Redis with filters and search. |

---

## 🔑 Doctor Login Credentials

These are hardcoded for the lab project. Use them on the **Doctor Portal** page:

| Doctor Name | Password | Specialization |
|---|---|---|
| Dr. Anjali Mehta | `anjali@123` | Neurology |
| Dr. Arun Reddy | `arun@123` | Cardiology |
| Dr. Kavita Joshi | `kavita@123` | ENT |
| Dr. Neha Gupta | `neha@123` | Dermatology |
| Dr. Priya Sharma | `priya@123` | General Medicine |
| Dr. Ramesh Rao | `ramesh@123` | Cardiology |
| Dr. Suresh Kumar | `suresh@123` | General Medicine |
| Dr. Vikram Singh | `vikram@123` | Orthopedics |

**Patient login:** Register a new account on the home page with your phone number and password.

---

## 🗄 Database Schema

The system uses **11 MySQL tables** + **3 views**:

### Tables

```
specializations ──┐
                   ├──→ doctors ──→ appointments ──→ medical_records ──→ prescriptions
diseases          │         ↑              ↑
                   │         │              │
patients ─────────┘    symptoms ──→ predictions
    │                                       
    └──→ feedback
    
audit_log (standalone — logs all activity)
```

| Table | Purpose |
|---|---|
| `specializations` | Medical specializations (Cardiology, Neurology, etc.) |
| `doctors` | Doctor profiles linked to specializations |
| `patients` | Patient profiles with login credentials |
| `symptoms` | Raw symptom text submitted by patients |
| `diseases` | Reference disease list |
| `predictions` | AI-generated diagnosis results |
| `appointments` | Scheduled appointments with urgency |
| `medical_records` | Doctor-written diagnosis after consultation |
| `prescriptions` | Medicines prescribed per record |
| `feedback` | Patient ratings and reviews |
| `audit_log` | Activity tracking for all operations |

### Views

| View | Purpose |
|---|---|
| `v_doctor_workload` | Appointment count per doctor with status breakdown |
| `v_disease_frequency` | Most common predicted diseases with avg urgency |
| `v_daily_summary` | Daily appointment count split by priority level |

### Key DBMS Concepts Demonstrated

- **Joins:** INNER JOIN, LEFT JOIN across doctors/specializations/appointments
- **Triggers:** 5 triggers for auto audit logging
- **Views:** 3 pre-built analytical views
- **Indexes:** On urgency, date, status, phone for fast queries
- **Transactions:** Appointment booking uses atomic transactions
- **Connection Pooling:** 5-connection MySQL pool
- **Constraints:** CHECK, UNIQUE, FOREIGN KEY, ENUM
- **Normalization:** Tables are in 3NF

---

## 🔧 Troubleshooting

### "Database connection failed"
- Make sure MySQL server is running (`net start mysql` on Windows, `sudo service mysql start` on Linux)
- Verify `.env` has the correct `DB_PASSWORD` and `DB_USER`
- Check the database exists: `mysql -u root -p -e "SHOW DATABASES;"`

### "GEMINI_API_KEY not set" or AI analysis fails
- Check `.env` has `GEMINI_API_KEY=your_key` (no quotes around the key)
- The app has a **fallback mode** — if Gemini fails, it generates a basic response so the appointment still gets created

### "Redis connection refused"
- This is **normal** if Redis is not installed — the app works fine without it
- The Redis Store page will show a connection error with install instructions
- To install Redis, see [Step 7](#7-optional-install-redis)

### Port 8501 already in use
```bash
streamlit run app.py --server.port 8502
```

### MySQL "Access denied for user"
Re-grant permissions from the MySQL root shell:
```sql
mysql -u root -p
GRANT ALL PRIVILEGES ON healthcare_db.* TO 'healthcare_user'@'localhost';
FLUSH PRIVILEGES;
```

### Triggers fail to create
Requires `SUPER` privilege. As root:
```sql
SET GLOBAL log_bin_trust_function_creators = 1;
```
Then re-run `mysql -u root -p healthcare_db < database/triggers.sql`.

If it still fails, **skip it** — the app logs everything through application code (`services/audit_service.py`).

### "ModuleNotFoundError: No module named 'xxx'"
Make sure your virtual environment is activated:
```bash
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
```

---

## 📜 Quick Start (TL;DR)

```bash
# Clone & setup
git clone <repo-url>
cd healthcare-appointment-system
python -m venv venv
venv\Scripts\activate                # Windows
pip install -r requirements.txt

# Database (run in MySQL as root)
# CREATE DATABASE healthcare_db;
# CREATE USER 'healthcare_user'@'localhost' IDENTIFIED BY 'yourpass';
# GRANT ALL PRIVILEGES ON healthcare_db.* TO 'healthcare_user'@'localhost';

# Run SQL scripts (from system terminal)
mysql -u healthcare_user -p healthcare_db < database/schema.sql
mysql -u healthcare_user -p healthcare_db < database/seed_data.sql
mysql -u healthcare_user -p healthcare_db < database/migration_v2.sql
mysql -u root -p healthcare_db < database/triggers.sql

# Create .env with DB_PASSWORD and GEMINI_API_KEY

# Launch
streamlit run app.py
```

---

> Built as a **DBMS Lab Project** — demonstrates MySQL (joins, triggers, views, indexing, transactions, connection pooling), NoSQL (Redis), and AI integration (Google Gemini).
