IF OBJECT_ID(N'dbo.ods_jumusic_concert', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ods_jumusic_concert (
        event_key nvarchar(100) COLLATE Latin1_General_100_BIN2 NOT NULL,
        event_datetime datetime2(0) NOT NULL,
        event_name nvarchar(300) NOT NULL,
        city nvarchar(100) NOT NULL,
        venue nvarchar(300) NOT NULL,
        event_status varchar(20) COLLATE Latin1_General_100_BIN2 NOT NULL,
        etl_created_at datetime2 NOT NULL CONSTRAINT DF_ods_jumusic_concert_created DEFAULT SYSDATETIME(),
        etl_updated_at datetime2 NOT NULL CONSTRAINT DF_ods_jumusic_concert_updated DEFAULT SYSDATETIME(),
        CONSTRAINT PK_ods_jumusic_concert PRIMARY KEY (event_key),
        CONSTRAINT CK_ods_jumusic_concert_status CHECK (
            event_status IN ('attended', 'planned', 'cancelled')
            AND DATALENGTH(event_status) = LEN(event_status)
        )
    );
END;
