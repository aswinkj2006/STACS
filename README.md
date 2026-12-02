<p align="center">
  <img src="assets/readme/hero.svg" alt="STACS — Smart Timetable and Classroom Scheduler" width="100%" />
</p>

# 🎓 STACS — Smart Timetable and Classroom Scheduler

<div align="center">

**An intelligent, constraint-aware academic timetable generation and management system built with Flask.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.3.3-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.1+-150458?style=for-the-badge&logo=pandas&logoColor=white)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Database Schema](#-database-schema)
- [Constraint Engine](#-constraint-engine)
- [User Roles](#-user-roles)
- [Getting Started](#-getting-started)
- [Project Structure](#-project-structure)
- [API Reference](#-api-reference)
- [Timetable Generation Algorithm](#-timetable-generation-algorithm)
- [Default Credentials](#-default-credentials)

---

## 🌟 Overview

STACS (Smart Timetable and Classroom Scheduler) is a full-stack web application designed for academic institutions to automate and manage timetable generation. It uses a **constraint satisfaction algorithm** with backtracking to produce conflict-free timetables, enforcing both hard and soft constraints across departments, teachers, and classrooms.

The system supports a two-role workflow:
- **Admin** configures all resources and initiates timetable generation
- **HOD (Head of Department)** reviews, approves, or rejects generated timetables

---

## ✨ Features

### Core Functionality
- 🤖 **Automated Timetable Generation** — Constraint-based backtracking algorithm that generates **3 timetable variants** per run
- ✅ **Hard & Soft Constraint Enforcement** — Real-time validation of teacher clashes, classroom conflicts, and scheduling preferences
- 🔄 **Approval Workflow** — Admin generates → HOD reviews and approves → timetable goes live
- 📊 **Master Timetable View** — Consolidated view across all departments
- 👨‍🏫 **Teacher Timetable View** — Per-teacher schedule including cross-department assignments
- 🏛️ **Classroom Timetable View** — Per-room utilization and availability tracking
- 🔁 **Substitution Management** — HOD can reassign teachers for absent periods

### Management Modules
| Module | Description |
|--------|-------------|
| **Courses** | Manage theory, practical, and blended courses with credit hours |
| **Teachers** | Register faculty with auto-generated titles (Dr./Mr./Mrs.) |
| **Departments** | Configure departments with multi-section support (A, B, C...) |
| **Classrooms** | Manage theory and lab classrooms with availability status |
| **General Data** | Configure working days, periods, breaks, and time slots |

### Data Import/Export
- 📥 **Bulk Import** via Excel / CSV (with `openpyxl` + `pandas`)
- 📤 **Export** timetables to Excel / CSV
- 🧪 Preloaded sample data for quick demos (`pre_generated_timetables.json`)

---

## 🏗️ System Architecture

```
┌──────────────────────────────────────────────────┐
│                   Browser (Client)               │
│         HTML + Vanilla JS + CSS (Glass UI)       │
└────────────────────┬─────────────────────────────┘
                     │ HTTP / JSON API
┌────────────────────▼─────────────────────────────┐
│               Flask Application                   │
│  ┌─────────────┐  ┌────────────────────────────┐ │
│  │  app.py     │  │      api_routes.py          │ │
│  │ (Page Views)│  │  (Blueprint: /api/...)      │ │
│  └─────────────┘  └────────────────────────────┘ │
│  ┌──────────────────────────────────────────────┐ │
│  │         timetable_generator.py               │ │
│  │  (Backtracking CSP + Constraint Checking)    │ │
│  └──────────────────────────────────────────────┘ │
│  ┌──────────────┐  ┌──────────┐  ┌─────────────┐ │
│  │  database.py │  │ utils.py │  │excel_handler│ │
│  └──────────────┘  └──────────┘  └─────────────┘ │
└────────────────────┬─────────────────────────────┘
                     │
┌────────────────────▼─────────────────────────────┐
│                  SQLite Database                  │
│                   (stacs.db)                      │
└──────────────────────────────────────────────────┘
```

---

## 🗃️ Database Schema

STACS uses **SQLite** with 14 relational tables:

```
users                   → Authentication (admin / hod roles)
courses                 → Course catalog (theory / practical / blended)
teachers                → Faculty registry
teacher_courses         → Teacher ↔ Course assignments (M:M)
departments             → Department definitions (per year & semester)
department_teachers     → Department ↔ Teacher assignments (M:M)
department_courses      → Department ↔ Course assignments (M:M)
classrooms              → Room registry (theory / practical)
general_data            → Working days, period counts, break counts
time_slots              → Period & break time definitions
temp_timetables         → Draft timetables (pending approval)
approved_timetables     → HOD-approved timetables
master_timetables       → Consolidated view per department
teacher_timetables      → Per-teacher consolidated schedule
classroom_timetables    → Per-classroom utilization
```

---

## ⚙️ Constraint Engine

### Hard Constraints *(must all be satisfied)*

| # | Constraint |
|---|-----------|
| 1 | No **teacher clash** within or across all timetables |
| 2 | No **classroom double-booking** within or across all timetables |
| 3 | No teacher scheduled for **more than 2 consecutive periods** |
| 4 | All courses must be assigned the **required number of periods** |
| 5 | All period slots must be filled |
| 6 | All **practical** and **blended lab** sessions must be assigned |
| 7 | Fixed-period constraints must be respected |

### Soft Constraints *(preferences, applied as warnings)*

| # | Constraint |
|---|-----------|
| 1 | At least 1 break per period for each teacher |
| 2 | Theory classes scheduled in the **morning** (periods 1–4) |
| 3 | Practical classes scheduled in the **afternoon** (periods 5–8) |
| 4 | Maximum **2 same theory classes** per day |
| 5 | Maximum **2 same practical classes** per day |

---

## 👥 User Roles

### 🔴 Admin
- Configure all academic data (courses, teachers, departments, classrooms, time slots)
- Generate timetables (produces 3 variants per run)
- View all timetable requests and their approval status
- Access master, teacher, and classroom timetable views

**Routes:** `/admin/dashboard`, `/admin/courses`, `/admin/teachers`, `/admin/departments`, `/admin/classrooms`, `/admin/general-data`, `/admin/generate-timetable`, `/admin/timetables`

### 🟢 HOD (Head of Department)
- Review pending timetables for their department
- Approve or reject timetables with comments
- View master timetable
- Check teacher and classroom availability
- Manage substitutions

**Routes:** `/hod/dashboard`, `/hod/review-timetables`, `/hod/master-timetable`, `/hod/teacher-availability`, `/hod/classroom-availability`, `/hod/substitution`

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- pip

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/aswinkj2006/STACS.git
cd STACS

# 2. Create and activate a virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt
```

### Running the Application

**Option A — Full App with all features:**
```bash
python run.py
```

**Option B — Quick Start (auto-seeds sample data):**
```bash
python quick_start.py
```

Then open your browser and navigate to: **http://localhost:5000**

### Seeding Data Manually

```bash
# Seed with full sample data
python seed_data.py

# Or seed with minimal data
python simple_seed.py
```

---

## 📁 Project Structure

```
stacs4/
│
├── app.py                       # Flask app factory, page routes, auth
├── run.py                       # Production entry point
├── quick_start.py               # Quick demo launcher with auto-seed
│
├── api_routes.py                # All REST API endpoints (Blueprint: /api)
├── database.py                  # DB init, schema, helper functions
├── timetable_generator.py       # Core CSP algorithm (backtracking)
├── excel_handler.py             # Excel/CSV import-export utilities
├── utils.py                     # Logging, section naming, helpers
│
├── seed_data.py                 # Full sample data seeder
├── simple_seed.py               # Minimal sample data seeder
├── bulk_data_import.py          # Bulk import utility
├── timetable_data_generator.py  # Pre-generates timetable fixtures
│
├── templates/
│   ├── base.html                # Shared layout (glassmorphism UI)
│   ├── index.html               # Landing page
│   ├── login.html               # Login page
│   ├── admin/                   # Admin panel templates
│   │   ├── dashboard.html
│   │   ├── courses.html
│   │   ├── teachers.html
│   │   ├── departments.html
│   │   ├── classrooms.html
│   │   ├── general_data.html
│   │   ├── generate_timetable.html
│   │   ├── timetables.html
│   │   ├── view_timetable.html
│   │   ├── edit_timetable.html
│   │   └── timetable_requests.html
│   └── hod/                     # HOD panel templates
│       ├── dashboard.html
│       ├── review_timetables.html
│       ├── approve_timetable.html
│       ├── master_timetable.html
│       ├── teacher_availability.html
│       ├── classroom_availability.html
│       └── substitution.html
│
├── static/
│   ├── css/                     # Stylesheets
│   └── js/                      # Client-side scripts
│
├── requirements.txt             # Python dependencies
├── constraints.txt              # Constraint definitions (reference doc)
├── pre_generated_timetables.json # Fixture data for demos
└── stacs.db                     # SQLite database (auto-created)
```

---

## 📡 API Reference

All API endpoints are prefixed with `/api`. The API returns JSON responses.

### Courses
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/admin/courses` | List all courses (with filters: `year`, `semester`, `type`, `search`) |
| `POST` | `/api/admin/courses` | Add a new course |
| `PUT` | `/api/admin/courses/<id>` | Update a course |
| `DELETE` | `/api/admin/courses/<id>` | Delete a course |

### Teachers
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/admin/teachers` | List all teachers (with their assigned courses) |
| `POST` | `/api/admin/teachers` | Add a new teacher |
| `PUT` | `/api/admin/teachers/<id>` | Update teacher + course assignments |
| `DELETE` | `/api/admin/teachers/<id>` | Delete a teacher |

### Departments
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/admin/departments` | List departments with teacher/course counts |
| `POST` | `/api/admin/departments` | Create department across all years/semesters + HOD user |
| `PUT` | `/api/admin/departments/<id>` | Update department details |
| `DELETE` | `/api/admin/departments/<id>` | Delete a department |

### Classrooms
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/admin/classrooms` | List classrooms with assignment details |
| `POST` | `/api/admin/classrooms` | Add a classroom |
| `PUT` | `/api/admin/classrooms/<id>` | Update classroom |
| `DELETE` | `/api/admin/classrooms/<id>` | Delete a classroom |

### General Data & Time Slots
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/admin/general-data` | Get working days & time slot configuration |
| `POST` | `/api/admin/general-data` | Save/update time slot configuration |

### Timetable Generation
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/admin/generate-timetable` | Generate 3 timetable variants for selected departments |
| `GET` | `/api/admin/timetables` | List all generated timetables |
| `GET` | `/api/admin/timetables/<id>` | Get a specific timetable |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/admin/dashboard-stats` | Get summary counts (courses, teachers, etc.) |

---

## 🧠 Timetable Generation Algorithm

STACS generates timetables using a **Constraint Satisfaction Problem (CSP)** solver with backtracking:

```
1. Load general data (working days, time slots)
2. Fetch department data (courses, teachers, classrooms)
3. Load approved timetables for cross-timetable clash detection
4. For each of 3 variants, apply a different heuristic ordering:
   - Variant 1: Prioritize high-credit courses
   - Variant 2: Prioritize theory courses first (morning preference)
   - Variant 3: Balance teacher workload across teachers
5. For each assignment:
   a. Iterate through all (day, period) slots
   b. Check hard constraints → reject if violated
   c. Check soft constraints → record warnings if violated
   d. Place assignment if valid
   e. Backtrack if no valid slot found
6. Return all valid variants for admin selection
```

### Period Calculation
| Course Type | Credits | Total Periods/Week |
|-------------|---------|-------------------|
| Theory | N | N |
| Practical | N | N |
| Blended | N | N + 2 (extra lab periods) |

---

## 🔑 Default Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| HOD – AIML | `hod_aiml` | `aiml123` |
| HOD – IT | `hod_it` | `it123` |
| HOD – CSE | `hod_cse` | `cse123` |

> **Note:** HOD accounts are auto-created when a department is added. The username follows the format `hod_<dept_code_lowercase>` and the password is `<dept_code_lowercase>123`.

> ⚠️ **Change the default `SECRET_KEY` in `app.py` before deploying to production.**

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.8+, Flask 2.3.3 |
| Database | SQLite 3 (via `sqlite3` module) |
| Authentication | Flask sessions + Werkzeug password hashing |
| Data Processing | Pandas 2.1+, openpyxl 3.1+ |
| Frontend | HTML5, Vanilla JavaScript, CSS3 (Glassmorphism) |
| Templating | Jinja2 3.1.2 |

---

## 📝 License

This project is open-source and available under the [MIT License](LICENSE).

---

<div align="center">
Built with ❤️ for academic scheduling automation
</div>
