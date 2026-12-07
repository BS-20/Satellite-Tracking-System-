/*
    Assign imported stations to separate demo satellite and ground-station operators.
    Run once in SatelliteTrackingSystem_Rebuilt for an existing database.
    Demo login (for coursework/local demonstration only):
      Username: demo_gs_operator
      Password: Demo-GS-Operator-2026!
      Username: demo_sat_operator
      Password: Demo-Sat-Operator-2026!
*/
USE [SatelliteTrackingSystem_Rebuilt];
GO
SET XACT_ABORT ON;
BEGIN TRANSACTION;

/* CNIC is optional. Remove an old unfiltered single-column UNIQUE constraint/index
   so multiple users can keep CNICNumber NULL; retain uniqueness for actual values. */
DECLARE @UniqueConstraintName SYSNAME;
DECLARE @SqlCommand NVARCHAR(4000);
WHILE 1 = 1
BEGIN
    SELECT TOP (1) @UniqueConstraintName = KC.name
    FROM sys.key_constraints KC
    INNER JOIN sys.indexes I
        ON I.object_id = KC.parent_object_id AND I.index_id = KC.unique_index_id
    INNER JOIN sys.index_columns IC
        ON IC.object_id = I.object_id AND IC.index_id = I.index_id AND IC.key_ordinal = 1
    INNER JOIN sys.columns C
        ON C.object_id = I.object_id AND C.column_id = IC.column_id
    WHERE KC.parent_object_id = OBJECT_ID(N'dbo.Users')
      AND KC.type = 'UQ'
      AND I.is_unique = 1
      AND I.has_filter = 0
      AND C.name = N'CNICNumber'
      AND (SELECT COUNT(*) FROM sys.index_columns K
           WHERE K.object_id = I.object_id AND K.index_id = I.index_id AND K.key_ordinal > 0) = 1;

    IF @UniqueConstraintName IS NULL BREAK;
    SET @SqlCommand = N'ALTER TABLE dbo.Users DROP CONSTRAINT ' + QUOTENAME(@UniqueConstraintName);
    EXEC sys.sp_executesql @SqlCommand;
    SET @UniqueConstraintName = NULL;
END;

DECLARE @UniqueIndexName SYSNAME;
WHILE 1 = 1
BEGIN
    SELECT TOP (1) @UniqueIndexName = I.name
    FROM sys.indexes I
    INNER JOIN sys.index_columns IC
        ON IC.object_id = I.object_id AND IC.index_id = I.index_id AND IC.key_ordinal = 1
    INNER JOIN sys.columns C
        ON C.object_id = I.object_id AND C.column_id = IC.column_id
    WHERE I.object_id = OBJECT_ID(N'dbo.Users')
      AND I.is_unique = 1
      AND I.is_unique_constraint = 0
      AND I.has_filter = 0
      AND C.name = N'CNICNumber'
      AND (SELECT COUNT(*) FROM sys.index_columns K
           WHERE K.object_id = I.object_id AND K.index_id = I.index_id AND K.key_ordinal > 0) = 1;

    IF @UniqueIndexName IS NULL BREAK;
    SET @SqlCommand = N'DROP INDEX ' + QUOTENAME(@UniqueIndexName) + N' ON dbo.Users';
    EXEC sys.sp_executesql @SqlCommand;
    SET @UniqueIndexName = NULL;
END;

IF NOT EXISTS
(
    SELECT 1
    FROM sys.indexes I
    INNER JOIN sys.index_columns IC
        ON IC.object_id = I.object_id AND IC.index_id = I.index_id AND IC.key_ordinal = 1
    INNER JOIN sys.columns C
        ON C.object_id = I.object_id AND C.column_id = IC.column_id
    WHERE I.object_id = OBJECT_ID(N'dbo.Users')
      AND I.is_unique = 1
      AND I.has_filter = 1
      AND C.name = N'CNICNumber'
      AND (SELECT COUNT(*) FROM sys.index_columns K
           WHERE K.object_id = I.object_id AND K.index_id = I.index_id AND K.key_ordinal > 0) = 1
)
    CREATE UNIQUE INDEX UX_Users_CNICNumber ON dbo.Users(CNICNumber)
        WHERE CNICNumber IS NOT NULL AND CNICNumber <> '';

