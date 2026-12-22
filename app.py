from datetime import date, datetime
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Administración Temporada 2027 | Escuela de Básquet",
    page_icon="🏀",
    layout="wide",
)

DEFAULT_SHEET_ID = "1a1CX9AqhZzT7l29ZKNmEogUyZEDTeoQm1k7DaTSefTs"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{DEFAULT_SHEET_ID}/edit"

DATA_DIR = Path("data_admin")
DATA_DIR.mkdir(exist_ok=True)

CATEGORIAS = ["Naranjita", "Cebollitas", "U9", "U11", "U13", "U15", "U17", "Mayores"]
RAMAS = ["Masculino", "Femenino"]
TURNOS_ESCUELA = [
    "MAÑANA",
    "TARDE",
    "NOCHE",
    "MIXTO(MAÑANA-TARDE)",
    "MIXTO(TARDE-NOCHE)",
    "MIXTO(MAÑANA-NOCHE)",
]

TAB_SCHEMAS = {
    "Preinscripciones": [
        "Fecha Registro",
        "Apellido y Nombre",
        "Fecha de Nacimiento",
        "DNI",
        "Rama",
        "Categoría 2027",
        "Situación",
        "Probable Turno de Escuela",
        "Pagó Cuota Enero ($ 15.000)",
        "Comprobante Pago",
        "Tutor Responsable",
        "Teléfono Tutor",
        "Obra Social",
        "Observaciones Médicas",
        "Disponibilidad Horaria",
    ],
    "Padrón General": [
        "N°",
        "Apellido y Nombre",
        "Fecha de Nacimiento",
        "DNI",
        "Rama",
        "Categoría 2027",
        "Probable Turno de Escuela",
        "Teléfono Tutor",
        "Obra Social",
        "Observaciones Médicas",
        "Estado Inscripción",
    ],
    "Documentación": [
        "N°",
        "Apellido y Nombre",
        "Categoría 2027",
        "Ficha Médica / Apto Físico",
        "Fotocopia DNI",
        "Autorización Imagen y Salidas",
        "Seguro Deportivo",
        "Estado General",
    ],
    "Asistencia": [
        "N°",
        "Apellido y Nombre",
        "Categoría 2027",
        "Día 1",
        "Día 2",
        "Día 3",
        "Día 4",
        "Día 5",
        "Día 6",
        "Día 7",
        "Día 8",
        "Total Presentes",
        "Total Ausentes",
        "% Asistencia",
    ],
    "Competencia": [
        "Fecha",
        "Torneo / Encuentro",
        "Categoría",
        "Rival",
        "Sede",
        "Árbitros Designados",
        "Lista de Buena Fe",
        "Resultado",
        "Viático / Arancel Arbitral",
        "Observaciones",
    ],
    "Materiales": [
        "N°",
        "Categoría de Material",
        "Descripción del Ítem",
        "Medida / Detalle",
        "Stock Existente",
        "Stock Necesario 2027",
        "Faltante a Comprar",
        "Estado",
        "Prioridad",
        "Costo Unitario Estimado",
        "Subtotal Estimado",
        "Observaciones",
    ],
}


def assign_category(birth_date: date) -> str:
    year = birth_date.year
    if year >= 2022:
        return "Naranjita"
    if year in (2020, 2021):
        return "Cebollitas"
    if year in (2018, 2019):
        return "U9"
    if year in (2016, 2017):
        return "U11"
    if year in (2014, 2015):
        return "U13"
    if year in (2012, 2013):
        return "U15"
    if year in (2010, 2011):
        return "U17"
    return "Mayores"


def get_gspread_client():
    if not (hasattr(st, "secrets") and "gcp_service_account" in st.secrets):
        return None
    import gspread
    from google.oauth2.service_account import Credentials

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=scopes,
    )
    return gspread.authorize(creds)


def get_sheet_id() -> str:
    if hasattr(st, "secrets"):
        return st.secrets.get("GOOGLE_SHEET_ID", DEFAULT_SHEET_ID)
    return DEFAULT_SHEET_ID


def local_csv_path(tab_name: str) -> Path:
    safe = tab_name.lower().replace(" ", "_").replace("ó", "o").replace("í", "i").replace("é", "e")
    return DATA_DIR / f"{safe}.csv"


