"""
generate_a1_data.py
Genera datasets sintéticos mejorados para la cadena A1 y los exporta en CSV.
Mejoras: Separación de tablas de hechos, validaciones, distribuciones realistas, 
dimensiones degeneradas y métricas business-oriented.
Requiere: faker, pandas, numpy, tqdm, python-dateutil
"""

import os
import random
from faker import Faker
import pandas as pd
import numpy as np
from tqdm import tqdm
from datetime import datetime, timedelta
from dateutil import parser
from collections import defaultdict

# Crear generador de NumPy moderno
rng = np.random.default_rng(42)  # 42 es la seed para reproducibilidad

fake = Faker("es_CO")  # localización colombiana para direcciones/nombres
Faker.seed(42)
random.seed(42)
np.random.seed(42)

# Parámetros de generación
NUM_CADENAS = 1
NUM_TIENDAS = 8
NUM_PRODUCTOS = 1000
NUM_PROVEEDORES = 50
NUM_CLIENTES = 5000         
NUM_EMPLEADOS = 120
MAX_ITEMS_PER_FACT = 8
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2025, 12, 31)

# Facturas por año con crecimiento simulado y estacionalidad
FACTURAS_2023 = 200        # Año 1: 200 facturas
FACTURAS_2024 = 300        # Año 2: 300 facturas (+25% crecimiento)
FACTURAS_2025 = 500        # Año 3: 500 facturas (+20% crecimiento)

NUM_FACTURAS = FACTURAS_2023 + FACTURAS_2024 + FACTURAS_2025  # Total: 1,000

OUT_DIR = "data"
os.makedirs(OUT_DIR, exist_ok=True)

# Patrones de estacionalidad (factores multiplicadores por mes)
ESTACIONALIDAD = {
    1: 0.85,  # Enero - post navidad
    2: 0.90,  # Febrero
    3: 0.95,  # Marzo
    4: 1.10,  # Abril - Semana Santa
    5: 1.00,  # Mayo
    6: 1.05,  # Junio - Día del Padre
    7: 1.15,  # Julio - vacaciones
    8: 1.00,  # Agosto
    9: 1.05,  # Septiembre - regreso a clases
    10: 1.10, # Octubre - Halloween
    11: 1.20, # Noviembre - pre navidad
    12: 1.35  # Diciembre - navidad
}

# Constantes para categorías (evitar duplicación de literales)
CAT_ABARROTES = "Abarrotes"
CAT_LIMPIEZA = "Limpieza"
CAT_BEBIDAS = "Bebidas"
CAT_LACTEOS = "Lácteos"
CAT_PANADERIA = "Panadería"
CAT_ENLATADOS = "Enlatados"
CAT_HIGIENE = "Higiene"

# ---------- 0) DIMENSIONES ADICIONALES ----------
# ---------- DIM FORMA PAGO ----------
formas_pago = [
    {'nombre': 'Efectivo', 'comision': 0.0},
    {'nombre': 'Tarjeta Débito', 'comision': 0.015},
    {'nombre': 'Tarjeta Crédito', 'comision': 0.035},
    {'nombre': 'Transferencia', 'comision': 0.005}
]
dim_forma_pago = []
for fp_id, forma in enumerate(formas_pago, 1):
    dim_forma_pago.append({
        "FormaPago_key": fp_id,
        "Forma": forma['nombre'],
        "ComisionPorcentaje": forma['comision']
    })
df_forma_pago = pd.DataFrame(dim_forma_pago)
df_forma_pago.to_csv(os.path.join(OUT_DIR, "dim_forma_pago.csv"), index=False)

# ---------- DIM PROMOCION ----------
tipos_promocion = ['Descuento Directo', '2x1', '3x2', 'Descuento por Volumen', 'Cupón Digital']
proveedores_publicidad = ['Proveedor_A', 'Proveedor_B', 'Proveedor_C', 'Interno']
dim_promocion = []
promo_id = 1

# Generar promociones para cada año con mayor frecuencia en temporadas altas
for year in [2023, 2024, 2025]:
    num_promos = 18 if year >= 2024 else 15  # Más promociones en años posteriores
    for _ in range(num_promos):
        # Bias hacia meses con alta estacionalidad
        mes_weights = [ESTACIONALIDAD[m] for m in range(1, 13)]
        mes = rng.choice(range(1, 13), p=np.array(mes_weights)/sum(mes_weights))
        
        fecha_inicio = datetime(year, mes, random.randint(1, 28))
        duracion = random.choices([7, 14, 21, 30], weights=[0.4, 0.3, 0.2, 0.1])[0]
        fecha_fin = fecha_inicio + timedelta(days=duracion)
        
        descuento_porcentaje = random.choices([0.05, 0.10, 0.15, 0.20, 0.25], 
                                            weights=[0.1, 0.3, 0.3, 0.2, 0.1])[0]
        
        dim_promocion.append({
            "Promocion_key": promo_id,
            "NombrePromocion": f"Promo_{tipos_promocion[random.randint(0, len(tipos_promocion)-1)]}_{year}_{promo_id}",
            "TipoReduccionPrecio": random.choice(tipos_promocion),
            "FechaInicio": fecha_inicio.date(),
            "FechaFin": fecha_fin.date(),
            "ProveedorPublicidad": random.choice(proveedores_publicidad),
            "CostoPromocion": round(random.uniform(500000, 5000000), 2),
            "DescuentoPorcentaje": descuento_porcentaje,
            "Activa": True
        })
        promo_id += 1

