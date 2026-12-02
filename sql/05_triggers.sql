-- 05_triggers.sql
USE olist;

-- Tabla donde el trigger de auditoria guarda los cambios de estado
CREATE TABLE auditoria_pedido (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    order_id        CHAR(32),
    estado_anterior VARCHAR(20),
    estado_nuevo    VARCHAR(20),
    fecha_cambio    DATETIME
);

DELIMITER $$

-- Impide guardar reseñas con calificacion fuera del rango 1 a 5
CREATE TRIGGER trg_resena_validar_score
BEFORE INSERT ON resena
FOR EACH ROW
BEGIN
    IF NEW.review_score < 1 OR NEW.review_score > 5 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'La calificacion debe estar entre 1 y 5';
    END IF;
END$$

-- Registra en auditoria_pedido cada cambio de estado de un pedido
CREATE TRIGGER trg_pedido_auditoria
AFTER UPDATE ON pedido
FOR EACH ROW
BEGIN
    IF NOT (OLD.order_status <=> NEW.order_status) THEN
        INSERT INTO auditoria_pedido (order_id, estado_anterior, estado_nuevo, fecha_cambio)
        VALUES (OLD.order_id, OLD.order_status, NEW.order_status, NOW());
    END IF;
END$$

DELIMITER ;
