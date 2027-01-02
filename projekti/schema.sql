CREATE TABLE IF NOT EXISTS countries (
  id SERIAL PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS locations (
  id SERIAL PRIMARY KEY,
  country_id INT NOT NULL REFERENCES countries(id),
  name TEXT NOT NULL,
  UNIQUE (country_id, name)
);
CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role VARCHAR(10) NOT NULL CHECK (role IN ('admin','user'))
);
CREATE TABLE IF NOT EXISTS imports (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  file_name TEXT NOT NULL,
  imported_at TIMESTAMPTZ DEFAULT now(),
  rows_total INT, rows_accepted INT, rows_rejected INT
);
CREATE TABLE IF NOT EXISTS rejected_rows (
  id SERIAL PRIMARY KEY,
  import_id INT NOT NULL REFERENCES imports(id),
  row_num INT NOT NULL,
  reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS properties (
  id SERIAL PRIMARY KEY,
  location_id INT NOT NULL REFERENCES locations(id),
  import_id INT REFERENCES imports(id),
  title TEXT NOT NULL,
  construction_year INT CHECK (construction_year BETWEEN 1800 AND 2035),
  total_floors INT CHECK (total_floors > 0),
  floor INT,
  rooms INT CHECK (rooms > 0),
  bedrooms INT CHECK (bedrooms >= 0),
  bathrooms INT CHECK (bathrooms >= 0),
  total_area NUMERIC(10,2) NOT NULL CHECK (total_area > 0),
  living_area NUMERIC(10,2) CHECK (living_area > 0),
  price_usd NUMERIC(14,2) NOT NULL CHECK (price_usd > 0),
  url TEXT UNIQUE,
  CHECK (floor <= total_floors)
);
CREATE TABLE IF NOT EXISTS predictions (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  country_id INT REFERENCES countries(id),
  total_area NUMERIC(10,2) NOT NULL,
  rooms INT,
  predicted_price NUMERIC(14,2) NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);