df_promocion = pd.DataFrame(dim_promocion)
df_promocion.to_csv(os.path.join(OUT_DIR, "dim_promocion.csv"), index=False)

# ---------- DIM TIEMPO MEJORADA ----------
rango_fechas = pd.date_range(START_DATE, END_DATE)
festivos_colombia = {
    # Simplificado - algunos festivos fijos
    (1, 1): "Año Nuevo", (5, 1): "Día del Trabajo", (7, 20): "Día de la Independencia",
    (8, 7): "Batalla de Boyacá", (12, 8): "Inmaculada Concepción", (12, 25): "Navidad"
}

dim_tiempo = []
for tiempo_key, fecha in enumerate(rango_fechas, 1):
    es_festivo = (fecha.month, fecha.day) in festivos_colombia
    factor_estacional = ESTACIONALIDAD.get(fecha.month, 1.0)
    
    dim_tiempo.append({
        "Tiempo_key": tiempo_key,
        "Fecha": fecha.strftime("%Y-%m-%d"),
        "Dia": fecha.day,
        "Mes": fecha.month,
        "Anio": fecha.year,
        "Trimestre": (fecha.month-1)//3 + 1,
        "DiaSemana": fecha.strftime("%A"),
        "NumDiaSemana": fecha.weekday() + 1,
        "EsFestivo": es_festivo,
        "EsFinDeSemana": fecha.weekday() >= 5,
        "FactorEstacional": factor_estacional,
        "NombreMes": fecha.strftime("%B"),
        "Semana": fecha.isocalendar()[1]
    })
df_tiempo = pd.DataFrame(dim_tiempo)
df_tiempo.to_csv(os.path.join(OUT_DIR, "dim_tiempo.csv"), index=False)

# Crear mapeo de fecha a tiempo_key
fecha_to_tiempo_key = {fecha.date(): key for key, fecha in enumerate(rango_fechas, 1)}

# ---------- 1) CADENA ----------
cadenas = []
for cid in range(1, NUM_CADENAS + 1):
    cadenas.append({
        "idCadena": cid,
        "NombreCadena": "A1 Supermercados",
        "RazonSocial": "A1 Retail Colombia S.A.S.",
        "NIT": "900123456-1",
        "FechaFundacion": datetime(2020, 3, 15).date()
    })
df_cadena = pd.DataFrame(cadenas)
df_cadena.to_csv(os.path.join(OUT_DIR, "cadena.csv"), index=False)

# ---------- 2) TIENDA (DIM SUCURSAL) MEJORADA ----------
ciudades_info = {
    "Cali": {"depto": "Valle", "region": "Suroccidente", "poblacion": 2200000, "tiendas": 3},
    "Bogotá": {"depto": "Cundinamarca", "region": "Centro", "poblacion": 7400000, "tiendas": 2},
    "Medellín": {"depto": "Antioquia", "region": "Antioquia", "poblacion": 2500000, "tiendas": 1},
    "Cartagena": {"depto": "Bolívar", "region": "Caribe", "poblacion": 1000000, "tiendas": 1},
    "Palmira": {"depto": "Valle", "region": "Suroccidente", "poblacion": 300000, "tiendas": 1}
}

tiendas = []
tienda_id = 1
for ciudad, info in ciudades_info.items():
    for i in range(info["tiendas"]):
        # Fechas de apertura escalonadas
        fecha_apertura = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 400))
        
        tiendas.append({
            "Sucursal_key": tienda_id,
            "CodigoSucursal": f"A1-{ciudad[:3].upper()}-{i+1:02d}",
            "NombreSucursal": f"A1 {ciudad} Centro {i+1}" if i == 0 else f"A1 {ciudad} {['Norte', 'Sur', 'Mall'][i-1]}",
            "Direccion": fake.address().replace("\n", ", "),
            "Ciudad": ciudad,
            "Departamento": info["depto"],
            "Region": info["region"],
            "Metros2": random.randint(300, 1200),
            "FechaApertura": fecha_apertura.strftime("%Y-%m-%d"),
            "TipoFormato": random.choice(["Express", "Compacto", "Tradicional"]),
            "NumEmpleados": random.randint(10, 25),
            "Activa": True
        })
        tienda_id += 1

# Completar hasta 8 tiendas si es necesario
while len(tiendas) < NUM_TIENDAS:
    ciudad = random.choice(list(ciudades_info.keys()))
    info = ciudades_info[ciudad]
    fecha_apertura = datetime(2022, 6, 1) + timedelta(days=random.randint(0, 200))
    
    tiendas.append({
        "Sucursal_key": tienda_id,
        "CodigoSucursal": f"A1-{ciudad[:3].upper()}-{tienda_id:02d}",
        "NombreSucursal": f"A1 {ciudad} Local {tienda_id}",
        "Direccion": fake.address().replace("\n", ", "),
        "Ciudad": ciudad,
        "Departamento": info["depto"],
        "Region": info["region"],
        "Metros2": random.randint(200, 800),
        "FechaApertura": fecha_apertura.date(),
        "TipoFormato": "Express",
        "NumEmpleados": random.randint(8, 15),
        "Activa": True
    })
    tienda_id += 1

df_tienda = pd.DataFrame(tiendas)
df_tienda.to_csv(os.path.join(OUT_DIR, "dim_sucursal.csv"), index=False)