DECLARE @DemoUserName VARCHAR(100) = 'demo_gs_operator';
DECLARE @DemoEmail VARCHAR(254) = 'demo-gs-operator@example.com';
DECLARE @DemoPasswordHash NVARCHAR(255) = N'$2b$12$2OAevW4YAlvh9Arjg3xSA.pm/Khxa1jg3TNquuHtEqBJ/LUuIt12e';
DECLARE @DemoUserID INT;
DECLARE @DemoSatelliteUserName VARCHAR(100) = 'demo_sat_operator';
DECLARE @DemoSatelliteEmail VARCHAR(254) = 'demo-sat-operator@example.com';
DECLARE @DemoSatellitePasswordHash NVARCHAR(255) = N'$2b$12$Y8oDgkP9PjeBRSOwapfxneuylkPzNPTkUQ9zm7ERcA9Kxf/xwTn/.';
DECLARE @DemoSatelliteUserID INT;

IF (SELECT COUNT(DISTINCT UserID)
    FROM dbo.Users
    WHERE UserName = @DemoUserName OR EmailAddress = @DemoEmail) > 1
    THROW 51010, 'The demo username and email belong to different user records. Resolve the conflict before running this script.', 1;

SELECT @DemoUserID = UserID
FROM dbo.Users
WHERE UserName = @DemoUserName OR EmailAddress = @DemoEmail;

IF @DemoUserID IS NULL
BEGIN
    INSERT INTO dbo.Users
        (UserName, CNICNumber, EmailAddress, FirstName, LastName, PasswordHash)
    VALUES
        (@DemoUserName, NULL, @DemoEmail, N'Demo Ground Station', N'Operator', @DemoPasswordHash);
    SET @DemoUserID = CONVERT(INT, SCOPE_IDENTITY());
END
ELSE
BEGIN
    UPDATE dbo.Users
    SET UserName = @DemoUserName,
        EmailAddress = @DemoEmail,
        FirstName = COALESCE(FirstName, N'Demo Ground Station'),
        LastName = COALESCE(LastName, N'Operator'),
        PasswordHash = COALESCE(PasswordHash, @DemoPasswordHash)
    WHERE UserID = @DemoUserID;
END;

IF (SELECT COUNT(DISTINCT UserID)
    FROM dbo.Users
    WHERE UserName = @DemoSatelliteUserName OR EmailAddress = @DemoSatelliteEmail) > 1
    THROW 51011, 'The demo satellite username and email belong to different user records. Resolve the conflict before running this script.', 1;

SELECT @DemoSatelliteUserID = UserID
FROM dbo.Users
WHERE UserName = @DemoSatelliteUserName OR EmailAddress = @DemoSatelliteEmail;

IF @DemoSatelliteUserID IS NULL
BEGIN
    INSERT INTO dbo.Users
        (UserName, CNICNumber, EmailAddress, FirstName, LastName, PasswordHash)
    VALUES
        (@DemoSatelliteUserName, NULL, @DemoSatelliteEmail, N'Demo Satellite', N'Operator', @DemoSatellitePasswordHash);
    SET @DemoSatelliteUserID = CONVERT(INT, SCOPE_IDENTITY());
END
ELSE
BEGIN
    UPDATE dbo.Users
    SET UserName = @DemoSatelliteUserName,
        EmailAddress = @DemoSatelliteEmail,
        FirstName = COALESCE(FirstName, N'Demo Satellite'),
        LastName = COALESCE(LastName, N'Operator'),
        PasswordHash = COALESCE(PasswordHash, @DemoSatellitePasswordHash)
    WHERE UserID = @DemoSatelliteUserID;
END;

IF NOT EXISTS (SELECT 1 FROM dbo.[Role] WHERE RoleName = N'User')
    INSERT INTO dbo.[Role] (RoleName, Description)
    VALUES (N'User', N'Basic authenticated account');

