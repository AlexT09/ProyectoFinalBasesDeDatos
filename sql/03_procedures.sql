-- 03_procedures.sql
USE olist;

DELIMITER $$

-- Registra un pedido con un item y su pago en una sola transaccion.
-- Si algo falla (cliente, producto o vendedor inexistente, id repetido, etc.)
-- se hace ROLLBACK y no queda nada guardado.
CREATE PROCEDURE sp_registrar_pedido(
    IN p_order_id     CHAR(32),
    IN p_customer_id  CHAR(32),
    IN p_product_id   CHAR(32),
    IN p_seller_id    CHAR(32),
    IN p_price        DECIMAL(10,2),
    IN p_freight      DECIMAL(10,2),
    IN p_payment_type VARCHAR(20),
    IN p_installments INT
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    INSERT INTO pedido (order_id, customer_id, order_status, order_purchase_timestamp)
    VALUES (p_order_id, p_customer_id, 'created', NOW());

    INSERT INTO item_pedido (order_id, order_item_id, product_id, seller_id, price, freight_value)
    VALUES (p_order_id, 1, p_product_id, p_seller_id, p_price, p_freight);

    INSERT INTO pago (order_id, payment_sequential, payment_type, payment_installments, payment_value)
    VALUES (p_order_id, 1, p_payment_type, p_installments, fn_total_pedido(p_order_id));

    COMMIT;
END$$

-- Cancela un pedido que aun no fue entregado ni cancelado.
CREATE PROCEDURE sp_cancelar_pedido(IN p_order_id CHAR(32))
BEGIN
    DECLARE v_estado VARCHAR(20);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    SELECT order_status INTO v_estado
    FROM pedido
    WHERE order_id = p_order_id
    FOR UPDATE;

    IF v_estado IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'El pedido no existe';
    END IF;

    IF v_estado IN ('delivered', 'canceled') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'El pedido ya fue entregado o cancelado';
    END IF;

    UPDATE pedido
    SET order_status = 'canceled'
    WHERE order_id = p_order_id;

    COMMIT;
END$$

DELIMITER ;