def load_tab(tab_name: str) -> tuple[pd.DataFrame, bool]:
    """Devuelve (dataframe, conectado_a_sheets)."""
    default_cols = TAB_SCHEMAS[tab_name]
    client = get_gspread_client()

    if client is not None:
        try:
            sh = client.open_by_key(get_sheet_id())
            ws = sh.worksheet(tab_name)
            values = ws.get_all_values()
            if not values:
                return pd.DataFrame(columns=default_cols), True
            # Si hay filas de KPI arriba en la hoja original, buscamos la fila de encabezados real
            header_idx = 0
            for idx, row in enumerate(values[:15]):
                joined = " ".join(row).lower()
                if any(k in joined for k in ("apellido", "fecha registro", "torneo", "descripción", "descripcion")):
                    header_idx = idx
                    break
            headers = [h.strip() or f"Col_{i+1}" for i, h in enumerate(values[header_idx])]
            data_rows = values[header_idx + 1 :]
            # Normalizar largo de filas
            width = len(headers)
            norm_rows = [r + [""] * (width - len(r)) if len(r) < width else r[:width] for r in data_rows]
            df = pd.DataFrame(norm_rows, columns=headers)
            df = df[df.apply(lambda r: any(str(v).strip() != "" for v in r), axis=1)].reset_index(drop=True)
            return df, True
        except Exception as exc:
            st.warning(f"No se pudo leer '{tab_name}' desde Google Sheets ({exc}). Usando copia local.")

    path = local_csv_path(tab_name)
    if path.exists():
        return pd.read_csv(path, dtype=str).fillna(""), False
    return pd.DataFrame(columns=default_cols), False


def append_row_to_tab(tab_name: str, row_values: list, headers_if_new: list) -> bool:
    """Agrega una fila al final de la pestaña en Google Sheets y guarda respaldo local."""
    client = get_gspread_client()
    saved_sheet = False

    if client is not None:
        try:
            import gspread

            sh = client.open_by_key(get_sheet_id())
            try:
                ws = sh.worksheet(tab_name)
            except gspread.WorksheetNotFound:
                ws = sh.add_worksheet(title=tab_name, rows=1000, cols=len(headers_if_new))
                ws.append_row(headers_if_new, value_input_option="USER_ENTERED")
            if not ws.row_values(1):
                ws.append_row(headers_if_new, value_input_option="USER_ENTERED")
            ws.append_row(row_values, value_input_option="USER_ENTERED")
            saved_sheet = True
        except Exception as exc:
            st.error(f"Error al guardar en Google Sheets ({exc}). Se guardó copia local.")

    # Respaldo local
    path = local_csv_path(tab_name)
    if path.exists():
        df_local = pd.read_csv(path, dtype=str).fillna("")
    else:
        df_local = pd.DataFrame(columns=headers_if_new)
    new_row = {col: str(val) for col, val in zip(headers_if_new, row_values)}
    df_local = pd.concat([df_local, pd.DataFrame([new_row])], ignore_index=True)
    df_local.to_csv(path, index=False)
    return saved_sheet


def go_to(page: str) -> None:
    st.session_state["vista"] = page
    st.rerun()


def render_top_nav(current_title: str) -> None:
    col_back, col_title, col_sheet = st.columns([1.2, 3.8, 1.5])
    with col_back:
        if st.button("⬅️ Menú principal", use_container_width=True):
            go_to("inicio")
    with col_title:
        st.markdown(f"## {current_title}")
    with col_sheet:
        st.link_button("📄 Abrir Planilla", SHEET_URL, use_container_width=True)
    st.divider()


def render_home() -> None:
    st.title("🏀 Administración General — Temporada 2027")
    st.subheader("Escuela de Básquet de Pico Truncado")

    connected = get_gspread_client() is not None
    if connected:
        st.success("✅ Conectado en vivo a la **Planilla Maestra Temporada 2027** en Google Sheets.")
    else:
        st.info(
            "ℹ️ Modo local activo. Para conectar en vivo con Google Sheets, pegá `[gcp_service_account]` "
            "en **Settings > Secrets** (ver `README.md`)."
        )

    st.markdown("### Elegí la pestaña que querés administrar:")

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("📝\n\nPreinscripciones", use_container_width=True, type="primary"):
            go_to("Preinscripciones")
    with c2:
        if st.button("👥\n\nPadrón General", use_container_width=True, type="primary"):
            go_to("Padrón General")
    with c3:
        if st.button("📄\n\nDocumentación", use_container_width=True, type="primary"):
            go_to("Documentación")

    st.write("")
    c4, c5, c6 = st.columns(3)
    with c4:
        if st.button("✅\n\nAsistencia", use_container_width=True, type="primary"):
            go_to("Asistencia")
    with c5:
        if st.button("🏆\n\nCompetencia", use_container_width=True, type="primary"):
            go_to("Competencia")
    with c6:
        if st.button("🏀\n\nMateriales", use_container_width=True, type="primary"):
            go_to("Materiales")

    st.divider()
    st.link_button("🔗 Abrir Planilla Maestra completa en Google Sheets", SHEET_URL, use_container_width=True)