IF NOT EXISTS (SELECT 1 FROM dbo.[Role] WHERE RoleName = N'GroundStationOperator')
    INSERT INTO dbo.[Role] (RoleName, Description)
    VALUES (N'GroundStationOperator', N'May manage ground stations and review observation requests');

IF NOT EXISTS (SELECT 1 FROM dbo.[Role] WHERE RoleName = N'SatelliteOperator')
    INSERT INTO dbo.[Role] (RoleName, Description)
    VALUES (N'SatelliteOperator', N'May submit satellite and observation requests');

INSERT INTO dbo.UserRole (UserID, RoleID)
SELECT @DemoUserID, R.RoleID
FROM dbo.[Role] R
WHERE R.RoleName IN (N'User', N'GroundStationOperator')
  AND NOT EXISTS
      (SELECT 1 FROM dbo.UserRole UR WHERE UR.UserID = @DemoUserID AND UR.RoleID = R.RoleID);

INSERT INTO dbo.UserRole (UserID, RoleID)
SELECT @DemoSatelliteUserID, R.RoleID
FROM dbo.[Role] R
WHERE R.RoleName IN (N'User', N'SatelliteOperator')
  AND NOT EXISTS
      (SELECT 1 FROM dbo.UserRole UR WHERE UR.UserID = @DemoSatelliteUserID AND UR.RoleID = R.RoleID);

IF NOT EXISTS
(
    SELECT 1 FROM dbo.AffiliationRequest
    WHERE UserID = @DemoUserID
      AND RequestedRole = N'GroundStationOperator'
      AND RequestStatus = N'Approved'
)
    INSERT INTO dbo.AffiliationRequest
        (UserID, AdminID, RequestedRole, Organization, ProofDocuments, RequestStatus)
    VALUES
        (@DemoUserID, NULL, N'GroundStationOperator', N'SatNOGS Imported Stations',
         N'Demo account for imported reference stations.', N'Approved');

IF NOT EXISTS
(
    SELECT 1 FROM dbo.AffiliationRequest
    WHERE UserID = @DemoSatelliteUserID
      AND RequestedRole = N'SatelliteOperator'
      AND RequestStatus = N'Approved'
)
    INSERT INTO dbo.AffiliationRequest
        (UserID, AdminID, RequestedRole, Organization, ProofDocuments, RequestStatus)
    VALUES
        (@DemoSatelliteUserID, NULL, N'SatelliteOperator', N'SatNOGS Imported Satellites',
         N'Demo account for imported reference satellites.', N'Approved');

UPDATE TS
SET SubmittedByUserID = @DemoUserID
FROM dbo.TechnicalSubmission TS
INNER JOIN dbo.GroundStation GS ON GS.SubmissionID = TS.SubmissionID
WHERE TS.SubmissionType = N'GroundStationImport'
  AND TS.SStatus IN (N'Imported', N'Approved');

UPDATE TS
SET SubmittedByUserID = @DemoSatelliteUserID
FROM dbo.TechnicalSubmission TS
INNER JOIN dbo.Satellite S ON S.SubmissionID = TS.SubmissionID
WHERE TS.SubmissionType = N'SatelliteImport'
  AND TS.SStatus IN (N'Imported', N'Approved');

COMMIT TRANSACTION;

SELECT @DemoUserID AS DemoGroundStationOperatorUserID,
       (SELECT COUNT(*) FROM dbo.TechnicalSubmission TS
        INNER JOIN dbo.GroundStation GS ON GS.SubmissionID = TS.SubmissionID
        WHERE TS.SubmittedByUserID = @DemoUserID AND TS.SubmissionType = N'GroundStationImport')
        AS ImportedGroundStationsAssigned,
       @DemoSatelliteUserID AS DemoSatelliteOperatorUserID,
       (SELECT COUNT(*) FROM dbo.TechnicalSubmission TS
        INNER JOIN dbo.Satellite S ON S.SubmissionID = TS.SubmissionID
        WHERE TS.SubmittedByUserID = @DemoSatelliteUserID AND TS.SubmissionType = N'SatelliteImport')
        AS ImportedSatellitesAssigned;
GO
