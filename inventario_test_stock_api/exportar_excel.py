import sqlite3
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

def exportar_a_excel():
    conn = sqlite3.connect("inventario_test.db")
    cursor = conn.cursor()

    wb = Workbook()
    # Eliminamos la hoja por defecto para crear las 3 nuestras
    wb.remove(wb.active)

    tablas = [
        ("Inventario", "SELECT * FROM inventario"),
        ("Despachos_Deposito_Central", "SELECT * FROM despachos_Deposito_Central"),
        ("Quiebres_Stock", "SELECT * FROM quiebres_stock"),
    ]

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    for nombre_hoja, query in tablas:
        ws = wb.create_sheet(title=nombre_hoja)
        cursor.execute(query)

        # Obtener nombres de columnas
        columnas = [desc[0] for desc in cursor.description]
        ws.append(columnas)

        # Dar estilo al encabezado
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font

        # Insertar filas
        for fila in cursor.fetchall():
            ws.append(list(fila))

        # Ajustar ancho de columnas automáticamente
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_len + 4

    archivo_salida = "inventario_test_Operaciones.xlsx"
    wb.save(archivo_salida)
    conn.close()
    print(f"Archivo generado correctamente: {archivo_salida}")

if __name__ == "__main__":
    exportar_a_excel()