import os
import uuid
from typing import Literal, Optional

import pymysql
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Proyecto Final Bases de Datos - Olist")


def get_conn():
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
    )


def ejecutar(sql, params=(), traer="all"):
    """Ejecuta una sentencia y devuelve filas ('all'), una fila ('one') o filas afectadas (None)."""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if traer == "all":
                resultado = cur.fetchall()
            elif traer == "one":
                resultado = cur.fetchone()
            else:
                resultado = cur.rowcount
        conn.commit()
        return resultado
    except pymysql.err.IntegrityError as e:
        conn.rollback()
        codigo = 409 if e.args[0] == 1062 else 400
        raise HTTPException(status_code=codigo, detail=e.args[1])
    except pymysql.MySQLError as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=e.args[-1])
    finally:
        conn.close()


ESTADOS = Literal["created", "approved", "invoiced", "processing",
                  "shipped", "delivered", "unavailable", "canceled"]


class PedidoNuevo(BaseModel):
    order_id: str = Field(min_length=1, max_length=32)
    customer_id: str
    product_id: str
    seller_id: str
    price: float = Field(gt=0)
    freight_value: float = Field(ge=0)
    payment_type: str
    payment_installments: int = Field(default=1, ge=1)


class PedidoEstado(BaseModel):
    order_status: ESTADOS


class ResenaNueva(BaseModel):
    order_id: str
    review_score: int  # el rango 1-5 lo valida el trigger trg_resena_validar_score
    review_comment_message: Optional[str] = None


@app.get("/health")
def health():
    return ejecutar(
        "SELECT COUNT(*) AS tablas FROM information_schema.tables "
        "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'",
        traer="one",
    )


# ---------- CRUD de pedidos ----------

@app.post("/pedidos", status_code=201)
def crear_pedido(p: PedidoNuevo):
    # Procedimiento con transaccion: pedido + item + pago
    ejecutar(
        "CALL sp_registrar_pedido(%s, %s, %s, %s, %s, %s, %s, %s)",
        (p.order_id, p.customer_id, p.product_id, p.seller_id, p.price,
         p.freight_value, p.payment_type, p.payment_installments),
        traer=None,
    )
    return {"order_id": p.order_id, "mensaje": "Pedido registrado"}


@app.get("/pedidos")
def listar_pedidos(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    return ejecutar(
        "SELECT order_id, customer_id, order_status, order_purchase_timestamp, "
        "fn_total_pedido(order_id) AS total "
        "FROM pedido ORDER BY order_purchase_timestamp DESC LIMIT %s OFFSET %s",
        (limit, offset),
    )


@app.get("/pedidos/{order_id}")
def obtener_pedido(order_id: str):
    fila = ejecutar(
        "SELECT *, fn_total_pedido(order_id) AS total, "
        "fn_dias_retraso(order_id) AS dias_retraso "
        "FROM pedido WHERE order_id = %s",
        (order_id,), traer="one",
    )
    if fila is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return fila


@app.put("/pedidos/{order_id}")
def actualizar_estado(order_id: str, datos: PedidoEstado):
    # El trigger trg_pedido_auditoria registra el cambio de estado
    filas = ejecutar(
        "UPDATE pedido SET order_status = %s WHERE order_id = %s",
        (datos.order_status, order_id), traer=None,
    )
    if filas == 0:
        raise HTTPException(status_code=404, detail="Pedido no encontrado o sin cambios")
    return {"order_id": order_id, "order_status": datos.order_status}


@app.delete("/pedidos/{order_id}")
def cancelar_pedido(order_id: str):
    # Baja logica: el procedimiento marca el pedido como 'canceled'
    ejecutar("CALL sp_cancelar_pedido(%s)", (order_id,), traer=None)
    return {"order_id": order_id, "mensaje": "Pedido cancelado"}


@app.get("/pedidos/{order_id}/auditoria")
def auditoria_pedido(order_id: str):
    return ejecutar(
        "SELECT estado_anterior, estado_nuevo, fecha_cambio "
        "FROM auditoria_pedido WHERE order_id = %s ORDER BY id",
        (order_id,),
    )


# ---------- Reseñas (el trigger valida la calificacion) ----------

@app.post("/resenas", status_code=201)
def crear_resena(r: ResenaNueva):
    review_id = uuid.uuid4().hex
    ejecutar(
        "INSERT INTO resena (review_id, order_id, review_score, "
        "review_comment_message, review_creation_date) VALUES (%s, %s, %s, %s, NOW())",
        (review_id, r.order_id, r.review_score, r.review_comment_message),
        traer=None,
    )
    return {"review_id": review_id}


# ---------- Vistas ----------

@app.get("/vistas/ventas-por-categoria")
def ventas_por_categoria():
    return ejecutar("SELECT * FROM vw_ventas_por_categoria ORDER BY ventas DESC")


@app.get("/vistas/pedidos-con-retraso")
def pedidos_con_retraso(limit: int = Query(20, ge=1, le=100)):
    return ejecutar(
        "SELECT * FROM vw_pedidos_con_retraso ORDER BY dias_retraso DESC LIMIT %s",
        (limit,),
    )