# ---------- 3) PRODUCTO (DIM PRODUCTO) CON DISTRIBUCIÓN PARETO ----------
categorias_info = {
    CAT_ABARROTES: {"subcategorias": ["Granos", "Harinas", "Condimentos", "Conservas"], "popularidad": 0.25},
    CAT_LIMPIEZA: {"subcategorias": ["Detergentes", "Desinfectantes", "Utensilios", "Aromatizantes"], "popularidad": 0.15},
    CAT_BEBIDAS: {"subcategorias": ["Gaseosas", "Jugos", "Aguas", "Energizantes"], "popularidad": 0.20},
    CAT_LACTEOS: {"subcategorias": ["Leches", "Quesos", "Yogures", "Mantequillas"], "popularidad": 0.18},
    CAT_PANADERIA: {"subcategorias": ["Pan", "Pasteles", "Galletas", "Repostería"], "popularidad": 0.12},
    CAT_ENLATADOS: {"subcategorias": ["Verduras", "Frutas", "Carnes", "Pescados"], "popularidad": 0.06},
    CAT_HIGIENE: {"subcategorias": ["Jabones", "Shampoos", "Cremas", "Papel Higiénico"], "popularidad": 0.04}
}

unidades_medida = ["Unidad", "Gramos", "Mililitros", "Libras", "Kilos", "Litros"]
empaques = ["Bolsa", "Caja", "Botella", "Lata", "Paquete", "Sobre"]
marcas_info = {
    "MarcaA1": {"es_propia": True, "popularidad": 0.30},
    "Nestlé": {"es_propia": False, "popularidad": 0.25},
    "Unilever": {"es_propia": False, "popularidad": 0.20},
    "P&G": {"es_propia": False, "popularidad": 0.15},
    "MarcaLocal": {"es_propia": False, "popularidad": 0.10}
}

productos = []
# Generar productos con distribución de popularidad
for pid in range(1, NUM_PRODUCTOS + 1):
    # Seleccionar categoría con peso
    cat_weights = [info["popularidad"] for info in categorias_info.values()]
    categoria = rng.choice(list(categorias_info.keys()), p=cat_weights)
    subcategoria = random.choice(categorias_info[categoria]["subcategorias"])
    
    # Seleccionar marca con peso
    marca_weights = [info["popularidad"] for info in marcas_info.values()]
    marca = rng.choice(list(marcas_info.keys()), p=marca_weights)
    
    # Determinar popularidad del producto (80/20 rule)
    popularidad_score = rng.pareto(1.16) + 1  # Pareto distribution
    popularidad_score = min(popularidad_score, 10)  # Cap at 10
    
    # Precio basado en categoría y marca
    precio_base = {
    CAT_ABARROTES: (3000, 15000),
    CAT_LIMPIEZA: (5000, 25000),
    CAT_BEBIDAS: (2000, 8000),
    CAT_LACTEOS: (2500, 12000),
    CAT_PANADERIA: (1500, 8000),
    CAT_ENLATADOS: (4000, 18000),
    CAT_HIGIENE: (3000, 20000)
    }
    precio_min, precio_max = precio_base[categoria]
    precio_lista = round(random.uniform(precio_min, precio_max), 2)
    
    productos.append({
        "Producto_key": pid,
        "CodBarras": f"{202500000000 + pid}",
        "CodigoInterno": f"A1-{categoria[:3].upper()}-{pid:04d}",
        "Nombre": f"{random.choice(['Premium', 'Clásico', 'Especial', 'Tradicional', ''])} {marca} {subcategoria} {pid}".strip(),
        "Marca": marca,
        "Categoria": categoria,
        "Subcategoria": subcategoria,
        "UnidadMedida": random.choice(unidades_medida),
        "Empaque": random.choice(empaques),
        "PrecioLista": precio_lista,
        "MarcaPropia": marcas_info[marca]["es_propia"],
        "PopularidadScore": round(popularidad_score, 2),
        "Perecedero": categoria in [CAT_LACTEOS, CAT_PANADERIA],
        "Activo": True
    })

df_producto = pd.DataFrame(productos)
df_producto.to_csv(os.path.join(OUT_DIR, "dim_producto.csv"), index=False)

# ---------- 4) PROVEEDOR MEJORADO ----------
tipos_proveedor = ["Nacional", "Internacional", "Local", "Regional"]
ciudades_prov = ["Bogotá", "Medellín", "Cali", "Barranquilla", "Bucaramanga"]

proveedores = []
for pr in range(1, NUM_PROVEEDORES + 1):
    tipo = random.choice(tipos_proveedor)
    ciudad = random.choice(ciudades_prov)
    
    proveedores.append({
        "idProveedor": pr,
        "NombreProveedor": f"Proveedor {fake.company()} {pr}",
        "NIT": f"{900000000 + pr}-{random.randint(1, 9)}",
        "TipoProveedor": tipo,
        "Telefono": fake.phone_number(),
        "Email": f"contacto@{fake.company().lower().replace(' ', '').replace(',', '')}{pr}.com",
        "Direccion": fake.address().replace("\n", ", "),
        "Ciudad": ciudad,
        "Pais": "Colombia",
        "PaginaWeb": f"http://proveedor{pr}.com",
        "CalificacionServicio": round(random.uniform(3.0, 5.0), 1),
        "TiempoEntregaPromedio": random.randint(2, 15),
        "Activo": True
    })
df_proveedor = pd.DataFrame(proveedores)
df_proveedor.to_csv(os.path.join(OUT_DIR, "proveedor.csv"), index=False)