def render_preinscripciones() -> None:
    render_top_nav("📝 Preinscripciones 2027")
    df, is_live = load_tab("Preinscripciones")
    st.caption("Fuente: Google Sheets en vivo" if is_live else "Fuente: copia local")

    if df.empty:
        st.info("Todavía no hay preinscripciones registradas.")
        return

    m1, m2, m3 = st.columns(3)
    m1.metric("Total preinscriptos", len(df))
    if "Pagó Cuota Enero ($ 15.000)" in df.columns:
        pagos = (df["Pagó Cuota Enero ($ 15.000)"].astype(str).str.strip().str.lower() == "sí").sum()
        m2.metric("Cuota Enero paga", int(pagos))
        m3.metric("Pendiente de pago", int(len(df) - pagos))

    col_f1, col_f2, col_f3 = st.columns(3)
    df_view = df.copy()
    if "Categoría 2027" in df_view.columns:
        cats = sorted(df_view["Categoría 2027"].dropna().unique().tolist())
        sel_c = col_f1.multiselect("Categoría", cats, default=cats)
        df_view = df_view[df_view["Categoría 2027"].isin(sel_c)]
    if "Rama" in df_view.columns:
        ramas = sorted(df_view["Rama"].dropna().unique().tolist())
        sel_r = col_f2.multiselect("Rama", ramas, default=ramas)
        df_view = df_view[df_view["Rama"].isin(sel_r)]
    if "Pagó Cuota Enero ($ 15.000)" in df_view.columns:
        estados = sorted(df_view["Pagó Cuota Enero ($ 15.000)"].dropna().unique().tolist())
        sel_p = col_f3.multiselect("Estado pago enero", estados, default=estados)
        df_view = df_view[df_view["Pagó Cuota Enero ($ 15.000)"].isin(sel_p)]

    st.dataframe(df_view, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Descargar CSV filtrado",
        data=df_view.to_csv(index=False).encode("utf-8-sig"),
        file_name="preinscripciones_filtradas_2027.csv",
        mime="text/csv",
    )


def render_padron() -> None:
    render_top_nav("👥 Padrón General")
    df, is_live = load_tab("Padrón General")

    with st.expander("➕ Cargar nuevo jugador/a al Padrón General", expanded=True):
        c_d, c_cat = st.columns(2)
        fnac = c_d.date_input(
            "Fecha de nacimiento",
            value=date(2015, 6, 15),
            min_value=date(1950, 1, 1),
            max_value=date.today(),
            format="DD/MM/YYYY",
        )
        cat_auto = assign_category(fnac)
        c_cat.markdown("**Categoría 2027 (automática)**")
        c_cat.success(f"🏀 {cat_auto}")

        with st.form("form_padron", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            nombre = c1.text_input("Apellido y Nombre *")
            dni = c2.text_input("DNI *")
            rama = c3.selectbox("Rama", RAMAS)
            c4, c5, c6 = st.columns(3)
            turno = c4.selectbox("Probable Turno de Escuela", TURNOS_ESCUELA)
            tel = c5.text_input("Teléfono Tutor *")
            estado = c6.selectbox("Estado Inscripción", ["Preinscripto", "Confirmado", "Baja"])
            c7, c8 = st.columns(2)
            obra = c7.text_input("Obra Social")
            obs = c8.text_input("Observaciones Médicas")

            if st.form_submit_button("Guardar en Padrón General", type="primary", use_container_width=True):
                if not (nombre.strip() and dni.strip()):
                    st.error("Completá al menos Apellido y Nombre y DNI.")
                else:
                    next_num = len(df) + 1
                    row = [
                        next_num,
                        nombre.strip(),
                        fnac.strftime("%d/%m/%Y"),
                        dni.strip(),
                        rama,
                        cat_auto,
                        turno,
                        tel.strip(),
                        obra.strip(),
                        obs.strip(),
                        estado,
                    ]
                    ok = append_row_to_tab("Padrón General", row, TAB_SCHEMAS["Padrón General"])
                    st.success("Jugador/a agregado en Google Sheets." if ok else "Jugador/a guardado en copia local.")
                    st.rerun()

    st.caption("Fuente: Google Sheets en vivo" if is_live else "Fuente: copia local")
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Descargar Padrón General (CSV)",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name="padron_general_2027.csv",
        mime="text/csv",
    )


