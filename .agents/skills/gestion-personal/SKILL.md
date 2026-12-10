---
name: gestion-personal
description: >-
  Opera la aplicación de Gestión Personal del usuario (registrar, editar, eliminar
  o consultar gastos e ingresos; consultar resúmenes mensuales; controlar domótica
  Smart Life/Tuya como aire acondicionado, TV, enchufe, aspiradora o escenas;
  registrar o consultar tenis, partidos, sueldos y ahorros) directamente contra el
  backend de Google Apps Script sin necesidad de abrir el navegador. Usar siempre
  que el usuario pida registrar un gasto/ingreso, preguntar cuánto gastó, controlar
  un dispositivo del hogar o cargar datos en su app personal.
---

# Gestión Personal — Ejecución Directa vía CLI

Esta skill permite ejecutar acciones reales en la aplicación de Gestión Personal
(Google Sheets + Tuya Smart Life a través de Google Apps Script) usando el script
sin dependencias [app_cli.py](./scripts/app_cli.py).

**Regla clave:** Nunca abras el navegador ni edites `index.html` para registrar
movimientos o accionar domótica. Ejecutá directamente `python3 .agents/skills/gestion-personal/scripts/app_cli.py ...`
(o `python` en Windows). Todo lo guardado impacta de inmediato en la web.

## 1. Registrar un gasto o ingreso

```bash
python3 .agents/skills/gestion-personal/scripts/app_cli.py registrar \
  --tipo Gasto \
  --monto 15000 \
  --concepto "Verdulería" \
  --categoria "Supermercado y Almacén" \
  --metodo "QR"
```

Parámetros opcionales:
- `--fecha YYYY-MM-DD` (si no se indica, usa la fecha de **hoy en Argentina UTC-3**).
- `--recurrente` (solo si el usuario indica que es un gasto/ingreso fijo o recurrente).
- `--nueva-categoria` (solo si el usuario pide explícitamente crear una categoría nueva).

### Mapeo de categorías habituales (usar siempre el nombre exacto)

**Gastos:**
- Verdulería, carnicería, panadería, súper, almacén, compras de comida para casa → `Supermercado y Almacén`
- PedidosYa, Rappi, hamburguesas, pizza, comida rápida → `Delivery y Comida Rápida`
- Cenar/almorzar afuera, cafetería, bar → `Restaurantes y Bares`
- Asado, previa, juntada con amigos → `Asados y Juntadas`
- Kiosco, golosinas, gaseosa, snacks → `Kiosco y Snacks`
- Alquiler → `Alquiler`
- Luz, gas, agua, internet, expensas → `Servicios del Hogar`
- Ferretería, arreglos, muebles, limpieza hogar → `Mantenimiento y Hogar`
- Nafta / carga de combustible → `Combustible`
- Uber, Cabify, SUBE, peajes, estacionamiento → `Transporte`
- Service, lavadero, repuestos auto → `Mantenimiento de Vehículo`
- Cancha, clases, pelotas, encordado, torneo de tenis → `Tenis`
- Gimnasio, fútbol, suplementos → `Deportes y Gimnasio`
- Darko (alimento, veterinario, accesorios mascota) → `Mascotas (Darko)`
- Farmacia, médico, obra social → `Farmacia y Salud`
- Peluquería, barbería → `Peluquería y Estética`
- Ropa, zapatillas → `Indumentaria y Calzado`
- Netflix, Spotify, YouTube, Google AI, iCloud → `Suscripciones Digitales`
- Pago de resumen tarjeta → `Tarjetas de Crédito`
- Cuotas / préstamos → `Préstamos y Cuotas`
- Cine, recitales, salidas → `Salidas y Ocio`
- Entradas / eventos → `Eventos`
- Electrónica, PC, periféricos → `Tecnología y Gadgets`
- Regalos → `Regalos`
- Familia → `Familia`
- Cursos, libros, facultad → `Educación`
- Viajes, hoteles, pasajes → `Vacaciones y Viajes`
- Seguros, patente, impuestos → `Seguros e Impuestos`
- Trámites → `Trámites`
- Otros no clasificables → `Gastos Varios`