# ---------- 5) PRODUCTO_PROVEEDOR MEJORADO ----------
pp_rows = []
for prod in df_producto["Producto_key"]:
    nprov = random.choices([1, 2, 3], weights=[0.6, 0.3, 0.1])[0]  # Más productos con 1 proveedor
    chosen = random.sample(list(df_proveedor["idProveedor"]), nprov)
    precio_lista = df_producto.loc[df_producto.Producto_key==prod,"PrecioLista"].values[0]
    
    for i, p in enumerate(chosen):
        # Proveedor principal tiene mejor precio
        factor_precio = 0.65 if i == 0 else random.uniform(0.70, 0.85)
        precio_compra = round(precio_lista * factor_precio, 2)
        
        pp_rows.append({
            "idProducto": int(prod),
            "idProveedor": int(p),
            "PrecioCompra": precio_compra,
            "TiempoEntregaDias": random.randint(1, 14),
            "CantidadMinimaPedido": random.randint(10, 100),
            "EsProveedorPrincipal": i == 0,
            "FechaInicioContrato": (START_DATE - timedelta(days=random.randint(30, 365))).date(),
            "Activo": True
        })
df_prod_prov = pd.DataFrame(pp_rows).drop_duplicates(subset=["idProducto","idProveedor"])
df_prod_prov.to_csv(os.path.join(OUT_DIR, "producto_proveedor.csv"), index=False)

# ---------- 6) CLIENTE (DIM CLIENTE) MEJORADO ----------
doc_types = ["CC","CE","NIT","TI"]
segmentos_info = {
    "Premium": {"probabilidad": 0.10, "ticket_promedio": 1.5},
    "Regular": {"probabilidad": 0.60, "ticket_promedio": 1.0},
    "Ocasional": {"probabilidad": 0.25, "ticket_promedio": 0.7},
    "Corporativo": {"probabilidad": 0.05, "ticket_promedio": 3.0}
}
rangos_edad = ["18-25", "26-35", "36-45", "46-55", "56+"]
generos = ["Masculino", "Femenino", "Otro"]

clientes = []
for cid in range(1, NUM_CLIENTES + 1):
    tipo_doc = random.choice(doc_types)
    numdoc = str(100000000 + cid)
    
    # Seleccionar segmento con probabilidad
    segmento_weights = [info["probabilidad"] for info in segmentos_info.values()]
    segmento = rng.choice(list(segmentos_info.keys()), p=segmento_weights)
    
    clientes.append({
        "Cliente_key": cid,
        "CodigoCliente": f"CLI-{cid:06d}",
        "TipoDoc": tipo_doc,
        "NumDoc": numdoc,
        "Nombre": fake.first_name(),
        "Apellido": fake.last_name(),
        "TipoCliente": "Juridico" if tipo_doc == "NIT" else "Natural",
        "Segmento": segmento,
        "Genero": random.choice(generos),
        "RangoEdad": random.choice(rangos_edad),
        "Direccion": fake.address().replace("\n", ", "),
        "Telefono": fake.phone_number(),
        "Email": f"{fake.user_name()}{cid}@{fake.free_email_domain()}",
        "FechaRegistro": (START_DATE + timedelta(days=random.randint(-100, 400))).date(),
        "TicketPromedio": segmentos_info[segmento]["ticket_promedio"],
        "Activo": True
    })
df_cliente = pd.DataFrame(clientes)
df_cliente.to_csv(os.path.join(OUT_DIR, "dim_cliente.csv"), index=False)

# ---------- 7) EMPLEADO (DIM EMPLEADO) MEJORADO ----------
tipos_contrato = ["Término Fijo", "Término Indefinido", "Prestación Servicios"]
cargos_info = {
    "Cajero": {"salario_base": 1300000, "cantidad": 0.40},
    "Auxiliar": {"salario_base": 1200000, "cantidad": 0.30},
    "Supervisor": {"salario_base": 2500000, "cantidad": 0.15},
    "Almacenista": {"salario_base": 1400000, "cantidad": 0.10},
    "Gerente": {"salario_base": 4000000, "cantidad": 0.05}
}

empleados = []
for eid in range(1, NUM_EMPLEADOS + 1):
    # Asignar empleados a tiendas de forma balanceada
    tienda_id = ((eid - 1) % len(df_tienda)) + 1
    
    # Seleccionar cargo con distribución
    cargo_weights = [info["cantidad"] for info in cargos_info.values()]
    cargo = rng.choice(list(cargos_info.keys()), p=cargo_weights)
    
    fecha_ingreso = START_DATE - timedelta(days=random.randint(100, 1000))
    
    empleados.append({
        "Empleado_key": eid,
        "CodigoEmpleado": f"EMP-{eid:04d}",
        "Nombre": fake.first_name(),
        "Apellido": fake.last_name(),
        "Cargo": cargo,
        "FechaIngreso": fecha_ingreso.strftime("%Y-%m-%d"),
        "TipoContrato": random.choice(tipos_contrato),
        "Telefono": fake.phone_number(),
        "Email": f"{fake.first_name().lower()}.{fake.last_name().lower()}{eid}@a1.com",
        "Sucursal_key": int(tienda_id),
        "SalarioBase": cargos_info[cargo]["salario_base"],
        "Activo": True
    })
df_empleado = pd.DataFrame(empleados)
df_empleado.to_csv(os.path.join(OUT_DIR, "dim_empleado.csv"), index=False)

