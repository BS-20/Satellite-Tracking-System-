# Satellite Tracking System

A desktop application for browsing satellite and ground-station information and coordinating satellite observations. It is built with Python, PyQt6, and Microsoft SQL Server.

## Features

- User and administrator sign-up and sign-in
- Role-based dashboards for users, satellite operators, and ground-station operators
- Operator-role applications reviewed by an administrator
- Technical submissions for satellites and ground stations, with administrator review
- Satellite, transmitter, and ground-station browsing
- Observation requests between satellite and ground-station operators
- Approval or rejection of incoming observation requests
- Tracking-session records associated with approved observation requests

## Technology

- Python 3
- PyQt6 for the desktop UI
- `pyodbc` for SQL Server connectivity
- `bcrypt` for password hashing
- Microsoft SQL Server (the default connection targets SQL Server Express)
- Microsoft ODBC Driver 17 for SQL Server

## Requirements

1. Install Python 3 and Microsoft SQL Server (SQL Server Express is suitable).
2. Install **Microsoft ODBC Driver 17 for SQL Server** on Windows.
3. Create a Python virtual environment and install the packages:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install PyQt6 pyodbc bcrypt
   ```

## Create the database

The complete script is [`SQL_Scripts/CompleteDatabase_Project.sql`](SQL_Scripts/CompleteDatabase_Project.sql). In SQL Server Management Studio:

1. Connect to your SQL Server instance.
2. Open the script and enable **Query > SQLCMD Mode**.
3. Execute the script.

It creates `SatelliteTrackingSystem_Rebuilt` and stops if a database with that name already exists. The script does not replace an existing database. 

## Configure the connection

By default, the application connects to:

```text
Server:   localhost\SQLEXPRESS
Database: SatelliteTrackingSystem_Rebuilt
Driver:   ODBC Driver 17 for SQL Server
Auth:     Windows Trusted Connection
```

To use a different server, set `SATELLITE_TRACKING_CONNECTION_STRING` before launching the app. For example, in PowerShell:

```powershell
$env:SATELLITE_TRACKING_CONNECTION_STRING = "Driver={ODBC Driver 17 for SQL Server};Server=YOUR_SERVER;Database=SatelliteTrackingSystem_Rebuilt;Trusted_Connection=yes;"
```

Replace `YOUR_SERVER` with your SQL Server instance name.

## Run the application

From the project root, with the virtual environment activated:

```powershell
python .\ConnectionScreens\main.py
```

## Demo walkthrough

The imported SatNOGS records are reference data. Their submissions belong to the
`SatNOGS Dataset Import Service` account, which is not a sign-in account and
cannot approve observation requests. To demonstrate the complete workflow, use
stations submitted by an operator account:

1. Create an administrator account from the Admin Sign Up screen.
2. Create one user account, apply for **Ground Station Operator**, and have the
   administrator approve the application.
3. Sign in as that operator, submit a ground station for review, then approve
   its technical submission as the administrator.
4. Create a second user, apply for **Satellite Operator**, and have the
   administrator approve it. As that user, submit a satellite for review and
   have the administrator approve it; then add a transmitter to the satellite.
5. As the satellite operator, request an observation at the demo ground
   station. Choose a future date and a time that does not overlap another
   pending or approved booking.
6. Sign in as the ground station operator and approve the incoming request.
   The app creates a tracking session, updates the station counters, and both
   operators can view their related sessions from their dashboards.

## Notes

- The Qt `.ui` files are loaded at runtime from `UI_Screens/`; keep that folder in place.
- The UI image resources are provided by `ConnectionScreens/resources_rc.py` and the assets in `Images/`.
- This is a course project. Configure SQL Server credentials and access for your own machine before running it.
