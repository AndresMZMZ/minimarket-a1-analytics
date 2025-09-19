-- =======================================================
-- 🗑️ LIMPIAR TABLAS SI EXISTEN
-- =======================================================
DROP TABLE IF EXISTS fact_ventas_detalle CASCADE;
DROP TABLE IF EXISTS fact_ventas_cabecera CASCADE;
DROP TABLE IF EXISTS inventario CASCADE;
DROP TABLE IF EXISTS producto_proveedor CASCADE;
DROP TABLE IF EXISTS proveedor CASCADE;
DROP TABLE IF EXISTS cadena CASCADE;
DROP TABLE IF EXISTS kpis_tienda_mes CASCADE;
DROP TABLE IF EXISTS analisis_abc_productos CASCADE;
DROP TABLE IF EXISTS dim_tiempo CASCADE;
DROP TABLE IF EXISTS dim_producto CASCADE;
DROP TABLE IF EXISTS dim_sucursal CASCADE;
DROP TABLE IF EXISTS dim_cliente CASCADE;
DROP TABLE IF EXISTS dim_empleado CASCADE;
DROP TABLE IF EXISTS dim_forma_pago CASCADE;
DROP TABLE IF EXISTS dim_promocion CASCADE;

-- =======================================================
-- 📊 DIMENSIONES
-- =======================================================

CREATE TABLE dim_tiempo (
    Tiempo_key SERIAL PRIMARY KEY,
    Fecha DATE NOT NULL,
    Dia INT,
    Mes INT,
    Anio INT,
    Trimestre INT,
    DiaSemana VARCHAR(20),
    NumDiaSemana INT,
    EsFestivo BOOLEAN,
    EsFinDeSemana BOOLEAN,
    FactorEstacional DECIMAL(5,2),
    NombreMes VARCHAR(20),
    Semana INT
);

CREATE TABLE dim_producto (
    Producto_key SERIAL PRIMARY KEY,
    CodBarras VARCHAR(50) UNIQUE,
    CodigoInterno VARCHAR(50),
    Nombre VARCHAR(255),
    Marca VARCHAR(100),
    Categoria VARCHAR(100),
    Subcategoria VARCHAR(100),
    UnidadMedida VARCHAR(50),
    Empaque VARCHAR(50),
    PrecioLista NUMERIC(12,2),
    MarcaPropia BOOLEAN,
    PopularidadScore NUMERIC(5,2),
    Perecedero BOOLEAN,
    Activo BOOLEAN
);

CREATE TABLE dim_sucursal (
    Sucursal_key SERIAL PRIMARY KEY,
    CodigoSucursal VARCHAR(20) UNIQUE,
    NombreSucursal VARCHAR(150),
    Direccion VARCHAR(250),
    Ciudad VARCHAR(100),
    Departamento VARCHAR(100),
    Region VARCHAR(100),
    Metros2 INT,
    FechaApertura DATE,
    TipoFormato VARCHAR(50),
    NumEmpleados INT,
    Activa BOOLEAN
);

CREATE TABLE dim_cliente (
    Cliente_key SERIAL PRIMARY KEY,
    CodigoCliente VARCHAR(50) UNIQUE,
    TipoDoc VARCHAR(10),
    NumDoc VARCHAR(50) UNIQUE,
    Nombre VARCHAR(100),
    Apellido VARCHAR(100),
    TipoCliente VARCHAR(50),
    Segmento VARCHAR(50),
    Genero VARCHAR(20),
    RangoEdad VARCHAR(20),
    Direccion TEXT,
    Telefono VARCHAR(50),
    Email VARCHAR(100),
    FechaRegistro DATE,
    TicketPromedio NUMERIC(12,2),
    Activo BOOLEAN
);

CREATE TABLE dim_empleado (
    Empleado_key SERIAL PRIMARY KEY,
    CodigoEmpleado VARCHAR(50) UNIQUE,
    Nombre VARCHAR(100),
    Apellido VARCHAR(100),
    Cargo VARCHAR(50),
    FechaIngreso DATE,
    TipoContrato VARCHAR(50),
    Telefono VARCHAR(50),
    Email VARCHAR(150),
    Sucursal_key INT REFERENCES dim_sucursal(Sucursal_key),
    SalarioBase NUMERIC(12,2),
    Activo BOOLEAN
);

CREATE TABLE dim_forma_pago (
    FormaPago_key SERIAL PRIMARY KEY,
    Forma VARCHAR(50),
    ComisionPorcentaje NUMERIC(5,3)
);

