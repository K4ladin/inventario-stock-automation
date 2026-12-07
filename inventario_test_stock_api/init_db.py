import sqlite3

def inicializar_bd():
    conn = sqlite3.connect("inventario_test.db")
    cursor = conn.cursor()

    # 1. Tabla de Inventario
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventario (
            sku TEXT PRIMARY KEY,
            nombre_producto TEXT NOT NULL,
            stock_fisico INTEGER NOT NULL,
            stock_reservado INTEGER NOT NULL,
            deposito TEXT NOT NULL
        )
    """)

    # 2. Tabla de Despachos (Rama A)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS despachos_Deposito_Central (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            order_id TEXT UNIQUE NOT NULL,
            cliente TEXT NOT NULL,
            provincia TEXT NOT NULL,
            items_resumen TEXT NOT NULL,
            estado TEXT NOT NULL
        )
    """)

    # 3. Tabla de Quiebres de Stock (Rama B)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiebres_stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            order_id TEXT NOT NULL,
            cliente TEXT NOT NULL,
            email TEXT NOT NULL,
            detalle_quiebre TEXT NOT NULL
        )
    """)

    # Datos iniciales (idénticos a Google Sheets)
    productos = [
        ("COCHE-TRAVEL-NEG", "Cochecito Travel System Negro", 5, 2, "Deposito_Central"),
        ("SILLA-AUTO-GRIS", "Butaca Auto Isofix Gris", 3, 2, "Deposito_Central"),
        ("CUNA-COLECHO-BLA", "Cuna Colecho Blanca", 0, 0, "Deposito_Central"),
    ]

    cursor.executemany("""
        INSERT OR REPLACE INTO inventario (sku, nombre_producto, stock_fisico, stock_reservado, deposito)
        VALUES (?, ?, ?, ?, ?)
    """, productos)

    conn.commit()
    conn.close()
    print("Base de datos 'inventario_test.db' inicializada correctamente.")

if __name__ == "__main__":
    inicializar_bd()