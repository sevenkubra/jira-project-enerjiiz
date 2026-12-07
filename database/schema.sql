/* =====================================================================
   Enerjiİz — Kamu Binaları Enerji Kıyaslama ve Fatura Anomali Sistemi
   Dosya     : database/schema.sql
   Veritabanı: Microsoft SQL Server 2016+ (önerilen 2019+)
   İçerik    : 5 ana tablo (Users, Buildings, Meters, Invoices, Anomalies)
   Sahipler  : Kübra & Ilgın (AGENTS.md §3)

   Kurallar (AGENTS.md §4):
     - Tablo adları PascalCase, kolon adları snake_case (İngilizce)
     - Fatura dönemi her zaman 'YYYY-MM' biçiminde
     - Metin kolonları NVARCHAR (Türkçe karakter desteği)

   Çalıştırma: SSMS / Azure Data Studio'da dosyayı açıp F5 (Execute).
   Betik tekrar çalıştırılabilir: mevcut tabloları silip yeniden oluşturur.
   UYARI: Tablolardaki TÜM VERİ silinir. Yalnızca geliştirme ortamında kullanın.
   ===================================================================== */

-- 1) Veritabanı (yoksa oluşturulur)
IF DB_ID(N'EnerjiIzDB') IS NULL
    CREATE DATABASE EnerjiIzDB;
GO

USE EnerjiIzDB;
GO

-- 2) Eski tabloları FK bağımlılığının TERS sırasıyla sil
DROP TABLE IF EXISTS dbo.Anomalies;
DROP TABLE IF EXISTS dbo.Invoices;
DROP TABLE IF EXISTS dbo.Meters;
DROP TABLE IF EXISTS dbo.Buildings;
DROP TABLE IF EXISTS dbo.Users;
GO

/* ---------------------------------------------------------------------
   3) Users — Sistem kullanıcıları ve rolleri
   --------------------------------------------------------------------- */
CREATE TABLE dbo.Users (
    user_id        INT IDENTITY(1,1) NOT NULL,
    full_name      NVARCHAR(150)     NOT NULL,
    email          NVARCHAR(150)     NOT NULL,
    password_hash  NVARCHAR(255)     NOT NULL,   -- bcrypt özeti; düz parola asla saklanmaz
    role           NVARCHAR(20)      NOT NULL,
    created_at     DATETIME2(0)      NOT NULL
        CONSTRAINT DF_Users_created_at DEFAULT SYSDATETIME(),

    CONSTRAINT PK_Users       PRIMARY KEY (user_id),
    CONSTRAINT UQ_Users_email UNIQUE (email),
    CONSTRAINT CK_Users_role  CHECK (role IN (N'ADMIN', N'ENGINEER', N'EXECUTIVE'))
);
GO

/* ---------------------------------------------------------------------
   4) Buildings — Kampüs binaları
   --------------------------------------------------------------------- */
CREATE TABLE dbo.Buildings (
    building_id       INT IDENTITY(1,1) NOT NULL,
    building_name     NVARCHAR(150)     NOT NULL,
    building_type     NVARCHAR(20)      NOT NULL,
    area_sqm          DECIMAL(10,2)     NOT NULL,   -- kapalı alan (m²)
    occupant_count    INT               NOT NULL
        CONSTRAINT DF_Buildings_occupant_count DEFAULT 0,
    efficiency_score  TINYINT           NULL,       -- 1–100; algoritma hesaplayınca dolar

    CONSTRAINT PK_Buildings PRIMARY KEY (building_id),
    CONSTRAINT CK_Buildings_building_type
        CHECK (building_type IN (N'EGITIM', N'KUTUPHANE', N'YEMEKHANE', N'IDARI')),
    CONSTRAINT CK_Buildings_area_sqm         CHECK (area_sqm > 0),
    CONSTRAINT CK_Buildings_occupant_count   CHECK (occupant_count >= 0),
    CONSTRAINT CK_Buildings_efficiency_score CHECK (efficiency_score BETWEEN 1 AND 100)
);
GO

/* ---------------------------------------------------------------------
   5) Meters — Sayaçlar / abonelikler (tesisat no)
      ELECTRICITY → kWh, WATER → m³, GAS → m³
   --------------------------------------------------------------------- */
CREATE TABLE dbo.Meters (
    meter_id       INT IDENTITY(1,1) NOT NULL,
    building_id    INT               NOT NULL,
    subscriber_no  NVARCHAR(50)      NOT NULL,   -- metin: baştaki sıfırlar korunur
    resource_type  NVARCHAR(15)      NOT NULL,

    CONSTRAINT PK_Meters PRIMARY KEY (meter_id),
    CONSTRAINT FK_Meters_Buildings
        FOREIGN KEY (building_id) REFERENCES dbo.Buildings (building_id),
    CONSTRAINT UQ_Meters_subscriber_resource UNIQUE (subscriber_no, resource_type),
    CONSTRAINT CK_Meters_resource_type
        CHECK (resource_type IN (N'ELECTRICITY', N'WATER', N'GAS'))
);
GO

