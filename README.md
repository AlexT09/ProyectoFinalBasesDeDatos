# Proyecto Final - Bases de Datos

Marketplace Olist (dataset público de e-commerce de Brasil): base de datos MySQL en un contenedor y una API REST (FastAPI) en otro, con la lógica de negocio (funciones, procedimientos, vistas y triggers) dentro de la base de datos.

**Integrantes:** (completar con los 6 nombres)

## Estructura

```
├── docker-compose.yml
├── app/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── src/main.py          # API REST
├── sql/                     # se ejecutan en orden al crear la BD
│   ├── 01_schema.sql        # 9 tablas normalizadas (3FN)
│   ├── 02_functions.sql     # fn_total_pedido, fn_dias_retraso
│   ├── 03_procedures.sql    # sp_registrar_pedido, sp_cancelar_pedido
│   ├── 04_views.sql         # vw_ventas_por_categoria, vw_pedidos_con_retraso
│   ├── 05_triggers.sql      # validar calificación, auditoría de estado
│   └── 06_seed.sql          # muestra de 2.000 pedidos
├── scripts/generar_seed.py  # regenera 06_seed.sql desde los CSV de Olist
└── docs/
    ├── Proyecto_Final_Documento.docx / .pdf   # documento del proyecto
    ├── diagrama_er.png                        # modelo entidad-relación
    └── arquitectura.png                       # diagrama de arquitectura
```

## Cómo ejecutarlo

Requisito: Docker Desktop.

```
docker compose up --build
```

- API: http://localhost:8000 (documentación interactiva en http://localhost:8000/docs)
- Comprobación: http://localhost:8000/health (debe responder `{"tablas": 10}`: 9 tablas + la de auditoría)

La primera vez, MySQL ejecuta los scripts de `sql/` automáticamente (tarda unos segundos por el seed). Para reiniciar la base de datos desde cero:

```
docker compose down -v
docker compose up --build
```

La base de datos no publica su puerto: solo la API (puerto 8000) es accesible desde fuera. La app se conecta con el usuario `olist_app`, que solo tiene permisos sobre la base `olist`.

## Arquitectura

![Arquitectura](docs/arquitectura.png)

## Modelo

![Modelo ER](docs/diagrama_er.png)

Tablas: `ubicacion`, `cliente`, `vendedor`, `categoria`, `producto`, `pedido`, `item_pedido`, `pago`, `resena` y `auditoria_pedido` (la llena el trigger).

Ciudad y estado dependen del prefijo postal, por eso están en `ubicacion` y no en `cliente` / `vendedor` (3FN). El estado de `pedido` está limitado con un `CHECK` a los 8 estados de Olist.

## Lógica en la base de datos

| Tipo | Nombre | Qué hace |
|---|---|---|
| Función | `fn_total_pedido` | Suma precio + flete de un pedido |
| Función | `fn_dias_retraso` | Días de retraso de la entrega frente a la fecha estimada |
| Procedimiento | `sp_registrar_pedido` | Inserta pedido, ítem y pago en una transacción (un ítem por pedido) |
| Procedimiento | `sp_cancelar_pedido` | Cancela un pedido que no esté entregado ni cancelado |
| Vista | `vw_ventas_por_categoria` | Ventas por categoría (une 3 tablas) |
| Vista | `vw_pedidos_con_retraso` | Pedidos entregados después de la fecha estimada (une 3 tablas) |
| Trigger | `trg_resena_validar_score` | Rechaza calificaciones fuera de 1 a 5 |
| Trigger | `trg_pedido_auditoria` | Guarda cada cambio de estado de un pedido |

## Endpoints

| Método | Ruta | Usa |
|---|---|---|
| POST | `/pedidos` | `sp_registrar_pedido` |
| GET | `/pedidos` | `fn_total_pedido` |
| GET | `/pedidos/{order_id}` | `fn_total_pedido`, `fn_dias_retraso` |
| PUT | `/pedidos/{order_id}` | Cambia el estado (dispara `trg_pedido_auditoria`) |
| DELETE | `/pedidos/{order_id}` | `sp_cancelar_pedido` (cancela, no borra la fila) |
| GET | `/pedidos/{order_id}/auditoria` | Tabla `auditoria_pedido` |
| POST | `/resenas` | Dispara `trg_resena_validar_score` |
| GET | `/vistas/ventas-por-categoria` | `vw_ventas_por_categoria` |
| GET | `/vistas/pedidos-con-retraso` | `vw_pedidos_con_retraso` |

### Ejemplo rápido (desde http://localhost:8000/docs o con curl)

Para crear un pedido necesitas un `customer_id`, `product_id` y `seller_id` que existan en el seed (puedes tomarlos de `GET /pedidos` y de `sql/06_seed.sql`).

## Regenerar el seed (opcional)

Con los CSV de Olist (Kaggle) en una carpeta:

```
pip install pandas
py scripts\generar_seed.py "C:\ruta\a\los\csv" 2000
```
