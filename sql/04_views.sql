-- 04_views.sql
USE olist;

-- Ventas por categoria (combina item_pedido, producto y categoria)
CREATE VIEW vw_ventas_por_categoria AS
SELECT
    COALESCE(c.product_category_name_english, p.product_category_name, 'sin_categoria') AS categoria,
    COUNT(*)             AS items_vendidos,
    SUM(i.price)         AS ventas,
    SUM(i.freight_value) AS flete
FROM item_pedido i
JOIN producto p ON p.product_id = i.product_id
LEFT JOIN categoria c ON c.product_category_name = p.product_category_name
GROUP BY COALESCE(c.product_category_name_english, p.product_category_name, 'sin_categoria');

-- Pedidos entregados despues de la fecha estimada (combina pedido, cliente y ubicacion)
CREATE VIEW vw_pedidos_con_retraso AS
SELECT
    o.order_id,
    u.city  AS customer_city,
    u.state AS customer_state,
    o.order_estimated_delivery_date,
    o.order_delivered_customer_date,
    fn_dias_retraso(o.order_id) AS dias_retraso
FROM pedido o
JOIN cliente cl ON cl.customer_id = o.customer_id
JOIN ubicacion u ON u.zip_code_prefix = cl.customer_zip_code_prefix
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date > o.order_estimated_delivery_date;
