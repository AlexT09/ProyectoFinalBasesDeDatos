"""
Genera sql/06_seed.sql con una muestra de los CSV de Olist.

Uso (desde la raiz del proyecto):
    py scripts\\generar_seed.py
    py scripts\\generar_seed.py "C:\\ruta\\a\\los\\csv" 2000

Argumentos opcionales:
    1) carpeta con los CSV (por defecto la de CARPETA_CSV)
    2) cantidad de pedidos de la muestra (por defecto 2000)
"""
import sys
from pathlib import Path

import pandas as pd

CARPETA_CSV = r"C:\Users\USER\Downloads\proyecto_final_bases"
N_PEDIDOS = 2000
SEMILLA = 42
LOTE = 500

carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else CARPETA_CSV)
n_pedidos = int(sys.argv[2]) if len(sys.argv) > 2 else N_PEDIDOS

# Si los CSV estan en una subcarpeta, la busca
if not (carpeta / "olist_orders_dataset.csv").exists():
    hallados = list(carpeta.rglob("olist_orders_dataset.csv"))
    if not hallados:
        sys.exit(f"No encontre olist_orders_dataset.csv en {carpeta}")
    carpeta = hallados[0].parent


def leer(nombre):
    return pd.read_csv(carpeta / nombre, dtype=str, keep_default_na=True)


orders = leer("olist_orders_dataset.csv")
customers = leer("olist_customers_dataset.csv")
items = leer("olist_order_items_dataset.csv")
payments = leer("olist_order_payments_dataset.csv")
reviews = leer("olist_order_reviews_dataset.csv")
products = leer("olist_products_dataset.csv")
sellers = leer("olist_sellers_dataset.csv")
traduccion = leer("product_category_name_translation.csv")

# Muestra de pedidos y filas relacionadas
orders = orders.sample(n=min(n_pedidos, len(orders)), random_state=SEMILLA)
ids_pedido = set(orders.order_id)
customers = customers[customers.customer_id.isin(orders.customer_id)]
items = items[items.order_id.isin(ids_pedido)]
payments = payments[payments.order_id.isin(ids_pedido)]
reviews = reviews[reviews.order_id.isin(ids_pedido)]
products = products[products.product_id.isin(items.product_id)]
sellers = sellers[sellers.seller_id.isin(items.seller_id)]

# Categorias: las del archivo de traduccion + las usadas por productos que no estan en el
usadas = set(products.product_category_name.dropna())
faltantes = sorted(usadas - set(traduccion.product_category_name))
categoria = pd.concat(
    [traduccion, pd.DataFrame({"product_category_name": faltantes,
                               "product_category_name_english": [None] * len(faltantes)})],
    ignore_index=True,
)


# Ubicaciones: un registro por prefijo postal (clientes + vendedores).
# El dataset tiene unos pocos prefijos con ciudad/estado inconsistentes; se conserva
# la combinacion mas frecuente (en empate, la primera por orden alfabetico).
partes = pd.concat([
    customers[["customer_zip_code_prefix", "customer_city", "customer_state"]]
    .set_axis(["zip_code_prefix", "city", "state"], axis=1),
    sellers[["seller_zip_code_prefix", "seller_city", "seller_state"]]
    .set_axis(["zip_code_prefix", "city", "state"], axis=1),
])
ubicacion = (
    partes.groupby(["zip_code_prefix", "city", "state"]).size().reset_index(name="n")
    .sort_values(["zip_code_prefix", "n", "city", "state"], ascending=[True, False, True, True])
    .drop_duplicates("zip_code_prefix")
    .drop(columns="n")
)


def literal(v):
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA:
        return "NULL"
    s = str(v)
    s = s.replace("\\", "\\\\").replace("'", "''")
    s = s.replace("\r", "\\r").replace("\n", "\\n")
    return f"'{s}'"


def numero(v):
    return "NULL" if pd.isna(v) else str(v)


def insertar(f, tabla, columnas, filas):
    filas = list(filas)
    for i in range(0, len(filas), LOTE):
        lote = filas[i:i + LOTE]
        f.write(f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES\n")
        f.write(",\n".join("(" + ", ".join(fila) + ")" for fila in lote))
        f.write(";\n")
    f.write("\n")


def tabla(f, nombre, df, columnas, numericas=()):
    filas = (
        [numero(r[c]) if c in numericas else literal(r[c]) for c in columnas]
        for _, r in df.iterrows()
    )
    insertar(f, nombre, columnas, filas)


salida = Path(__file__).resolve().parent.parent / "sql" / "06_seed.sql"
salida.parent.mkdir(exist_ok=True)

with open(salida, "w", encoding="utf-8", newline="\n") as f:
    f.write("-- 06_seed.sql (generado con scripts/generar_seed.py)\n")
    f.write(f"-- Muestra de {len(orders)} pedidos del dataset Olist (semilla {SEMILLA})\n\n")
    f.write("SET NAMES utf8mb4;\nUSE olist;\n\n")

    tabla(f, "categoria", categoria,
          ["product_category_name", "product_category_name_english"])
    tabla(f, "ubicacion", ubicacion, ["zip_code_prefix", "city", "state"])
    tabla(f, "cliente", customers,
          ["customer_id", "customer_unique_id", "customer_zip_code_prefix"])
    tabla(f, "vendedor", sellers, ["seller_id", "seller_zip_code_prefix"])
    tabla(f, "producto", products,
          ["product_id", "product_category_name", "product_name_lenght",
           "product_description_lenght", "product_photos_qty", "product_weight_g",
           "product_length_cm", "product_height_cm", "product_width_cm"],
          numericas={"product_name_lenght", "product_description_lenght",
                     "product_photos_qty", "product_weight_g", "product_length_cm",
                     "product_height_cm", "product_width_cm"})
    tabla(f, "pedido", orders,
          ["order_id", "customer_id", "order_status", "order_purchase_timestamp",
           "order_approved_at", "order_delivered_carrier_date",
           "order_delivered_customer_date", "order_estimated_delivery_date"])
    tabla(f, "item_pedido", items,
          ["order_id", "order_item_id", "product_id", "seller_id",
           "shipping_limit_date", "price", "freight_value"],
          numericas={"order_item_id", "price", "freight_value"})
    tabla(f, "pago", payments,
          ["order_id", "payment_sequential", "payment_type",
           "payment_installments", "payment_value"],
          numericas={"payment_sequential", "payment_installments", "payment_value"})
    tabla(f, "resena", reviews,
          ["review_id", "order_id", "review_score", "review_comment_title",
           "review_comment_message", "review_creation_date", "review_answer_timestamp"],
          numericas={"review_score"})

print(f"Listo: {salida}")
for nombre, df in [("categoria", categoria), ("ubicacion", ubicacion), ("cliente", customers), ("vendedor", sellers),
                   ("producto", products), ("pedido", orders), ("item_pedido", items),
                   ("pago", payments), ("resena", reviews)]:
    print(f"  {nombre}: {len(df)} filas")
