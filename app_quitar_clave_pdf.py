import io
import os
import streamlit as st
from pypdf import PdfReader, PdfWriter

st.set_page_config(
    page_title="Quitar Contraseña a PDF",
    page_icon="🔓",
    layout="centered"
)


def quitar_password_pdf(archivo_bytes: bytes, password: str) -> tuple[bool, str, bytes | None, int]:
    """
    Intenta abrir y reescribir un PDF sin cifrado.
    Retorna: (exito, mensaje, bytes_pdf_sin_clave, num_paginas)
    """
    try:
        reader = PdfReader(io.BytesIO(archivo_bytes))
        num_paginas = len(reader.pages)

        if reader.is_encrypted:
            # Si el usuario no escribió contraseña, intentamos clave vacía por si solo tenía permisos bloqueados
            clave_a_probar = password if password else ""
            resultado = reader.decrypt(clave_a_probar)

            if resultado == 0:
                return (
                    False,
                    "Contraseña incorrecta o el PDF requiere una clave de apertura válida.",
                    None,
                    num_paginas,
                )

        writer = PdfWriter()
        for pagina in reader.pages:
            writer.add_page(pagina)

        # Copiar metadatos básicos si existen y no están bloqueados
        if reader.metadata:
            try:
                metadatos_limpios = {
                    k: v for k, v in reader.metadata.items() if isinstance(v, str)
                }
                if metadatos_limpios:
                    writer.add_metadata(metadatos_limpios)
            except Exception:
                pass

        buffer_salida = io.BytesIO()
        writer.write(buffer_salida)
        buffer_salida.seek(0)

        return (
            True,
            "PDF desbloqueado correctamente. Ya puedes descargarlo sin contraseña.",
            buffer_salida.getvalue(),
            num_paginas,
        )

    except Exception as e:
        return False, f"Error al procesar el PDF: {str(e)}", None, 0


# --- ESTADO DE SESIÓN ---
if "pdf_desbloqueado_bytes" not in st.session_state:
    st.session_state.pdf_desbloqueado_bytes = None
if "nombre_descarga" not in st.session_state:
    st.session_state.nombre_descarga = ""
if "estado_msg" not in st.session_state:
    st.session_state.estado_msg = None
if "estado_ok" not in st.session_state:
    st.session_state.estado_ok = False


# --- INTERFAZ WEB ---
st.title("🔓 Quitar Contraseña a PDF")
st.write(
    "Sube un PDF protegido, escribe su contraseña y descarga una copia sin contraseña "
    "directamente desde tu navegador."
)

archivo_subido = st.file_uploader(
    "Selecciona un archivo PDF",
    type=["pdf"],
    accept_multiple_files=False
)

password_input = st.text_input(
    "Contraseña del PDF",
    type="password",
    placeholder="Escribe la contraseña actual del documento"
)

if archivo_subido is not None:
    if st.button("🔓 Quitar Contraseña", type="primary"):
        with st.spinner("Procesando PDF..."):
            exito, mensaje, pdf_limpio, paginas = quitar_password_pdf(
                archivo_subido.getvalue(),
                password_input
            )

        st.session_state.estado_ok = exito
        st.session_state.estado_msg = f"{mensaje} ({paginas} página(s))" if paginas else mensaje

        if exito and pdf_limpio:
            base, ext = os.path.splitext(archivo_subido.name)
            st.session_state.pdf_desbloqueado_bytes = pdf_limpio
            st.session_state.nombre_descarga = f"{base}_sin_password{ext or '.pdf'}"
        else:
            st.session_state.pdf_desbloqueado_bytes = None
else:
    st.session_state.pdf_desbloqueado_bytes = None
    st.session_state.estado_msg = None

if st.session_state.estado_msg:
    if st.session_state.estado_ok:
        st.success(st.session_state.estado_msg)
    else:
        st.error(st.session_state.estado_msg)

if st.session_state.pdf_desbloqueado_bytes is not None:
    st.download_button(
        label="⬇️ Descargar PDF sin Contraseña",
        data=st.session_state.pdf_desbloqueado_bytes,
        file_name=st.session_state.nombre_descarga,
        mime="application/pdf",
        type="primary"
    )