CREATE DATABASE IF NOT EXISTS store_db;
USE store_db;

CREATE TABLE customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    city VARCHAR(80),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    order_status ENUM('pending', 'completed', 'cancelled') NOT NULL DEFAULT 'pending',
    total_amount DECIMAL(10, 2) NOT NULL,
    ordered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    amount_paid DECIMAL(10, 2) NOT NULL,
    payment_method ENUM('card', 'bank_transfer', 'cash', 'wallet') NOT NULL,
    payment_status ENUM('paid', 'failed', 'refunded') NOT NULL DEFAULT 'paid',
    paid_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

INSERT INTO customers (full_name, email, city, created_at) VALUES
('Ayesha Tariq', 'ayesha@example.com', 'Lahore', DATE_SUB(NOW(), INTERVAL 40 DAY)),
('Bilal Ahmed', 'bilal@example.com', 'Islamabad', DATE_SUB(NOW(), INTERVAL 20 DAY)),
('Zainab Raza', 'zainab@example.com', 'Karachi', DATE_SUB(NOW(), INTERVAL 15 DAY)),
('Hamza Khan', 'hamza@example.com', 'Multan', DATE_SUB(NOW(), INTERVAL 10 DAY));

INSERT INTO orders (customer_id, order_status, total_amount, ordered_at) VALUES
(1, 'completed', 45000.00, DATE_SUB(NOW(), INTERVAL 25 DAY)),
(1, 'completed', 30000.00, DATE_SUB(NOW(), INTERVAL 12 DAY)),
(2, 'completed', 95000.00, DATE_SUB(NOW(), INTERVAL 18 DAY)),
(3, 'completed', 20000.00, DATE_SUB(NOW(), INTERVAL 14 DAY)),
(3, 'completed', 22000.00, DATE_SUB(NOW(), INTERVAL 9 DAY)),
(3, 'completed', 18000.00, DATE_SUB(NOW(), INTERVAL 5 DAY)),
(4, 'cancelled', 50000.00, DATE_SUB(NOW(), INTERVAL 7 DAY));

INSERT INTO payments (order_id, amount_paid, payment_method, payment_status, paid_at) VALUES
(1, 45000.00, 'card', 'paid', DATE_SUB(NOW(), INTERVAL 25 DAY)),
(2, 30000.00, 'bank_transfer', 'paid', DATE_SUB(NOW(), INTERVAL 12 DAY)),
(3, 95000.00, 'card', 'paid', DATE_SUB(NOW(), INTERVAL 18 DAY)),
(4, 20000.00, 'wallet', 'paid', DATE_SUB(NOW(), INTERVAL 14 DAY)),
(5, 22000.00, 'wallet', 'paid', DATE_SUB(NOW(), INTERVAL 9 DAY)),
(6, 18000.00, 'card', 'paid', DATE_SUB(NOW(), INTERVAL 5 DAY));