# ---------- 8) INVENTARIO MEJORADO ----------
inventario_rows = []
inv_id = 1
for tienda_id in df_tienda["Sucursal_key"]:
    # Cada tienda tiene entre 80-150 productos (no todos)
    num_productos_tienda = random.randint(80, 150)
    sample_products = random.sample(list(df_producto["Producto_key"]), k=num_productos_tienda)
    
    for prod in sample_products:
        # Stock basado en popularidad del producto
        popularidad = df_producto.loc[df_producto.Producto_key==prod,"PopularidadScore"].values[0]
        stock_base = int(50 * popularidad)
        stock_actual = max(0, stock_base + random.randint(-30, 50))
        
        inventario_rows.append({
            "idInventario": inv_id,
            "Stock": stock_actual,
            "StockMinimo": max(5, int(stock_base * 0.2)),
            "StockMaximo": int(stock_base * 2),
            "Sucursal_key": int(tienda_id),
            "Producto_key": int(prod),
            "UltimaActualizacion": (END_DATE - timedelta(days=random.randint(1, 30))).date(),
            "RotacionDias": random.randint(15, 60)
        })
        inv_id += 1
df_inventario = pd.DataFrame(inventario_rows)
df_inventario.to_csv(os.path.join(OUT_DIR, "inventario.csv"), index=False)

# ---------- 9) FACTURAS SEPARADAS (CABECERA Y DETALLE) ----------
facturas_cabecera = []
facturas_detalle = []
fact_id = 1
detalle_id = 1

# Distribución de facturas por año
facturas_por_anio = {
    2023: FACTURAS_2023,
    2024: FACTURAS_2024, 
    2025: FACTURAS_2025
}

# Crear mapeo optimizado empleados por tienda
empleados_por_tienda = {}
empleados_por_tienda_df = df_empleado.groupby('Sucursal_key')['Empleado_key'].apply(list).to_dict()
for tienda_id in df_tienda["Sucursal_key"]:
    empleados_por_tienda[tienda_id] = empleados_por_tienda_df.get(tienda_id, [random.choice(df_empleado.Empleado_key.tolist())])

producto_precio_map = df_producto.set_index("Producto_key")["PrecioLista"].to_dict()
producto_popularidad_map = df_producto.set_index("Producto_key")["PopularidadScore"].to_dict()

# Productos más vendidos (80/20 rule) - optimizado
df_producto_sorted = df_producto.sort_values("PopularidadScore", ascending=False)
productos_populares = df_producto_sorted.head(int(NUM_PRODUCTOS * 0.2))["Producto_key"].tolist()
productos_regulares = df_producto_sorted.tail(int(NUM_PRODUCTOS * 0.8))["Producto_key"].tolist()

# Pre-calcular productos por tienda para optimización
productos_por_tienda = {}
for tienda_id in df_tienda["Sucursal_key"]:
    productos_tienda = df_inventario[df_inventario.Sucursal_key == tienda_id].Producto_key.tolist()
    productos_por_tienda[tienda_id] = {
        'populares': [p for p in productos_populares if p in productos_tienda],
        'regulares': [p for p in productos_regulares if p in productos_tienda]
    }