CREATE INDEX IX_Meters_building_id ON dbo.Meters (building_id);
GO

/* ---------------------------------------------------------------------
   6) Invoices — Aylık faturalar
   --------------------------------------------------------------------- */
CREATE TABLE dbo.Invoices (
    invoice_id          INT IDENTITY(1,1) NOT NULL,
    meter_id            INT               NOT NULL,
    billing_period      CHAR(7)           NOT NULL,   -- 'YYYY-MM'
    consumption_amount  DECIMAL(14,3)     NOT NULL,   -- sayacın biriminde
    total_cost_tl       DECIMAL(14,2)     NOT NULL,   -- TL, vergiler dahil
    entry_method        NVARCHAR(10)      NOT NULL,
    uploaded_by         INT               NOT NULL,
    created_at          DATETIME2(0)      NOT NULL
        CONSTRAINT DF_Invoices_created_at DEFAULT SYSDATETIME(),

    CONSTRAINT PK_Invoices PRIMARY KEY (invoice_id),
    CONSTRAINT FK_Invoices_Meters
        FOREIGN KEY (meter_id) REFERENCES dbo.Meters (meter_id),
    CONSTRAINT FK_Invoices_Users
        FOREIGN KEY (uploaded_by) REFERENCES dbo.Users (user_id),

    -- Aynı sayaca aynı ay ikinci fatura girilemez (mükerrer kontrolü)
    CONSTRAINT UQ_Invoices_meter_period UNIQUE (meter_id, billing_period),

    -- 'YYYY-MM' biçimi ve geçerli ay (01–12)
    CONSTRAINT CK_Invoices_billing_period CHECK (
        billing_period LIKE '[12][0-9][0-9][0-9]-[01][0-9]'
        AND SUBSTRING(billing_period, 6, 2) BETWEEN '01' AND '12'
    ),
    CONSTRAINT CK_Invoices_consumption_amount CHECK (consumption_amount >= 0),
    CONSTRAINT CK_Invoices_total_cost_tl      CHECK (total_cost_tl >= 0),
    CONSTRAINT CK_Invoices_entry_method       CHECK (entry_method IN (N'EXCEL', N'FORM'))
);
GO

CREATE INDEX IX_Invoices_billing_period ON dbo.Invoices (billing_period);
GO

/* ---------------------------------------------------------------------
   7) Anomalies — Anomali uyarıları ve müdahale (kapatma) kayıtları
      Yalnızca WARNING / CRITICAL sonuçlar kaydedilir.
      deviation_percentage işaretlidir: + artış (kaçak şüphesi), − düşüş (sayaç arızası şüphesi)
   --------------------------------------------------------------------- */
CREATE TABLE dbo.Anomalies (
    anomaly_id            INT IDENTITY(1,1) NOT NULL,
    invoice_id            INT               NOT NULL,
    deviation_percentage  DECIMAL(7,2)      NOT NULL,
    z_score               DECIMAL(6,2)      NULL,      -- standart sapma 0 ise NULL
    severity              NVARCHAR(10)      NOT NULL,
    status                NVARCHAR(10)      NOT NULL
        CONSTRAINT DF_Anomalies_status DEFAULT N'OPEN',
    resolution_note       NVARCHAR(1000)    NULL,
    saved_amount_tl       DECIMAL(14,2)     NULL,
    resolved_by           INT               NULL,
    resolved_at           DATETIME2(0)      NULL,

    CONSTRAINT PK_Anomalies PRIMARY KEY (anomaly_id),
    CONSTRAINT FK_Anomalies_Invoices
        FOREIGN KEY (invoice_id) REFERENCES dbo.Invoices (invoice_id),
    CONSTRAINT FK_Anomalies_Users
        FOREIGN KEY (resolved_by) REFERENCES dbo.Users (user_id),

    -- Bir faturada en fazla bir anomali kaydı
    CONSTRAINT UQ_Anomalies_invoice_id UNIQUE (invoice_id),

    CONSTRAINT CK_Anomalies_severity CHECK (severity IN (N'WARNING', N'CRITICAL')),
    CONSTRAINT CK_Anomalies_status   CHECK (status IN (N'OPEN', N'RESOLVED')),
    CONSTRAINT CK_Anomalies_saved_amount_tl
        CHECK (saved_amount_tl IS NULL OR saved_amount_tl >= 0),

    -- Tutarlılık: OPEN kayıtta kapanış bilgisi olamaz;
    -- RESOLVED kayıtta not, kapatan kişi ve zaman zorunludur.
    CONSTRAINT CK_Anomalies_resolution CHECK (
        (status = N'OPEN'
            AND resolved_by IS NULL AND resolved_at IS NULL)
        OR
        (status = N'RESOLVED'
            AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL
            AND resolution_note IS NOT NULL AND LEN(resolution_note) > 0)
    )
);
GO

CREATE INDEX IX_Anomalies_status_severity ON dbo.Anomalies (status, severity);
GO

/* ---------------------------------------------------------------------
   8) Kontrol: oluşturulan tabloları listele (5 satır görünmeli)
   --------------------------------------------------------------------- */
SELECT TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;
GO 