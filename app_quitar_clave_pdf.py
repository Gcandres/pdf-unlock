import io
import os
import streamlit as st
import pikepdf

st.set_page_config(
    page_title="Quitar Contraseña a PDF",
    page_icon="🔓",
    layout="centered"
)


def quitar_password_pdf(archivo_bytes: bytes, password: str) -> tuple[bool, str, bytes | None, int]:
    """
    Desbloquea PDFs con cifrado antiguo (RC4) o moderno (AES-128/AES-256),
    elimina restricciones de permisos y limpia firmas/bloqueos al reescribir.
    """
    clave = password.strip() if password else ""

    try:
        # Intenta abrir con la contraseña proporcionada (o vacía si solo tiene permisos bloqueados)
        with pikepdf.open(io.BytesIO(archivo_bytes), password=clave) as pdf:
            num_paginas = len(pdf.pages)

            # Eliminar firmas digitales o campos de firma bloqueados si existen en el AcroForm
            if "/AcroForm" in pdf.Root:
                acroform = pdf.Root["/AcroForm"]
                if "/SigFlags" in acroform:
                    del acroform["/SigFlags"]

            buffer_salida = io.BytesIO()
            # Al guardar sin parámetros de encryption, pikepdf guarda el PDF completamente sin contraseña ni restricciones
            pdf.save(buffer_salida)
            buffer_salida.seek(0)

            return (
                True,
                "PDF desbloqueado correctamente. Ya puedes descargarlo sin contraseña ni restricciones.",
                buffer_salida.getvalue(),
                num_paginas,
            )

    except pikepdf.PasswordError:
        return (
            False,
            "Contraseña incorrecta. Verifica que no tenga espacios extra o prueba con otro número de documento.",
            None,
            0,
        )
    except Exception as e:
        return False, f"No se pudo procesar el PDF: {str(e)}", None, 0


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
st.title("🔓 Quitar Contraseña y Restricciones a PDF")
st.write(
    "Compatible con cifrados antiguos y modernos (AES-256), certificados bancarios, "
    "extractos y documentos con restricciones de edición o firmas."
)

archivo_subido = st.file_uploader(
    "Selecciona un archivo PDF",
    type=["pdf"],
    accept_multiple_files=False
)

password_input = st.text_input(
    "Contraseña del PDF (déjalo vacío si solo tiene bloqueo de edición/impresión)",
    type="password",
    placeholder="Escribe la contraseña actual del documento"
)

if archivo_subido is not None:
    if st.button("🔓 Quitar Contraseña", type="primary"):
        with st.spinner("Desbloqueando PDF..."):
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
