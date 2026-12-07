import hashlib
import hmac
import re
import customtkinter as ctk
from tkinter import messagebox

# --- CONFIGURACIÓN DE COLORES (Basados en tu otra app) ---
COLOR_FONDO = "#0f172a"      # Azul oscuro profundo (fondo principal)
COLOR_PANEL = "#1e293b"      # Azul grisáceo (para las cajas)
COLOR_ACENTO = "#22d3ee"     # Cian brillante (botones y títulos)
COLOR_TEXTO = "#f8fafc"      # Blanco roto (texto normal)
COLOR_TEXTO_GRIS = "#94a3b8" # Gris claro (texto secundario)

CLAVE_MAESTRA = "doritoantrapp2026"

# Configuración global de la apariencia
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def generar_serial(id_equipo: str) -> str:
    limpio = id_equipo.strip().upper()
    firma = hmac.new(
        CLAVE_MAESTRA.encode("utf-8"),
        limpio.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest().upper()
    return f"ANT-{firma[:4]}-{firma[4:8]}-{firma[8:12]}-{firma[12:16]}"


class AppActivador(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("AntrApp · Generador de Licencias")
        self.geometry("500x420")
        self.resizable(False, False)
        self.configure(fg_color=COLOR_FONDO)

        self._construir_ui()

    def _construir_ui(self):
        # --- TÍTULO ---
        self.lbl_titulo = ctk.CTkLabel(
            self, 
            text="🔐 Generador de Licencias", 
            font=("Segoe UI", 22, "bold"),
            text_color=COLOR_ACENTO
        )
        self.lbl_titulo.pack(pady=(30, 5))

        self.lbl_subtitulo = ctk.CTkLabel(
            self, 
            text="Introduce el ID del equipo para generar su serial", 
            font=("Segoe UI", 13),
            text_color=COLOR_TEXTO_GRIS
        )
        self.lbl_subtitulo.pack(pady=(0, 20))

        # --- PANEL DE ENTRADA ---
        # Usamos un frame con bordes redondeados para que se vea como en tu app
        self.frame_entrada = ctk.CTkFrame(
            self, 
            fg_color=COLOR_PANEL, 
            corner_radius=12,
            border_width=1,
            border_color="#334155"
        )
        self.frame_entrada.pack(pady=10, padx=40, fill="x")

        self.lbl_id = ctk.CTkLabel(
            self.frame_entrada, 
            text="ID del equipo", 
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_TEXTO
        )
        self.lbl_id.pack(pady=(15, 5), padx=20, anchor="w")

        self.entry_id = ctk.CTkEntry(
            self.frame_entrada,
            width=380,
            height=40,
            font=("Consolas", 14),
            fg_color="#0f172a", # Fondo más oscuro dentro del panel
            border_color="#334155",
            text_color=COLOR_TEXTO
        )
        self.entry_id.pack(pady=(0, 15), padx=20)
        self.entry_id.bind("<Return>", lambda e: self._generar())

        # --- BOTÓN GENERAR ---
        self.btn_generar = ctk.CTkButton(
            self,
            text="GENERAR SERIAL",
            font=("Segoe UI", 14, "bold"),
            fg_color=COLOR_ACENTO,
            text_color="#000000", # Texto negro para que contraste con el cian
            hover_color="#06b6d4",
            height=45,
            corner_radius=8,
            command=self._generar
        )
        self.btn_generar.pack(pady=20)

        # --- PANEL DE RESULTADO ---
        self.frame_resultado = ctk.CTkFrame(
            self, 
            fg_color=COLOR_PANEL, 
            corner_radius=12,
            border_width=1,
            border_color="#334155"
        )
        self.frame_resultado.pack(pady=10, padx=40, fill="x")

        self.lbl_resultado = ctk.CTkLabel(
            self.frame_resultado,
            text="Esperando ID...",
            font=("Consolas", 16, "bold"),
            text_color=COLOR_TEXTO_GRIS
        )
        self.lbl_resultado.pack(pady=15)

        self.btn_copiar = ctk.CTkButton(
            self.frame_resultado,
            text="📋 Copiar Serial",
            font=("Segoe UI", 12),
            fg_color="transparent",
            text_color=COLOR_ACENTO,
            hover_color="#1e293b",
            border_width=1,
            border_color=COLOR_ACENTO,
            width=150,
            command=self._copiar
        )
        self.btn_copiar.pack(pady=(0, 15))

        self.entry_id.focus_set()

    def _generar(self):
        id_equipo = self.entry_id.get().strip()

        if not id_equipo:
            messagebox.showwarning("Aviso", "Debes introducir un ID de equipo.")
            return

        if not re.fullmatch(r"[A-Za-z0-9_\-]+", id_equipo):
            messagebox.showerror(
                "ID inválido",
                "El ID solo puede contener letras, números, guiones y guiones bajos.",
            )
            return

        serial = generar_serial(id_equipo)
        self.lbl_resultado.configure(text=serial, text_color=COLOR_ACENTO)
        self._ultimo_serial = serial

    def _copiar(self):
        serial = getattr(self, "_ultimo_serial", "")
        if serial:
            self.clipboard_clear()
            self.clipboard_append(serial)
            # Feedback visual rápido
            self.btn_copiar.configure(text="✅ ¡Copiado!")
            self.after(2000, lambda: self.btn_copiar.configure(text="📋 Copiar Serial"))


if __name__ == "__main__":
    app = AppActivador()
    app.mainloop()