import json
import sqlite3
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from exportar_excel import exportar_a_excel

def get_db_connection():
    conn = sqlite3.connect("inventario_test.db", timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def procesar_pedido(payload: dict) -> tuple[int, dict]:
    order_id = payload.get("order_id", "SIN_ID")
    payment_status = payload.get("payment_status", "")

    # 1. Filtro inicial: ignorar pagos no aprobados
    if payment_status.lower() != "approved":
        return 200, {
            "status": "ignored",
            "order_id": order_id,
            "reason": f"Pago en estado '{payment_status}', no se reserva stock."
        }

    customer = payload.get("customer", {})
    items = payload.get("items", [])
    conn = get_db_connection()
    cursor = conn.cursor()
    ahora_iso = datetime.now(timezone.utc).isoformat()

    try:
        # Bloqueo de escritura para evitar race conditions
        cursor.execute("BEGIN IMMEDIATE")

        evaluacion_items = []
        hay_quiebre = False

        # 2. Evaluar TODOS los ítems antes de modificar inventario (Atomicidad)
        for item in items:
            sku = item["sku"]
            qty = int(item["qty"])

            cursor.execute(
                "SELECT stock_fisico, stock_reservado FROM inventario WHERE sku = ? AND deposito = 'Deposito_Central'",
                (sku,)
            )
            fila = cursor.fetchone()

            if not fila:
                disponible = 0
                estado = "QUIEBRE"
                hay_quiebre = True
            else:
                disponible = fila["stock_fisico"] - fila["stock_reservado"]
                if disponible >= qty:
                    estado = "OK"
                else:
                    estado = "QUIEBRE"
                    hay_quiebre = True

            detalle = f"{sku} (Pidió: {qty} / Disp: {disponible}) -> {estado}"
            evaluacion_items.append({
                "sku": sku,
                "qty": qty,
                "estado": estado,
                "detalle": detalle
            })

        resumen_texto = " | ".join(x["detalle"] for x in evaluacion_items)

        # 3. Bifurcación (equivalente al Router de Make)
        if hay_quiebre:
            cursor.execute("""
                INSERT INTO quiebres_stock (fecha, order_id, cliente, email, detalle_quiebre)
                VALUES (?, ?, ?, ?, ?)
            """, (ahora_iso, order_id, customer.get("name", ""), customer.get("email", ""), resumen_texto))

            conn.commit()
            print(f"\n[ALERTA EMAIL -> ATC] Pedido {order_id} retenido por quiebre: {resumen_texto}\n")
            exportar_a_excel()  # Exportar a Excel cuando hay quiebre
            return 200, {
                "status": "on_hold_stock_shortage",
                "order_id": order_id,
                "detalle": resumen_texto
            }
        else:
            for item in evaluacion_items:
                cursor.execute("""
                    UPDATE inventario
                    SET stock_reservado = stock_reservado + ?
                    WHERE sku = ? AND deposito = 'Deposito_Central'
                """, (item["qty"], item["sku"]))

            cursor.execute("""
                INSERT INTO despachos_Deposito_Central (fecha, order_id, cliente, provincia, items_resumen, estado)
                VALUES (?, ?, ?, ?, ?, 'LISTO_PARA_DESPACHO')
            """, (ahora_iso, order_id, customer.get("name", ""), customer.get("province", ""), resumen_texto))

            conn.commit()
            exportar_a_excel()  # Exportar a Excel cuando hay despacho aprobado
            return 200, {
                "status": "approved_for_dispatch",
                "order_id": order_id,
                "detalle": resumen_texto
            }

    except sqlite3.IntegrityError:
        conn.rollback()
        return 409, {"detail": f"El pedido {order_id} ya fue procesado anteriormente (idempotencia)."}
    except Exception as e:
        conn.rollback()
        return 500, {"detail": f"Error interno procesando pedido: {str(e)}"}
    finally:
        conn.close()


class inventario_testHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/estado":
            conn = get_db_connection()
            inventario = [dict(r) for r in conn.execute("SELECT * FROM inventario").fetchall()]
            despachos = [dict(r) for r in conn.execute("SELECT * FROM despachos_Deposito_Central").fetchall()]
            quiebres = [dict(r) for r in conn.execute("SELECT * FROM quiebres_stock").fetchall()]
            conn.close()
            self._send_json(200, {"inventario": inventario, "despachos": despachos, "quiebres": quiebres})
        else:
            self._send_json(404, {"detail": "Ruta no encontrada"})

    def do_POST(self):
        if self.path == "/webhook/pedido":
            content_length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(content_length).decode("utf-8")
            try:
                payload = json.loads(raw_body)
            except json.JSONDecodeError:
                self._send_json(400, {"detail": "JSON inválido"})
                return

            status_code, response_data = procesar_pedido(payload)
            self._send_json(status_code, response_data)
        else:
            self._send_json(404, {"detail": "Ruta no encontrada"})


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), inventario_testHandler)
    print("Servidor Inventario_Test escuchando en http://127.0.0.1:8000 ...")
    server.serve_forever()