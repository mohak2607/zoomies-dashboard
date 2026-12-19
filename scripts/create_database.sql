IF DB_ID(N'ZoomiesDB') IS NULL
BEGIN
    CREATE DATABASE [ZoomiesDB];
    PRINT 'Created ZoomiesDB.';
END
ELSE
    PRINT 'ZoomiesDB already exists.';
GO
