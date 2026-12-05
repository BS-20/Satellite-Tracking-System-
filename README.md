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

## Notes

- The Qt `.ui` files are loaded at runtime from `UI_Screens/`; keep that folder in place.
- The UI image resources are provided by `ConnectionScreens/resources_rc.py` and the assets in `Images/`.
- This is a course project. Configure SQL Server credentials and access for your own machine before running it.