**Ingresos (`--tipo Ingreso`):**
- `Salario`, `Adelantos o Reintegros`, `Honorarios y Extras`, `Inversiones y Rendimientos`, `Otros Ingresos`

*(Si una categoría falla o tenés dudas, ejecutá `app_cli.py config` para ver la lista viva desde Google Sheets.)*

### Mapeo de métodos de pago exactos
- Mercado Pago / QR / billetera escaneada → `QR`
- Transferencia bancaria / Mercado Pago transferencia → `Transferencia`
- Efectivo / cash → `Efectivo`
- Débito → `Tarjeta de débito`
- Crédito → `Tarjeta de crédito`
- Débito automático → `Débito automático`
- Si el usuario **no menciona método de pago**, podés omitir `--metodo` (queda vacío) o usar `Efectivo` solo si lo dijo explícitamente. No inventes el método si no fue indicado.

## 2. Consultar gastos, resúmenes, editar o eliminar

```bash
# Resumen del mes actual (totales + desglose por categoría)
python3 .agents/skills/gestion-personal/scripts/app_cli.py resumen

# Resumen de un mes específico o de hoy
python3 .agents/skills/gestion-personal/scripts/app_cli.py resumen --mes 2026-12
python3 .agents/skills/gestion-personal/scripts/app_cli.py resumen --hoy

# Últimos movimientos (opcionalmente filtrados)
python3 .agents/skills/gestion-personal/scripts/app_cli.py ultimos --limite 10
python3 .agents/skills/gestion-personal/scripts/app_cli.py ultimos --buscar verduleria

# Eliminar el último movimiento que coincida
python3 .agents/skills/gestion-personal/scripts/app_cli.py eliminar-movimiento \
  --tipo Gasto --concepto "Verdulería" --categoria "Supermercado y Almacén" --monto 15000

# Editar un movimiento existente
python3 .agents/skills/gestion-personal/scripts/app_cli.py editar-movimiento \
  --ant-tipo Gasto --ant-concepto "Verdulería" --ant-categoria "Supermercado y Almacén" --ant-monto 15000 \
  --nvo-monto 16500
```

## 3. Controlar domótica (Smart Life / Tuya)

```bash
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica status
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica enchufe --estado on
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica aire --estado on --modo cool --temp 24 --fan auto
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica aire --estado off
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica aspiradora --accion start
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica aspiradora --accion charge_go
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica tv --tecla power
python3 .agents/skills/gestion-personal/scripts/app_cli.py domotica escena --nombre llegue_casa
```

Escenas disponibles: `llegue_casa`, `salir_casa`, `modo_cine`, `apagar_todo`.

## 4. Otros módulos (Tenis, Partidos, Sueldos, Ahorros)

```bash
python3 .agents/skills/gestion-personal/scripts/app_cli.py tenis listar
python3 .agents/skills/gestion-personal/scripts/app_cli.py tenis registrar --rival "Juan" --resultado "6-4 6-3" --ganado
python3 .agents/skills/gestion-personal/scripts/app_cli.py partidos listar
python3 .agents/skills/gestion-personal/scripts/app_cli.py partidos registrar --rival "River" --estadio "Bombonera" --gf 2 --gc 0
python3 .agents/skills/gestion-personal/scripts/app_cli.py sueldos
python3 .agents/skills/gestion-personal/scripts/app_cli.py ahorros
```

## 5. Formato de respuesta al usuario (pensado para celular)

- Respondé **breve y directo** (ideal para leer rápido en el teléfono).
- Confirmá siempre los datos exactos registrados (monto, concepto, categoría, fecha y método).
- Si solo registraste o consultaste datos en Google Sheets (sin modificar archivos del repositorio), **no hagas commits ni `git push`**.
