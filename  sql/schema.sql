-- ============= DIM TABLES =============

DROP TABLE IF EXISTS dim_date CASCADE;
CREATE TABLE dim_date (
    date_id SERIAL PRIMARY KEY,
    date DATE,
    year INT,
    month INT,
    day INT
);

DROP TABLE IF EXISTS dim_product CASCADE;
CREATE TABLE dim_product (
    product_id SERIAL PRIMARY KEY,
    product_name TEXT,
    category TEXT
);

DROP TABLE IF EXISTS dim_region CASCADE;
CREATE TABLE dim_region (
    region_id SERIAL PRIMARY KEY,
    region_name TEXT,
    country TEXT
);

DROP TABLE IF EXISTS dim_farm CASCADE;
CREATE TABLE dim_farm (
    farm_id SERIAL PRIMARY KEY,
    farm_name TEXT,
    region_id INT REFERENCES dim_region(region_id)
);

-- ============= FACT TABLES =============

DROP TABLE IF EXISTS fact_sales CASCADE;
CREATE TABLE fact_sales (
    sale_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES dim_date(date_id),
    product_id INT REFERENCES dim_product(product_id),
    region_id INT REFERENCES dim_region(region_id),
    farm_id INT REFERENCES dim_farm(farm_id),
    quantity NUMERIC,
    price NUMERIC,
    total_amount NUMERIC
);

DROP TABLE IF EXISTS fact_weather CASCADE;
CREATE TABLE fact_weather (
    weather_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES dim_date(date_id),
    region_id INT REFERENCES dim_region(region_id),
    temperature NUMERIC,
    humidity NUMERIC,
    precipitation NUMERIC
);

DROP TABLE IF EXISTS fact_currency CASCADE;
CREATE TABLE fact_currency (
    currency_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES dim_date(date_id),
    usd_rate NUMERIC,
    eur_rate NUMERIC,
    rub_rate NUMERIC
);

DROP TABLE IF EXISTS fact_logistics CASCADE;
CREATE TABLE fact_logistics (
    logistics_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES dim_date(date_id),
    region_id INT REFERENCES dim_region(region_id),
    distance_km NUMERIC,
    delivery_time_hours NUMERIC,
    fuel_cost NUMERIC,
    delay_hours NUMERIC
);

DROP TABLE IF EXISTS fact_prices CASCADE;
CREATE TABLE fact_prices (
    price_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES dim_date(date_id),
    product_id INT REFERENCES dim_product(product_id),
    region_id INT REFERENCES dim_region(region_id),
    avg_wholesale_price NUMERIC,
    avg_retail_price NUMERIC
);

DROP TABLE IF EXISTS fact_supply CASCADE;
CREATE TABLE fact_supply (
    supply_id SERIAL PRIMARY KEY,
    date_id INT REFERENCES dim_date(date_id),
    product_id INT REFERENCES dim_product(product_id),
    region_id INT REFERENCES dim_region(region_id),
    farm_id INT REFERENCES dim_farm(farm_id),
    supply_volume NUMERIC,
    supply_cost NUMERIC
);
