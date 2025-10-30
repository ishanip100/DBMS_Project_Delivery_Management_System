-- Create Database
CREATE DATABASE IF NOT EXISTS delivery_database;
USE delivery_database;

-- Customers
CREATE TABLE IF NOT EXISTS customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    phone VARCHAR(15)
);

-- Delivery Partners
CREATE TABLE IF NOT EXISTS deliverypartners (
    partner_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    phone VARCHAR(15),
    vehicle_no VARCHAR(20),
    rating DECIMAL(2,1)
);



-- Routes
CREATE TABLE IF NOT EXISTS route (
    route_id INT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(100),
    destination VARCHAR(100),
    distance_km DECIMAL(6,2)
);

-- Packages
CREATE TABLE IF NOT EXISTS packages (
    package_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT,
    weight DECIMAL(5,2),
    source VARCHAR(100),
    destination VARCHAR(100),
    status ENUM('Pending','In Transit','Delivered') DEFAULT 'Pending',
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- Deliveries
CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT,
    partner_id INT,
    route_id INT,
    dispatch_time DATETIME,
    delivery_time DATETIME,
    delivery_status ENUM('Pending','In Transit','Delivered') DEFAULT 'Pending',
    FOREIGN KEY (package_id) REFERENCES packages(package_id),
    FOREIGN KEY (partner_id) REFERENCES deliverypartners(partner_id),
    FOREIGN KEY (route_id) REFERENCES route(route_id)
);

-- Payments
CREATE TABLE IF NOT EXISTS payment (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    delivery_id INT,
    amount DECIMAL(10,2),
    payment_date DATE,
    method ENUM('Cash','Card','UPI'),
    FOREIGN KEY (delivery_id) REFERENCES deliveries(delivery_id)
);

-- Sample Data
INSERT INTO customers (name, email, phone) VALUES
('Ishani','ishani@email.com','9807865321'),
('Riya','riya@email.com','9876543210');

INSERT INTO deliverypartners (name, phone, vehicle_no, rating) VALUES
('Charlie','1112223333','KA12AB1234',4.5),
('David','4445556666','KL12XY5678',4.7);

INSERT INTO route (source,destination,distance_km) VALUES
('Bangalore','Vellore',50.5),
('Chennai','Mumbai',120.0);

INSERT INTO packages (customer_id,weight,source,destination) VALUES
(1,2.5,'Bangalore','Vellore'),
(2,1.2,'Chennai','Mumbai');



CREATE OR REPLACE VIEW DeliverySummary AS
SELECT dp.name AS Partner,
       COUNT(d.delivery_id) AS TotalDeliveries,
       IFNULL(AVG(TIMESTAMPDIFF(HOUR, d.dispatch_time, d.delivery_time)), 0) AS AvgDeliveryHours
FROM deliveries d
JOIN deliverypartners dp ON d.partner_id = dp.partner_id
WHERE d.status = 'Delivered' 
  AND d.dispatch_time IS NOT NULL 
  AND d.delivery_time IS NOT NULL
GROUP BY dp.partner_id;

DELIMITER $$

CREATE PROCEDURE CompleteDelivery(IN del_id INT)
BEGIN
    -- Update delivery status
    UPDATE deliveries
    SET delivery_status = 'Delivered',
        delivery_time = NOW()
    WHERE delivery_id = del_id;

    -- Update corresponding package status
    UPDATE packages p
    JOIN deliveries d ON p.package_id = d.package_id
    SET p.status = 'Delivered'
    WHERE d.delivery_id = del_id;
END$$

DELIMITER ;

DELIMITER $$

CREATE TRIGGER trg_update_package_after_delivery
AFTER UPDATE ON deliveries
FOR EACH ROW
BEGIN
    IF NEW.delivery_status = 'Delivered' THEN
        UPDATE packages
        SET status = 'Delivered'
        WHERE package_id = NEW.package_id;
    END IF;
END$$

DELIMITER ;

DELIMITER $$

CREATE TRIGGER trg_create_payment_after_delivery
AFTER UPDATE ON deliveries
FOR EACH ROW
BEGIN
    IF NEW.delivery_status = 'Delivered' THEN
        INSERT INTO payment(delivery_id, amount, payment_date, method)
        VALUES (NEW.delivery_id, 100.00, CURDATE(), 'Cash');  -- example amount
    END IF;
END$$

DELIMITER ;

DELIMITER $$

CREATE TRIGGER trg_set_in_transit_after_partner
AFTER UPDATE ON deliveries
FOR EACH ROW
BEGIN
    IF NEW.partner_id IS NOT NULL AND OLD.partner_id IS NULL THEN
        UPDATE deliveries
        SET delivery_status = 'In Transit'
        WHERE delivery_id = NEW.delivery_id;
    END IF;
END$$

