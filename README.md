🏥 Hospital Management System

A full-stack web-based hospital management system built using Flask, SQLite, Jinja2, and Bootstrap.
It supports three roles — Admin, Doctor, and Patient — each with dedicated dashboards and permissions.

🚀 Features
👨‍💼 Admin

Login and role-based access

View dashboard stats: total doctors, patients, appointments

Add, update, search, and delete doctors

Manage patients

Manage departments (add/edit/delete)

View complete appointment & medical history of any patient

🩺 Doctor

Login with credentials provided by admin

Dashboard showing all appointments (daily/weekly)

Add treatment details: diagnosis, prescription, notes

Update appointment status: Completed / Cancelled

View full medical history of any assigned patient

Update availability (next 7 days)

👤 Patient

Register & login

Update profile

Search doctors by name or specialization

Book appointments (with conflict prevention)

View upcoming appointments & cancel appointments

View complete medical/treatment history

🛠️ Tech Stack
Component	Technology Used
Backend	Flask (Python)
Database	SQLite
Templates	Jinja2
Frontend	HTML, CSS, Bootstrap
Charts (optional)	Chart.js
Authentication	Role-based session management