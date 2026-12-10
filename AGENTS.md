# Instrucciones y Reglas del Proyecto

## Asistente Personal (Uso desde Celular / Remote Agents)
- Cuando el usuario pida **registrar, editar, eliminar o consultar gastos/ingresos**, consultar resúmenes financieros, controlar **domótica** (aire, TV, enchufe, aspiradora, escenas) o cargar/consultar datos de tenis, partidos, sueldos o ahorros:
  1. Activá y usá la skill `gestion-personal` (`.agents/skills/gestion-personal/SKILL.md`), que ejecuta los comandos directamente contra el backend de Google Apps Script mediante `.agents/skills/gestion-personal/scripts/app_cli.py`.
  2. **No abras el navegador** para registrar datos ni modifiques archivos del repositorio por este tipo de pedidos.
  3. Respondé de forma concisa confirmando lo registrado o consultado (pensado para pantalla de celular).

## Flujo de Trabajo y Git
- **Auto-Commit y Push:** Cada vez que se complete una nueva funcionalidad, corrección, refactorización o cambio solicitado por el usuario en el código (`index.html`, `script.txt`, etc.), se debe realizar automáticamente:
  1. `git add <archivos modificados>`
  2. `git commit -m "<tipo>(<alcance>): <descripción concisa>"`
  3. `git push origin main`
  De esta forma, el repositorio remoto siempre se mantiene sincronizado y con el árbol de trabajo limpio.