def render_documentacion() -> None:
    render_top_nav("📄 Documentación")
    df, is_live = load_tab("Documentación")

    with st.expander("➕ Registrar control de documentación", expanded=True):
        with st.form("form_doc", clear_on_submit=True):
            c1, c2 = st.columns(2)
            nombre = c1.text_input("Apellido y Nombre *")
            cat = c2.selectbox("Categoría 2027", CATEGORIAS)
            c3, c4, c5, c6 = st.columns(4)
            ficha = c3.selectbox("Ficha Médica", ["Pendiente", "Entregada"])
            dni_doc = c4.selectbox("Fotocopia DNI", ["Pendiente", "Entregada"])
            aut = c5.selectbox("Autorización", ["Pendiente", "Entregada"])
            seg = c6.selectbox("Seguro Deportivo", ["Pendiente", "Activo"])

            if st.form_submit_button("Guardar documentación", type="primary", use_container_width=True):
                if not nombre.strip():
                    st.error("Ingresá el nombre del jugador/a.")
                else:
                    al_dia = ficha == "Entregada" and dni_doc == "Entregada" and aut == "Entregada" and seg == "Activo"
                    estado_gral = "Al día" if al_dia else "Pendiente"
                    row = [len(df) + 1, nombre.strip(), cat, ficha, dni_doc, aut, seg, estado_gral]
                    ok = append_row_to_tab("Documentación", row, TAB_SCHEMAS["Documentación"])
                    st.success("Guardado en Google Sheets." if ok else "Guardado en copia local.")
                    st.rerun()

    st.caption("Fuente: Google Sheets en vivo" if is_live else "Fuente: copia local")
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_asistencia() -> None:
    render_top_nav("✅ Asistencia")
    df, is_live = load_tab("Asistencia")

    with st.expander("➕ Cargar registro de asistencia", expanded=True):
        with st.form("form_asist", clear_on_submit=True):
            c1, c2 = st.columns(2)
            nombre = c1.text_input("Apellido y Nombre *")
            cat = c2.selectbox("Categoría 2027", CATEGORIAS)
            cols_d = st.columns(8)
            dias = [
                cols_d[i].selectbox(f"D{i+1}", ["", "P", "A", "J"], key=f"d_{i}")
                for i in range(8)
            ]
            if st.form_submit_button("Guardar asistencia", type="primary", use_container_width=True):
                if not nombre.strip():
                    st.error("Ingresá el nombre del jugador/a.")
                else:
                    pres = sum(1 for d in dias if d == "P")
                    aus = sum(1 for d in dias if d == "A")
                    total_marcados = pres + aus
                    pct = f"{round((pres / total_marcados) * 100)}%" if total_marcados > 0 else "0%"
                    row = [len(df) + 1, nombre.strip(), cat] + dias + [pres, aus, pct]
                    ok = append_row_to_tab("Asistencia", row, TAB_SCHEMAS["Asistencia"])
                    st.success("Guardado en Google Sheets." if ok else "Guardado en copia local.")
                    st.rerun()

    st.caption("Fuente: Google Sheets en vivo" if is_live else "Fuente: copia local")
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_competencia() -> None:
    render_top_nav("🏆 Competencia")
    df, is_live = load_tab("Competencia")

    with st.expander("➕ Cargar partido / encuentro", expanded=True):
        with st.form("form_comp", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            fecha = c1.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
            torneo = c2.text_input("Torneo / Encuentro *")
            cat = c3.selectbox("Categoría", CATEGORIAS)
            c4, c5, c6 = st.columns(3)
            rival = c4.text_input("Rival *")
            sede = c5.text_input("Sede / Gimnasio")
            arbitros = c6.text_input("Árbitros Designados")
            c7, c8, c9 = st.columns(3)
            lista = c7.selectbox("Lista de Buena Fe", ["Pendiente", "Enviada"])
            resultado = c8.text_input("Resultado")
            viatico = c9.number_input("Viático / Arancel ($)", min_value=0.0, step=1000.0)
            obs = st.text_input("Observaciones")

            if st.form_submit_button("Guardar encuentro", type="primary", use_container_width=True):
                if not (torneo.strip() and rival.strip()):
                    st.error("Completá Torneo y Rival.")
                else:
                    row = [
                        fecha.strftime("%d/%m/%Y"),
                        torneo.strip(),
                        cat,
                        rival.strip(),
                        sede.strip(),
                        arbitros.strip(),
                        lista,
                        resultado.strip(),
                        viatico,
                        obs.strip(),
                    ]
                    ok = append_row_to_tab("Competencia", row, TAB_SCHEMAS["Competencia"])
                    st.success("Guardado en Google Sheets." if ok else "Guardado en copia local.")
                    st.rerun()

    st.caption("Fuente: Google Sheets en vivo" if is_live else "Fuente: copia local")
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_materiales() -> None:
    render_top_nav("🏀 Materiales")
    df, is_live = load_tab("Materiales")

    with st.expander("➕ Cargar nuevo material al inventario", expanded=True):
        with st.form("form_mat", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            cat_m = c1.selectbox("Categoría", ["Pelotas", "Indumentaria", "Entrenamiento", "Botiquín", "Cancha"])
            desc = c2.text_input("Descripción del Ítem *")
            medida = c3.text_input("Medida / Detalle")
            c4, c5, c6, c7 = st.columns(4)
            stock_ex = c4.number_input("Stock Existente", min_value=0, step=1)
            stock_nec = c5.number_input("Stock Necesario 2027", min_value=0, step=1)
            estado = c6.selectbox("Estado", ["Bueno", "Regular", "Reponer", "Faltante"])
            prioridad = c7.selectbox("Prioridad", ["Alta", "Media", "Baja"])
            c8, c9 = st.columns(2)
            costo = c8.number_input("Costo Unitario Estimado ($)", min_value=0.0, step=1000.0)
            obs = c9.text_input("Observaciones")

            if st.form_submit_button("Guardar material", type="primary", use_container_width=True):
                if not desc.strip():
                    st.error("Ingresá la descripción del ítem.")
                else:
                    faltante = max(0, int(stock_nec) - int(stock_ex))
                    subtotal = faltante * float(costo)
                    row = [
                        len(df) + 1,
                        cat_m,
                        desc.strip(),
                        medida.strip(),
                        int(stock_ex),
                        int(stock_nec),
                        faltante,
                        estado,
                        prioridad,
                        float(costo),
                        subtotal,
                        obs.strip(),
                    ]
                    ok = append_row_to_tab("Materiales", row, TAB_SCHEMAS["Materiales"])
                    st.success("Material guardado en Google Sheets." if ok else "Material guardado en copia local.")
                    st.rerun()

    st.caption("Fuente: Google Sheets en vivo" if is_live else "Fuente: copia local")
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Descargar Materiales (CSV)",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name="materiales_2027.csv",
        mime="text/csv",
    )


# --- Autenticación simple con PIN ---
pin_correcto = st.secrets.get("ADMIN_PIN", "2027") if hasattr(st, "secrets") else "2027"
pin_ingresado = st.sidebar.text_input("PIN de Coordinación", type="password")

if pin_ingresado != pin_correcto:
    st.title("🔐 Administración — Escuela de Básquet 2027")
    st.info("Ingresá el PIN en la barra lateral para acceder a la gestión de la Planilla Maestra (por defecto: `2027`).")
    st.stop()

st.session_state.setdefault("vista", "inicio")
vista = st.session_state["vista"]

if vista == "inicio":
    render_home()
elif vista == "Preinscripciones":
    render_preinscripciones()
elif vista == "Padrón General":
    render_padron()
elif vista == "Documentación":
    render_documentacion()
elif vista == "Asistencia":
    render_asistencia()
elif vista == "Competencia":
    render_competencia()
elif vista == "Materiales":
    render_materiales()
else:
    render_home()
