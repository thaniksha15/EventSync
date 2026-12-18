# EventSync – Workshop Management and Live Attendance Tracking System

EventSync is a web-based workshop management platform designed to simplify event creation, participant registration, and attendance tracking using QR codes.

It provides an easy way to manage workshops, record participant attendance, and maintain organized attendance reports.

## 🚀 Live Demo

**Live Application:** https://eventsync-d4cm.onrender.com

## ✨ Features

- **Event Management** – Create and manage workshops and events.
- **Participant Registration** – Register participants with their details.
- **QR Code Generation** – Generate unique QR codes for registered participants.
- **QR Code Scanner** – Scan QR codes to record attendance.
- **Manual Check-in** – Mark participant attendance manually.
- **Participant Search** – Search and manage participant information.
- **Attendance History** – View recorded attendance details.
- **CSV Export** – Download attendance records as CSV reports.
- **Duplicate Check-in Prevention** – Prevent repeated attendance entries.

## 🛠️ Technologies Used

| Category | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python Flask |
| Database | SQLite |
| ORM | Flask-SQLAlchemy |
| QR Code | Python QR Code Library |
| Deployment | Render |
| Version Control | Git & GitHub |

## 📂 Project Structure

```text
EventSync/
│
├── app.py
├── requirements.txt
│
├── instance/
│   └── eventsync.db
│
├── static/
│   └── js/
│       └── script.js
│
└── templates/
    ├── dashboard.html
    ├── scanner.html
    └── attendance_history.html
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/thaniksha15/EventSync.git
```

### 2. Navigate to the Project Folder

```bash
cd EventSync
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python app.py
```

### 7. Open in Browser

```text
http://127.0.0.1:5000
```

## 🔄 System Workflow

1. Create a workshop or event.
2. Register participants.
3. Generate unique QR codes.
4. Scan QR codes for participant verification.
5. Record attendance.
6. View attendance history.
7. Export attendance reports.

## 🎯 Project Objectives

- Simplify workshop management.
- Reduce manual attendance work.
- Improve attendance recording efficiency.
- Maintain organized participant records.
- Generate downloadable attendance reports.

## 🔮 Future Enhancements

- User authentication and role-based access.
- Email notifications for event registration.
- Advanced attendance analytics.
- Cloud-based database integration.

## 👩‍💻 Developer

**V. Thanikshasri**

Department of Computer Science and Engineering  
Knowledge Institute of Technology

**GitHub:** https://github.com/thaniksha15

---

⭐ If you find this project interesting, feel free to explore the repository!