print("\nGenerando facturas por año...")
for anio in [2023, 2024, 2025]:
    facturas_anio = facturas_por_anio[anio]
    fecha_inicio = datetime(anio, 1, 1)
    fecha_fin = datetime(anio, 12, 31)
    
    print(f"  Año {anio}: {facturas_anio:,} facturas")
    
    for _ in tqdm(range(facturas_anio), desc=f"Facturas {anio}"):
        # Generar fecha con estacionalidad
        mes = random.choices(range(1, 13), weights=[ESTACIONALIDAD[m] for m in range(1, 13)])[0]
        dia = random.randint(1, 28)  # Simplified
        hora = random.choices(range(8, 22), weights=[0.5,0.7,0.9,1.2,1.0,0.8,1.5,1.8,2.0,1.8,1.5,1.2,0.8,0.6])[0]
        minuto = random.randint(0, 59)
        
        fecha = datetime(anio, mes, dia, hora, minuto)
        tiempo_key = fecha_to_tiempo_key[fecha.date()]
        
        tienda_id = int(df_tienda.sample(1)["Sucursal_key"].iloc[0])
        empleado_id = int(random.choice(empleados_por_tienda[tienda_id]))
        cliente_id = int(df_cliente.sample(1)["Cliente_key"].iloc[0])
        forma_pago_id = random.choices(range(1, len(df_forma_pago)+1), 
                                     weights=[0.45, 0.25, 0.20, 0.10])[0]  # Más efectivo
        
        # Número de factura único
        numero_factura = f"FAC-{tienda_id:02d}-{anio}-{fact_id:06d}"
        
        # Promoción activa (30% probabilidad)
        promociones_activas = df_promocion[
            (pd.to_datetime(df_promocion.FechaInicio).dt.date <= fecha.date()) & 
            (pd.to_datetime(df_promocion.FechaFin).dt.date >= fecha.date())
        ].Promocion_key.tolist()

        tiene_promocion = bool(promociones_activas) and (random.random() < 0.3)
        promocion_id = random.choice(promociones_activas) if tiene_promocion else None
        
        # Obtener segmento del cliente para ajustar comportamiento de compra
        cliente_info = df_cliente[df_cliente.Cliente_key == cliente_id].iloc[0]
        ticket_multiplier = cliente_info.TicketPromedio
        
        # Número de ítems basado en segmento y día de semana
        es_fin_semana = fecha.weekday() >= 5
        n_items_base = random.randint(1, MAX_ITEMS_PER_FACT)
        if es_fin_semana:
            n_items_base = int(n_items_base * 1.3)  # Más ítems en fin de semana
        n_items = max(1, int(n_items_base * ticket_multiplier))

        # Usar productos pre-calculados por tienda
        productos_tienda_info = productos_por_tienda.get(tienda_id, {'populares': [], 'regulares': []})

        productos_seleccionados = []
        for _ in range(n_items):
            if random.random() < 0.8:  # 80% productos populares
                if productos_tienda_info['populares']:
                    productos_seleccionados.append(random.choice(productos_tienda_info['populares']))
            else:  # 20% productos regulares
                if productos_tienda_info['regulares']:
                    productos_seleccionados.append(random.choice(productos_tienda_info['regulares']))           
                        
        # Remover duplicados manteniendo orden
        productos_seleccionados = list(dict.fromkeys(productos_seleccionados))
        if not productos_seleccionados:  # Fallback
            productos_seleccionados = random.sample(list(df_producto["Producto_key"]), k=min(3, NUM_PRODUCTOS))
        
        total_factura = 0.0
        total_costo = 0.0
        total_descuento = 0.0
        total_cantidad = 0
        
        # Generar líneas de detalle
        linea_contador = 1  # Inicializar contador de líneas
        for prod in productos_seleccionados:
            popularidad = producto_popularidad_map.get(prod, 1.0)
            cantidad = random.choices([1, 2, 3, 4, 5], weights=[0.5, 0.25, 0.15, 0.07, 0.03])[0]
            cantidad = max(1, int(cantidad * popularidad / 5))  # Ajustar por popularidad
            
            base_price = producto_precio_map[prod]
            # Variación de precio ±5%
            price_unit = round(base_price * random.uniform(0.95, 1.05), 2)
            
            subtotal = round(price_unit * cantidad, 2)
            
            # Calcular descuento
            descuento_linea = 0
            if tiene_promocion:
                promo_info = df_promocion[df_promocion.Promocion_key == promocion_id].iloc[0]
                descuento_linea = round(subtotal * promo_info.DescuentoPorcentaje, 2)
            else:
                # Descuento aleatorio ocasional
                if random.random() < 0.1:  # 10% probabilidad
                    descuento_linea = round(subtotal * random.uniform(0.05, 0.15), 2)
            
            valor_venta_linea = subtotal - descuento_linea
            
            # Calcular costo (margen entre 15-40% dependiendo del producto)
            categoria = df_producto[df_producto.Producto_key == prod].iloc[0].Categoria
            margenes = {
                CAT_ABARROTES: (0.20, 0.35),
                CAT_LIMPIEZA: (0.25, 0.40), 
                CAT_BEBIDAS: (0.15, 0.30),
                CAT_LACTEOS: (0.18, 0.32),
                CAT_PANADERIA: (0.30, 0.50),  # Mayor margen
                CAT_ENLATADOS: (0.20, 0.35),
                CAT_HIGIENE: (0.25, 0.40)
            }
            margen_min, margen_max = margenes.get(categoria, (0.20, 0.35))
            margen = random.uniform(margen_min, margen_max)
            costo_unitario = round(price_unit * (1 - margen), 2)
            costo_total_linea = round(costo_unitario * cantidad, 2)
            utilidad_linea = valor_venta_linea - costo_total_linea
            
            # Guardar detalle
            facturas_detalle.append({
                "idDetalleVenta": detalle_id,
                "NumeroFactura": numero_factura,
                "Linea": linea_contador,
                "Cantidad": cantidad,
                "PrecioUnitario": price_unit,
                "Subtotal": subtotal,
                "Descuento": descuento_linea,
                "ValorVenta": valor_venta_linea,
                "CostoUnitario": costo_unitario,
                "CostoVenta": costo_total_linea,
                "Utilidad": utilidad_linea,
                "MargenPorcentaje": round(margen * 100, 2),
                "IdVenta": fact_id,
                "Producto_key": int(prod)
            })
            
            detalle_id += 1
            linea_contador += 1  # Incrementar contador de líneas
            total_factura += valor_venta_linea
            total_costo += costo_total_linea
            total_descuento += descuento_linea
            total_cantidad += cantidad

        # Calcular comisión por forma de pago
        comision_porcentaje = df_forma_pago[df_forma_pago.FormaPago_key == forma_pago_id].iloc[0].ComisionPorcentaje
        comision_valor = round(total_factura * comision_porcentaje, 2)
        
        # ROI de promoción
        roi_promocion = 0
        if tiene_promocion and total_descuento > 0:
            costo_promocion = df_promocion[df_promocion.Promocion_key == promocion_id].iloc[0].CostoPromocion
            roi_promocion = round(((total_factura - total_costo) / max(total_descuento, 0.01)) * 100, 2) if total_descuento > 0 else 0
        
        # Crear factura cabecera
        facturas_cabecera.append({
            "IdVenta": fact_id,
            "NumeroFactura": numero_factura,
            "FechaHora": fecha.strftime("%Y-%m-%d %H:%M:%S"),
            "CantidadItems": len(productos_seleccionados),
            "CantidadTotal": total_cantidad,
            "Subtotal": round(sum(d['Subtotal'] for d in facturas_detalle if d['IdVenta'] == fact_id), 2),
            "DescuentoTotal": round(total_descuento, 2),
            "ValorVenta": round(total_factura, 2),
            "CostoVenta": round(total_costo, 2),
            "Utilidad": round(total_factura - total_costo, 2),
            "MargenPorcentaje": round(((total_factura - total_costo) / max(total_factura, 1)) * 100, 2),
            "ComisionFormaPago": comision_valor,
            "ValorNeto": round(total_factura - comision_valor, 2),
            "ROIPromocion": roi_promocion,
            "Tiempo_key": tiempo_key,
            "Cliente_key": cliente_id,
            "Empleado_key": empleado_id,
            "Sucursal_key": tienda_id,
            "Promocion_key": promocion_id,
            "FormaPago_key": forma_pago_id,
            "EstadoFactura": random.choices(["Completada", "Anulada"], weights=[0.98, 0.02])[0]
        })
        
        fact_id += 1

