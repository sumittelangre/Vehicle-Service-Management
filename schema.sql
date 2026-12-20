CREATE DATABASE IF NOT EXISTS vehicle_service CHARACTER SET utf8mb4;
USE vehicle_service;

CREATE TABLE customers (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	phone VARCHAR(15) NOT NULL, 
	email VARCHAR(120), 
	address TEXT, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (phone)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE parts (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	part_name VARCHAR(100) NOT NULL, 
	part_number VARCHAR(50) NOT NULL, 
	price NUMERIC(10, 2) NOT NULL, 
	stock_quantity INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_parts_price CHECK (price >= 0), 
	CONSTRAINT ck_parts_stock CHECK (stock_quantity >= 0), 
	UNIQUE (part_number)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	`role` VARCHAR(10) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_users_role CHECK (role IN ('admin', 'staff')), 
	UNIQUE (email)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE vehicles (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	customer_id INTEGER NOT NULL, 
	registration_number VARCHAR(15) NOT NULL, 
	vehicle_type VARCHAR(20) NOT NULL, 
	brand VARCHAR(50) NOT NULL, 
	model VARCHAR(50) NOT NULL, 
	manufacturing_year INTEGER NOT NULL, 
	fuel_type VARCHAR(20) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_vehicles_year CHECK (manufacturing_year >= 1950), 
	FOREIGN KEY(customer_id) REFERENCES customers (id), 
	UNIQUE (registration_number)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE service_bookings (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	customer_id INTEGER NOT NULL, 
	vehicle_id INTEGER NOT NULL, 
	booking_date DATETIME NOT NULL, 
	preferred_date DATE NOT NULL, 
	service_type VARCHAR(50) NOT NULL, 
	problem_description TEXT, 
	status VARCHAR(20) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id), 
	FOREIGN KEY(vehicle_id) REFERENCES vehicles (id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE service_jobs (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	booking_id INTEGER NOT NULL, 
	assigned_staff INTEGER, 
	start_date DATETIME, 
	completion_date DATETIME, 
	service_notes TEXT, 
	status VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (booking_id), 
	FOREIGN KEY(booking_id) REFERENCES service_bookings (id), 
	FOREIGN KEY(assigned_staff) REFERENCES users (id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE invoices (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	service_job_id INTEGER NOT NULL, 
	invoice_number VARCHAR(20) NOT NULL, 
	parts_total NUMERIC(10, 2) NOT NULL, 
	labour_total NUMERIC(10, 2) NOT NULL, 
	tax NUMERIC(10, 2) NOT NULL, 
	grand_total NUMERIC(10, 2) NOT NULL, 
	payment_status VARCHAR(20) NOT NULL, 
	generated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (service_job_id), 
	FOREIGN KEY(service_job_id) REFERENCES service_jobs (id), 
	UNIQUE (invoice_number)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE labour (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	service_job_id INTEGER NOT NULL, 
	description VARCHAR(200) NOT NULL, 
	hours NUMERIC(5, 2) NOT NULL, 
	hourly_rate NUMERIC(10, 2) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_labour_hours CHECK (hours > 0), 
	CONSTRAINT ck_labour_rate CHECK (hourly_rate >= 0), 
	FOREIGN KEY(service_job_id) REFERENCES service_jobs (id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE service_parts (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	service_job_id INTEGER NOT NULL, 
	part_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	unit_price NUMERIC(10, 2) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_service_parts_quantity CHECK (quantity > 0), 
	CONSTRAINT ck_service_parts_price CHECK (unit_price >= 0), 
	FOREIGN KEY(service_job_id) REFERENCES service_jobs (id), 
	FOREIGN KEY(part_id) REFERENCES parts (id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE payments (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	invoice_id INTEGER NOT NULL, 
	amount NUMERIC(10, 2) NOT NULL, 
	payment_method VARCHAR(20) NOT NULL, 
	payment_date DATETIME NOT NULL, 
	transaction_reference VARCHAR(60), 
	PRIMARY KEY (id), 
	CONSTRAINT ck_payments_amount CHECK (amount > 0), 
	FOREIGN KEY(invoice_id) REFERENCES invoices (id)
)ENGINE=InnoDB CHARSET=utf8mb4;
