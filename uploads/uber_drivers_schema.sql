CREATE TABLE drivers (
    driver_id INTEGER PRIMARY KEY,
    national_id TEXT UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    phone_number TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    date_of_birth TEXT,
    join_date TEXT NOT NULL,
    driver_status TEXT DEFAULT 'active',
    vehicle_type TEXT DEFAULT 'economy',
    city TEXT,
    rating REAL DEFAULT 5.0,
    total_earnings REAL DEFAULT 0.00,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE vehicles (
    vehicle_id INTEGER PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    plate_number TEXT UNIQUE NOT NULL,
    make TEXT NOT NULL,
    model TEXT NOT NULL,
    year INTEGER,
    color TEXT,
    vehicle_status TEXT DEFAULT 'active',
    insurance_expiry TEXT,
    last_inspection_date TEXT,
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE CASCADE
);

CREATE TABLE trips (
    trip_id INTEGER PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    passenger_id INTEGER NOT NULL,
    vehicle_id INTEGER NOT NULL,
    start_location TEXT NOT NULL,
    end_location TEXT NOT NULL,
    start_latitude REAL,
    start_longitude REAL,
    end_latitude REAL,
    end_longitude REAL,
    trip_date TEXT NOT NULL,
    trip_status TEXT DEFAULT 'completed',
    distance_km REAL NOT NULL,
    duration_minutes INTEGER NOT NULL,
    base_fare REAL NOT NULL,
    distance_fare REAL NOT NULL,
    time_fare REAL NOT NULL,
    surge_multiplier REAL DEFAULT 1.0,
    total_fare REAL NOT NULL,
    driver_earnings REAL NOT NULL,
    payment_method TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id),
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id)
);

CREATE TABLE ratings (
    rating_id INTEGER PRIMARY KEY,
    trip_id INTEGER NOT NULL,
    driver_id INTEGER NOT NULL,
    passenger_id INTEGER NOT NULL,
    driver_rating INTEGER,
    passenger_rating INTEGER,
    driver_comment TEXT,
    passenger_comment TEXT,
    rating_date TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (trip_id) REFERENCES trips(trip_id),
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id)
);

CREATE TABLE frequent_routes (
    route_id INTEGER PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    start_location TEXT NOT NULL,
    end_location TEXT NOT NULL,
    trip_count INTEGER DEFAULT 1,
    total_earnings REAL DEFAULT 0.00,
    avg_rating REAL,
    last_trip_date TEXT,
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id)
);

CREATE TABLE daily_earnings (
    earning_id INTEGER PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    earning_date TEXT NOT NULL,
    total_trips INTEGER DEFAULT 0,
    total_online_hours REAL DEFAULT 0.00,
    total_earnings REAL DEFAULT 0.00,
    cash_earnings REAL DEFAULT 0.00,
    digital_earnings REAL DEFAULT 0.00,
    surge_earnings REAL DEFAULT 0.00,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id),
    UNIQUE(driver_id, earning_date)
);

CREATE TABLE driver_activities (
    activity_id INTEGER PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    activity_date TEXT NOT NULL,
    online_minutes INTEGER DEFAULT 0,
    active_minutes INTEGER DEFAULT 0,
    acceptance_rate REAL DEFAULT 0.00,
    cancellation_rate REAL DEFAULT 0.00,
    completed_trips INTEGER DEFAULT 0,
    FOREIGN KEY (driver_id) REFERENCES drivers(driver_id)
);