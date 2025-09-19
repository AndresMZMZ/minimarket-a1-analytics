-- =======================================================
-- LOAD_DATA.SQL (versión corregida)
-- =======================================================

TRUNCATE TABLE fact_ventas_detalle, fact_ventas_cabecera, inventario, producto_proveedor, proveedor,
               dim_promocion, dim_forma_pago, dim_empleado, dim_cliente, dim_sucursal,
               dim_producto, dim_tiempo, kpis_tienda_mes, analisis_abc_productos
RESTART IDENTITY CASCADE;

-- =======================================================
-- 📥 DIMENSIONES PRIMERO
-- =======================================================
COPY dim_tiempo FROM '/csv-data/dim_tiempo.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY dim_producto FROM '/csv-data/dim_producto.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY dim_sucursal FROM '/csv-data/dim_sucursal.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY dim_cliente FROM '/csv-data/dim_cliente.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY dim_empleado FROM '/csv-data/dim_empleado.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY dim_forma_pago FROM '/csv-data/dim_forma_pago.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY dim_promocion FROM '/csv-data/dim_promocion.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY proveedor FROM '/csv-data/proveedor.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY producto_proveedor FROM '/csv-data/producto_proveedor.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY inventario FROM '/csv-data/inventario.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

-- =======================================================
-- 📥 FACT TABLES - CABECERA PRIMERO CON STAGING
-- =======================================================

-- STAGING para fact_ventas_cabecera (por problema con "10.0")
DROP TABLE IF EXISTS staging_fact_cabecera;
CREATE TEMP TABLE staging_fact_cabecera (
    IdVenta TEXT, NumeroFactura TEXT, FechaHora TEXT, CantidadItems TEXT, CantidadTotal TEXT,
    Subtotal TEXT, DescuentoTotal TEXT, ValorVenta TEXT, CostoVenta TEXT, Utilidad TEXT,
    MargenPorcentaje TEXT, ComisionFormaPago TEXT, ValorNeto TEXT, ROIPromocion TEXT,
    Tiempo_key TEXT, Cliente_key TEXT, Empleado_key TEXT, Sucursal_key TEXT,
    Promocion_key TEXT, FormaPago_key TEXT, EstadoFactura TEXT
);

COPY staging_fact_cabecera FROM '/csv-data/fact_ventas_cabecera.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

INSERT INTO fact_ventas_cabecera (
    idventa, numerofactura, fechahora, cantidaditems, cantidadtotal, subtotal, descuentototal,
    valorventa, costoventa, utilidad, margenporcentaje, comisionformapago, valorneto, roipromocion,
    tiempo_key, cliente_key, empleado_key, sucursal_key, promocion_key, formapago_key, estadofactura
)
SELECT
    (IdVenta::NUMERIC)::INT, NumeroFactura, FechaHora::TIMESTAMP, (CantidadItems::NUMERIC)::INT,
    (CantidadTotal::NUMERIC)::INT, Subtotal::NUMERIC(14,2), DescuentoTotal::NUMERIC(14,2),
    ValorVenta::NUMERIC(14,2), CostoVenta::NUMERIC(14,2), Utilidad::NUMERIC(14,2),
    MargenPorcentaje::NUMERIC(6,2), ComisionFormaPago::NUMERIC(12,2), ValorNeto::NUMERIC(14,2),
    ROIPromocion::NUMERIC(8,2),
    CASE WHEN NULLIF(TRIM(Tiempo_key),'') IS NULL THEN NULL ELSE (NULLIF(TRIM(Tiempo_key),'')::NUMERIC)::INT END,
    CASE WHEN NULLIF(TRIM(Cliente_key),'') IS NULL THEN NULL ELSE (NULLIF(TRIM(Cliente_key),'')::NUMERIC)::INT END,
    CASE WHEN NULLIF(TRIM(Empleado_key),'') IS NULL THEN NULL ELSE (NULLIF(TRIM(Empleado_key),'')::NUMERIC)::INT END,
    CASE WHEN NULLIF(TRIM(Sucursal_key),'') IS NULL THEN NULL ELSE (NULLIF(TRIM(Sucursal_key),'')::NUMERIC)::INT END,
    CASE WHEN NULLIF(TRIM(Promocion_key),'') IS NULL THEN NULL ELSE (NULLIF(TRIM(Promocion_key),'')::NUMERIC)::INT END,
    CASE WHEN NULLIF(TRIM(FormaPago_key),'') IS NULL THEN NULL ELSE (NULLIF(TRIM(FormaPago_key),'')::NUMERIC)::INT END,
    EstadoFactura