CREATE TABLE dim_promocion (
    Promocion_key SERIAL PRIMARY KEY,
    NombrePromocion VARCHAR(150),
    TipoReduccionPrecio VARCHAR(100),
    FechaInicio DATE,
    FechaFin DATE,
    ProveedorPublicidad VARCHAR(100),
    CostoPromocion NUMERIC(12,2),
    DescuentoPorcentaje NUMERIC(5,2),
    Activa BOOLEAN
);

-- =======================================================
-- 📦 TABLA DE HECHOS (CABECERA)
-- =======================================================

CREATE TABLE fact_ventas_cabecera (
    IdVenta             SERIAL PRIMARY KEY,
    NumeroFactura       VARCHAR(50),
    FechaHora           TIMESTAMP,
    CantidadItems       INT,
    CantidadTotal       INT,
    Subtotal            NUMERIC(14,2),
    DescuentoTotal      NUMERIC(14,2),
    ValorVenta          NUMERIC(14,2),
    CostoVenta          NUMERIC(14,2),
    Utilidad            NUMERIC(14,2),
    MargenPorcentaje    NUMERIC(6,2),
    ComisionFormaPago   NUMERIC(12,2),
    ValorNeto           NUMERIC(14,2),
    ROIPromocion        NUMERIC(8,2),
    Tiempo_key          INT,
    Cliente_key         INT,
    Empleado_key        INT,
    Sucursal_key        INT,
    Promocion_key       INT,
    FormaPago_key       INT,
    EstadoFactura       VARCHAR(50),

    -- 🔑 Relaciones
    CONSTRAINT fk_cliente    FOREIGN KEY (Cliente_key)   REFERENCES dim_cliente(Cliente_key),
    CONSTRAINT fk_sucursal   FOREIGN KEY (Sucursal_key)  REFERENCES dim_sucursal(Sucursal_key),
    CONSTRAINT fk_empleado   FOREIGN KEY (Empleado_key)  REFERENCES dim_empleado(Empleado_key),
    CONSTRAINT fk_promocion  FOREIGN KEY (Promocion_key) REFERENCES dim_promocion(Promocion_key),
    CONSTRAINT fk_forma_pago FOREIGN KEY (FormaPago_key) REFERENCES dim_forma_pago(FormaPago_key),
    CONSTRAINT fk_tiempo     FOREIGN KEY (Tiempo_key)    REFERENCES dim_tiempo(Tiempo_key)
);

-- =======================================================
-- 📦 TABLA DE HECHOS (DETALLE)
-- =======================================================

CREATE TABLE fact_ventas_detalle (
    IdDetalle SERIAL PRIMARY KEY,
    IdVenta INT REFERENCES fact_ventas_cabecera(IdVenta),
    Producto_key INT REFERENCES dim_producto(Producto_key),
    Cantidad INT,
    PrecioUnitario NUMERIC(12,2),
    Subtotal NUMERIC(14,2),
    Descuento NUMERIC(14,2),
    Total NUMERIC(14,2)
);

-- =======================================================
-- 📦 TABLAS AUXILIARES
-- =======================================================

-- Proveedores
CREATE TABLE proveedor (
    idProveedor SERIAL PRIMARY KEY,
    nombreProveedor VARCHAR(150),
    contacto VARCHAR(100),
    telefono VARCHAR(50),
    email VARCHAR(100),
    direccion TEXT
);

-- Relación producto - proveedor (M:N)
CREATE TABLE producto_proveedor (
    idProducto INT REFERENCES dim_producto(Producto_key),
    idProveedor INT REFERENCES proveedor(idProveedor),
    PRIMARY KEY (idProducto, idProveedor)
);

-- Inventario
CREATE TABLE inventario (
    idInventario SERIAL PRIMARY KEY,
    producto_key INT REFERENCES dim_producto(Producto_key),
    sucursal_key INT REFERENCES dim_sucursal(Sucursal_key),
    stock INT,
    fecha DATE
);

-- Cadena (grupos de sucursales)
CREATE TABLE cadena (
    idCadena SERIAL PRIMARY KEY,
    nombreCadena VARCHAR(150),
    descripcion TEXT
);

-- KPI de tiendas por mes
CREATE TABLE kpis_tienda_mes (
    idKPI SERIAL PRIMARY KEY,
    sucursal_key INT REFERENCES dim_sucursal(Sucursal_key),
    mes DATE,
    ventasTotales NUMERIC(14,2),
    clientesAtendidos INT,
    ticketPromedio NUMERIC(12,2)
);

-- Análisis ABC de productos
CREATE TABLE analisis_abc_productos (
    idAnalisis SERIAL PRIMARY KEY,
    producto_key INT REFERENCES dim_producto(Producto_key),
    categoriaABC CHAR(1),
    periodo DATE
);