# Convertir a DataFrames
df_factura_cabecera = pd.DataFrame(facturas_cabecera)
df_factura_detalle = pd.DataFrame(facturas_detalle)

# Guardar archivos
df_factura_cabecera.to_csv(os.path.join(OUT_DIR, "fact_ventas_cabecera.csv"), index=False)
df_factura_detalle.to_csv(os.path.join(OUT_DIR, "fact_ventas_detalle.csv"), index=False)

# ---------- 10) MÉTRICAS AGREGADAS ADICIONALES ----------
print("\nGenerando métricas agregadas...")

# KPIs por tienda-mes
kpis_tienda_mes = []
kpi_id = 1

for tienda_id in df_tienda["Sucursal_key"]:
    for anio in [2023, 2024, 2025]:
        for mes in range(1, 13):
            fecha_inicio = datetime(anio, mes, 1)
            if mes == 12:
                fecha_fin = datetime(anio + 1, 1, 1) - timedelta(days=1)
            else:
                fecha_fin = datetime(anio, mes + 1, 1) - timedelta(days=1)
            
            # Filtrar facturas del período
            facturas_periodo = df_factura_cabecera[
                (df_factura_cabecera.Sucursal_key == tienda_id) &
                (pd.to_datetime(df_factura_cabecera.FechaHora).dt.date >= fecha_inicio.date()) &
                (pd.to_datetime(df_factura_cabecera.FechaHora).dt.date <= fecha_fin.date()) &
                (df_factura_cabecera.EstadoFactura == "Completada")
            ]
            
            if len(facturas_periodo) > 0:
                num_facturas = len(facturas_periodo)
                ventas_totales = facturas_periodo.ValorVenta.sum()
                utilidad_total = facturas_periodo.Utilidad.sum()
                ticket_promedio = facturas_periodo.ValorVenta.mean()
                items_promedio = facturas_periodo.CantidadItems.mean()
                
                # Clientes únicos
                clientes_unicos = facturas_periodo.Cliente_key.nunique()
                
                # Días operativos (simplificado)
                dias_operativos = (fecha_fin - fecha_inicio).days + 1
                ventas_por_dia = ventas_totales / max(dias_operativos, 1)
                
                kpis_tienda_mes.append({
                    "KPI_key": kpi_id,
                    "Anio": anio,
                    "Mes": mes,
                    "Sucursal_key": tienda_id,
                    "NumFacturas": num_facturas,
                    "VentasTotales": round(ventas_totales, 2),
                    "UtilidadTotal": round(utilidad_total, 2),
                    "MargenPromedio": round((utilidad_total / max(ventas_totales, 1)) * 100, 2),
                    "TicketPromedio": round(ticket_promedio, 2),
                    "ItemsPromedio": round(items_promedio, 2),
                    "ClientesUnicos": clientes_unicos,
                    "VentasPorDia": round(ventas_por_dia, 2),
                    "FacturasPorDia": round(num_facturas / max(dias_operativos, 1), 2)
                })
                kpi_id += 1

df_kpis = pd.DataFrame(kpis_tienda_mes)
df_kpis.to_csv(os.path.join(OUT_DIR, "kpis_tienda_mes.csv"), index=False)

# Análisis ABC de productos
print("Generando análisis ABC de productos...")

# Calcular ventas por producto
ventas_producto = df_factura_detalle.groupby("Producto_key").agg({
    "ValorVenta": "sum",
    "Cantidad": "sum",
    "Utilidad": "sum"
}).reset_index()

ventas_producto = ventas_producto.sort_values("ValorVenta", ascending=False)
ventas_producto["VentasAcumuladas"] = ventas_producto["ValorVenta"].cumsum()
ventas_producto["PorcentajeAcumulado"] = (ventas_producto["VentasAcumuladas"] / ventas_producto["ValorVenta"].sum()) * 100

# Clasificación ABC
def clasificar_abc(porcentaje):
    if porcentaje <= 70:
        return "A"
    elif porcentaje <= 90:
        return "B"
    else:
        return "C"

ventas_producto["ClasificacionABC"] = ventas_producto["PorcentajeAcumulado"].apply(clasificar_abc)
ventas_producto["Ranking"] = range(1, len(ventas_producto) + 1)

# Merge con información del producto
abc_productos = ventas_producto.merge(
    df_producto[["Producto_key", "Nombre", "Categoria", "Marca"]], 
    on="Producto_key"
)

abc_productos.to_csv(os.path.join(OUT_DIR, "analisis_abc_productos.csv"), index=False)

# ---------- 11) VALIDACIONES Y REPORTES ----------
print("\n" + "="*60)
print("VALIDACIONES Y RESUMEN")
print("="*60)

# Validación de integridad
print("\n📊 ARCHIVOS GENERADOS EN:", OUT_DIR)
print("-" * 40)

archivos_generados = [
    ("dim_tiempo.csv", len(df_tiempo), "Dimensión Tiempo"),
    ("dim_producto.csv", len(df_producto), "Dimensión Producto"), 
    ("dim_sucursal.csv", len(df_tienda), "Dimensión Sucursal"),
    ("dim_cliente.csv", len(df_cliente), "Dimensión Cliente"),
    ("dim_empleado.csv", len(df_empleado), "Dimensión Empleado"),
    ("dim_forma_pago.csv", len(df_forma_pago), "Dimensión Forma Pago"),
    ("dim_promocion.csv", len(df_promocion), "Dimensión Promoción"),
    ("fact_ventas_cabecera.csv", len(df_factura_cabecera), "Hechos Ventas - Cabecera"),
    ("fact_ventas_detalle.csv", len(df_factura_detalle), "Hechos Ventas - Detalle"),
    ("kpis_tienda_mes.csv", len(df_kpis), "KPIs Tienda-Mes"),
    ("analisis_abc_productos.csv", len(abc_productos), "Análisis ABC Productos")
]