FROM staging_fact_cabecera;

DROP TABLE staging_fact_cabecera;

-- STAGING para fact_ventas_detalle
DROP TABLE IF EXISTS staging_fact_detalle;
CREATE TEMP TABLE staging_fact_detalle (
    col1 TEXT, col2 TEXT, col3 TEXT, col4 TEXT, col5 TEXT, col6 TEXT, col7 TEXT,
    col8 TEXT, col9 TEXT, col10 TEXT, col11 TEXT, col12 TEXT, col13 TEXT, col14 TEXT
);

COPY staging_fact_detalle FROM '/csv-data/fact_ventas_detalle.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

INSERT INTO fact_ventas_detalle (iddetalle, idventa, producto_key, cantidad, preciounitario, subtotal, descuento, total)
SELECT
    (col1::NUMERIC)::INT, (col13::NUMERIC)::INT, (col14::NUMERIC)::INT, (col4::NUMERIC)::INT,
    col5::NUMERIC, col6::NUMERIC, col7::NUMERIC, col8::NUMERIC
FROM staging_fact_detalle;

DROP TABLE staging_fact_detalle;

-- =======================================================
-- 📥 REPORTES / ANALÍTICA
-- =======================================================
COPY kpis_tienda_mes FROM '/csv-data/kpis_tienda_mes.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
COPY analisis_abc_productos FROM '/csv-data/analisis_abc_productos.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

-- =======================================================
-- 🔄 SECUENCIAS (con nombres en minúsculas)
-- =======================================================
SELECT setval(pg_get_serial_sequence('dim_tiempo','tiempo_key'), COALESCE((SELECT MAX(tiempo_key) FROM dim_tiempo),1), true);
SELECT setval(pg_get_serial_sequence('dim_producto','producto_key'), COALESCE((SELECT MAX(producto_key) FROM dim_producto),1), true);
SELECT setval(pg_get_serial_sequence('dim_sucursal','sucursal_key'), COALESCE((SELECT MAX(sucursal_key) FROM dim_sucursal),1), true);
SELECT setval(pg_get_serial_sequence('dim_cliente','cliente_key'), COALESCE((SELECT MAX(cliente_key) FROM dim_cliente),1), true);
SELECT setval(pg_get_serial_sequence('dim_empleado','empleado_key'), COALESCE((SELECT MAX(empleado_key) FROM dim_empleado),1), true);
SELECT setval(pg_get_serial_sequence('dim_forma_pago','formapago_key'), COALESCE((SELECT MAX(formapago_key) FROM dim_forma_pago),1), true);
SELECT setval(pg_get_serial_sequence('dim_promocion','promocion_key'), COALESCE((SELECT MAX(promocion_key) FROM dim_promocion),1), true);
SELECT setval(pg_get_serial_sequence('fact_ventas_cabecera','idventa'), COALESCE((SELECT MAX(idventa) FROM fact_ventas_cabecera),1), true);
SELECT setval(pg_get_serial_sequence('fact_ventas_detalle','iddetalle'), COALESCE((SELECT MAX(iddetalle) FROM fact_ventas_detalle),1), true);

-- =======================================================
-- 🧐 VALIDACIONES
-- =======================================================
SELECT 'dim_cliente' AS tabla, COUNT(*) FROM dim_cliente
UNION ALL SELECT 'dim_producto', COUNT(*) FROM dim_producto
UNION ALL SELECT 'dim_sucursal', COUNT(*) FROM dim_sucursal
UNION ALL SELECT 'dim_empleado', COUNT(*) FROM dim_empleado
UNION ALL SELECT 'dim_forma_pago', COUNT(*) FROM dim_forma_pago
UNION ALL SELECT 'dim_promocion', COUNT(*) FROM dim_promocion
UNION ALL SELECT 'dim_tiempo', COUNT(*) FROM dim_tiempo
UNION ALL SELECT 'fact_ventas_cabecera', COUNT(*) FROM fact_ventas_cabecera
UNION ALL SELECT 'fact_ventas_detalle', COUNT(*) FROM fact_ventas_detalle
UNION ALL SELECT 'proveedor', COUNT(*) FROM proveedor
UNION ALL SELECT 'producto_proveedor', COUNT(*) FROM producto_proveedor
UNION ALL SELECT 'inventario', COUNT(*) FROM inventario
UNION ALL SELECT 'kpis_tienda_mes', COUNT(*) FROM kpis_tienda_mes
UNION ALL SELECT 'analisis_abc_productos', COUNT(*) FROM analisis_abc_productos;