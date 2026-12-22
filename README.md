# App 2: Administración General Temporada 2027 — Escuela de Básquet

Aplicación interna en **Streamlit** protegida con PIN para administrar y cargar datos en **todas las pestañas** de tu **Planilla Maestra Temporada 2027** (`1a1CX9AqhZzT7l29ZKNmEogUyZEDTeoQm1k7DaTSefTs`).

## Menú principal con botones para cada pestaña
- **Preinscripciones:** visualiza y filtra los inscriptos que llegan desde la App 1 (categoría, rama y estado de pago de enero) y descarga CSV.
- **Padrón General:** carga nuevos jugadores con categoría automática según fecha de nacimiento, rama y probable turno de escuela.
- **Documentación:** registra entregas de ficha médica, DNI, autorización y seguro con cálculo automático de estado (`Al día` / `Pendiente`).
- **Asistencia:** carga rápida de asistencias (`P`, `A`, `J`) con porcentaje automático.
- **Competencia:** registro de partidos/encuentros, sede, árbitros, lista de buena fe y aranceles.
- **Materiales:** alta y control de stock existente/necesario con cálculo automático de faltantes y presupuesto.

## Cómo conectarla a GitHub y Streamlit Cloud
1. Subí `app.py`, `requirements.txt`, `README.md` y `.streamlit/` a tu repositorio de GitHub para la App de administración.
2. Desplegala en [share.streamlit.io](https://share.streamlit.io).
3. En **Settings > Secrets**, pegá los mismos datos de `[gcp_service_account]` que ya usás en la App 1 (y opcionalmente cambiá `ADMIN_PIN`):
   ```toml
   ADMIN_PIN = "2027"
   GOOGLE_SHEET_ID = "1a1CX9AqhZzT7l29ZKNmEogUyZEDTeoQm1k7DaTSefTs"

   [gcp_service_account]
   type = "service_account"
   ...
   ```
