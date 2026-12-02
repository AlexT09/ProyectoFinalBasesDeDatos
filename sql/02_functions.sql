-- 02_functions.sql
USE olist;

DELIMITER $$

-- Total de un pedido: suma de precio + flete de todos sus items
CREATE FUNCTION fn_total_pedido(p_order_id CHAR(32))
RETURNS DECIMAL(10,2)
READS SQL DATA
BEGIN
    DECLARE v_total DECIMAL(10,2);

    SELECT IFNULL(SUM(price + freight_value), 0)
    INTO v_total
    FROM item_pedido
    WHERE order_id = p_order_id;

    RETURN v_total;
END$$

-- Dias de retraso de la entrega respecto a la fecha estimada
-- Devuelve NULL si el pedido aun no tiene fecha de entrega y 0 si llego a tiempo
CREATE FUNCTION fn_dias_retraso(p_order_id CHAR(32))
RETURNS INT
READS SQL DATA
BEGIN
    DECLARE v_estimada DATETIME;
    DECLARE v_entrega  DATETIME;

    SELECT order_estimated_delivery_date, order_delivered_customer_date
    INTO v_estimada, v_entrega
    FROM pedido
    WHERE order_id = p_order_id;

    IF v_entrega IS NULL OR v_estimada IS NULL THEN
        RETURN NULL;
    END IF;

    RETURN GREATEST(DATEDIFF(v_entrega, v_estimada), 0);
END$$

DELIMITER ;