for archivo, registros, descripcion in archivos_generados:
    print(f"✅ {descripcion:<30} {registros:>8,} registros")

print("\n📈 RESUMEN DE VENTAS")
print("-" * 40)
df_factura_cabecera['FechaHora'] = pd.to_datetime(df_factura_cabecera['FechaHora'])
ventas_por_anio = df_factura_cabecera.groupby(df_factura_cabecera.FechaHora.dt.year).agg({
    "ValorVenta": ["sum", "count"],
    "Utilidad": "sum"
}).round(2)

for anio in [2023, 2024, 2025]:
    if anio in ventas_por_anio.index:
        ventas = ventas_por_anio.loc[anio, ("ValorVenta", "sum")]
        facturas = ventas_por_anio.loc[anio, ("ValorVenta", "count")]
        utilidad = ventas_por_anio.loc[anio, ("Utilidad", "sum")]
        margen = (utilidad / ventas * 100) if ventas > 0 else 0
        
        print(f"📅 {anio}: ${ventas:>12,.0f} ventas | {facturas:>6,} facturas | {margen:>5.1f}% margen")

print("\n🏪 DISTRIBUCIÓN POR TIENDA")
print("-" * 40)
ventas_por_tienda = df_factura_cabecera.groupby("Sucursal_key").agg({
    "ValorVenta": ["sum", "count"],
    "Cliente_key": "nunique"
}).round(2)

tienda_info = df_tienda.set_index("Sucursal_key")
for tienda_id in sorted(df_tienda["Sucursal_key"]):
    if tienda_id in ventas_por_tienda.index:
        nombre = tienda_info.loc[tienda_id, "NombreSucursal"]
        ventas = ventas_por_tienda.loc[tienda_id, ("ValorVenta", "sum")]
        facturas = ventas_por_tienda.loc[tienda_id, ("ValorVenta", "count")]
        clientes = ventas_por_tienda.loc[tienda_id, ("Cliente_key", "nunique")]
        
        print(f"🏬 {nombre:<25} ${ventas:>10,.0f} | {facturas:>5,} fact | {clientes:>4,} clientes")

print("\n🎯 TOP 10 PRODUCTOS MÁS VENDIDOS")
print("-" * 40)
top_productos = abc_productos.head(10)
producto_info = df_producto.set_index("Producto_key")

for i, row in top_productos.iterrows():
    producto_id = row["Producto_key"]
    nombre = producto_info.loc[producto_id, "Nombre"][:30]
    ventas = row["ValorVenta"]
    clasificacion = row["ClasificacionABC"]
    
    print(f"{row['Ranking']:>2}. [{clasificacion}] {nombre:<30} ${ventas:>10,.0f}")

print("\n✅ VALIDACIONES DE INTEGRIDAD")
print("-" * 40)

# Validar foreign keys
errores = 0

# Validar referencias en facturas
fact_tiendas = set(df_factura_cabecera["Sucursal_key"])
dim_tiendas = set(df_tienda["Sucursal_key"])
if not fact_tiendas.issubset(dim_tiendas):
    print("❌ Error: Tiendas en facturas no existen en dimensión")
    errores += 1
else:
    print("✅ Referencias Sucursal: OK")

fact_productos = set(df_factura_detalle["Producto_key"])
dim_productos = set(df_producto["Producto_key"])
if not fact_productos.issubset(dim_productos):
    print("❌ Error: Productos en facturas no existen en dimensión")
    errores += 1
else:
    print("✅ Referencias Producto: OK")

# Validar que todas las facturas tienen detalles
facturas_con_detalle = set(df_factura_detalle["IdVenta"])
todas_facturas = set(df_factura_cabecera["IdVenta"])
if not todas_facturas.issubset(facturas_con_detalle):
    print("❌ Error: Facturas sin detalle encontradas")
    errores += 1
else:
    print("✅ Integridad Factura-Detalle: OK")

# Validar sumas
for fact_id in random.sample(list(todas_facturas), min(100, len(todas_facturas))):
    cabecera = df_factura_cabecera[df_factura_cabecera.IdVenta == fact_id].iloc[0]
    detalles = df_factura_detalle[df_factura_detalle.IdVenta == fact_id]
    
    suma_detalle = detalles["ValorVenta"].sum()
    valor_cabecera = cabecera["ValorVenta"]
    
    if abs(suma_detalle - valor_cabecera) > 0.01:  # Tolerancia por redondeo
        print(f"❌ Error: Suma incorrecta en factura {fact_id}")
        errores += 1
        break
else:
    print("✅ Validación Sumas: OK")

if errores == 0:
    print(f"\n🎉 GENERACIÓN COMPLETADA EXITOSAMENTE - {errores} errores")
else:
    print(f"\n⚠️  GENERACIÓN COMPLETADA CON {errores} ERRORES")

print("\n💡 PRÓXIMOS PASOS:")
print("   1. Cargar datos en tu herramienta de BI favorita")
print("   2. Crear dashboards con los KPIs generados")
print("   3. Analizar productos ABC para optimización de inventario")
print("   4. Revisar márgenes por categoría y tienda")
print("="*60)