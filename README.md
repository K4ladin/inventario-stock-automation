# Motor de Validación de Stock y Automatización de Pedidos

Sistema de procesamiento de pedidos web diseñado para evitar ventas sin stock (overselling), automatizar la reserva de inventario en tiempo real y derivar alertas de quiebre de stock al equipo de Atención al Cliente.

El proyecto resuelve el mismo caso de negocio mediante dos arquitecturas complementarias:
1. Prototipo No-Code / Low-Code (`make_blueprint_stock.json`): Orquestación visual mediante Webhooks en Make, iteración de ítems, agregación de estados y persistencia en Google Sheets + alertas automáticas por Gmail.
2.  Backend Transaccional en Python (`init_db.py`, `main.py`, `exportar_excel.py`): Servidor HTTP nativo con base de datos relacional SQLite y generación automática de reportes ejecutivos en   Microsoft Excel (`.xlsx`).

---

## Reglas de Negocio Implementadas

* Filtro de pago:   Solo los pedidos con `payment_status: "approved"` disparan evaluación y reserva de stock.
* Atomicidad por pedido completo:   Antes de reservar una sola unidad, el motor evalúa todos los SKUs del pedido (`stock_fisico - stock_reservado >= qty`). Si al menos un producto no tiene disponibilidad suficiente,   el pedido completo pasa a estado retenido   para evitar bloquear mercadería parcial.
* Bifurcación operativa:  
    Stock disponible (`OK`):   Incrementa `stock_reservado` en inventario y registra la orden en `Despachos_Central`.
    Quiebre de stock (`QUIEBRE`):   Registra el detalle exacto del faltante en `Quiebres_Stock` y dispara una alerta a Atención al Cliente sin modificar el stock reservado.
* Control de concurrencia e idempotencia (versión Python/SQLite):   Uso de transacciones con bloqueo de escritura (`BEGIN IMMEDIATE`) para evitar condiciones de carrera ante compras simultáneas y restricción `UNIQUE` sobre `order_id` para impedir el doble procesamiento ante reintentos del webhook.

---

## Estructura del Proyecto

* `init_db.py`: Crea la base de datos SQLite (`inventario_test.db`) con las tablas `inventario`, `despachos_central` y `quiebres_stock`, cargando un catálogo inicial de prueba.
* `main.py`: Levanta el servidor REST local (`POST /webhook/pedido` y `GET /estado`), ejecuta la lógica transaccional y actualiza el reporte Excel tras cada operación.
* `exportar_excel.py`: Exporta las tres tablas relacionales a un libro multi-pestaña (`Inventario_Operaciones.xlsx`) con formato y ajuste automático de columnas usando `openpyxl`.
* `make_blueprint_stock.json`: Blueprint exportado del escenario equivalente construido en Make.

---

## Cómo Ejecutar la Versión en Python
* 1.  Instalar la dependencia para exportación a Excel:  

  pip install openpyxl

* 2. Inicializar la base de datos de prueba: 

  python init_db.py

* 3. Iniciar el servidor HTTP local (puerto 8000):

  python main.py

* 4. Enviar un pedido de prueba desde otra terminal (PowerShell):

$body = '{"order_id":"ORD-88412","created_at":"2026-12-01T14:22:10Z","customer":{"name":"Martina Martinez","email":"martina.martinez@email.com","province":"Buenos Aires"},"items":[{"sku":"COCHE-TRAVEL-NEG","qty":1,"unit_price":420000},{"sku":"SILLA-AUTO-GRIS","qty":2,"unit_price":310000}],"payment_status":"approved"}'

Invoke-RestMethod -Uri "[http://127.0.0.1:8000/webhook/pedido](http://127.0.0.1:8000/webhook/pedido)" -Method Post -ContentType "application/json" -Body $body

* 5. Consultar el estado actual de inventario, despachos y quiebres:

  Invoke-RestMethod -Uri "[http://127.0.0.1:8000/estado](http://127.0.0.1:8000/estado)" -Method Get | ConvertTo-Json -Depth 4#