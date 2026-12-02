-- 01_schema.sql
-- Proyecto Final Bases de Datos - Dataset Olist (MySQL 8)
-- Los nombres de columnas coinciden con los encabezados de los CSV
-- para facilitar la carga en 06_seed.sql.
-- Normalizado hasta 3FN: ciudad y estado dependen del prefijo postal,
-- por eso viven en la tabla ubicacion y no en cliente / vendedor.

CREATE DATABASE IF NOT EXISTS olist;
USE olist;

CREATE TABLE ubicacion (
    zip_code_prefix CHAR(5) PRIMARY KEY,
    city            VARCHAR(100) NOT NULL,
    state           CHAR(2)      NOT NULL
);

CREATE TABLE cliente (
    customer_id              CHAR(32) PRIMARY KEY,
    customer_unique_id       CHAR(32),
    customer_zip_code_prefix CHAR(5),
    FOREIGN KEY (customer_zip_code_prefix) REFERENCES ubicacion(zip_code_prefix)
);

CREATE TABLE vendedor (
    seller_id              CHAR(32) PRIMARY KEY,
    seller_zip_code_prefix CHAR(5),
    FOREIGN KEY (seller_zip_code_prefix) REFERENCES ubicacion(zip_code_prefix)
);

CREATE TABLE categoria (
    product_category_name         VARCHAR(100) PRIMARY KEY,
    product_category_name_english VARCHAR(100)
);

CREATE TABLE producto (
    product_id                 CHAR(32) PRIMARY KEY,
    product_category_name      VARCHAR(100),
    product_name_lenght        INT,
    product_description_lenght INT,
    product_photos_qty         INT,
    product_weight_g           INT,
    product_length_cm          INT,
    product_height_cm          INT,
    product_width_cm           INT,
    FOREIGN KEY (product_category_name) REFERENCES categoria(product_category_name)
);

CREATE TABLE pedido (
    order_id                      CHAR(32) PRIMARY KEY,
    customer_id                   CHAR(32),
    order_status                  VARCHAR(20),
    order_purchase_timestamp      DATETIME,
    order_approved_at             DATETIME,
    order_delivered_carrier_date  DATETIME,
    order_delivered_customer_date DATETIME,
    order_estimated_delivery_date DATETIME,
    FOREIGN KEY (customer_id) REFERENCES cliente(customer_id),
    CONSTRAINT chk_pedido_estado CHECK (order_status IN
        ('created','approved','invoiced','processing','shipped','delivered','unavailable','canceled'))
);

CREATE TABLE item_pedido (
    order_id            CHAR(32),
    order_item_id       INT,
    product_id          CHAR(32),
    seller_id           CHAR(32),
    shipping_limit_date DATETIME,
    price               DECIMAL(10,2),
    freight_value       DECIMAL(10,2),
    PRIMARY KEY (order_id, order_item_id),
    FOREIGN KEY (order_id)   REFERENCES pedido(order_id),
    FOREIGN KEY (product_id) REFERENCES producto(product_id),
    FOREIGN KEY (seller_id)  REFERENCES vendedor(seller_id)
);

CREATE TABLE pago (
    order_id             CHAR(32),
    payment_sequential   INT,
    payment_type         VARCHAR(20),
    payment_installments INT,
    payment_value        DECIMAL(10,2),
    PRIMARY KEY (order_id, payment_sequential),
    FOREIGN KEY (order_id) REFERENCES pedido(order_id)
);

CREATE TABLE resena (
    review_id               CHAR(32),
    order_id                CHAR(32),
    review_score            INT,
    review_comment_title    VARCHAR(255),
    review_comment_message  TEXT,
    review_creation_date    DATETIME,
    review_answer_timestamp DATETIME,
    PRIMARY KEY (review_id, order_id),
    FOREIGN KEY (order_id) REFERENCES pedido(order_id)
);
