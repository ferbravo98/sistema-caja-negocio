from datetime import datetime, date
import argparse
import sys

from caja.database import DB_NAME, Database
from caja.validation import ValidationError

CATEGORIAS_SUGERIDAS = [
    "Ventas",
    "Cobros",
    "Otros ingresos",
    "Proveedores",
    "Reposición",
    "Servicios",
    "Gastos varios",
]

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    TK_AVAILABLE = True
except ModuleNotFoundError:
    tk = None
    ttk = None
    messagebox = None
    TK_AVAILABLE = False


        


if TK_AVAILABLE:
    # Temas disponibles
    THEMES = {
        "light": {
            "bg": "#f5f7fa",
            "panel_bg": "#eef6fb",
            "primary": "#2b7cff",
            "danger": "#e04b4b",
            "text": "#0b2540",
            "row_odd": "#f7fbff",
            "row_even": "#eaf5fc",
        }
    }

    class RoundedButton(tk.Canvas):
        def __init__(self, parent, text, command=None, radius=10, padding=(12, 6), bg="#2b7cff", fg="#ffffff", hover=None, **kwargs):
            def _get_parent_bg(p):
                for key in ("background", "bg"):
                    try:
                        return p.cget(key)
                    except Exception:
                        pass
                try:
                    return p.master.cget("background")
                except Exception:
                    try:
                        return p.winfo_toplevel().cget("background")
                    except Exception:
                        return "#f5f7fa"

            parent_bg = _get_parent_bg(parent)
            width = kwargs.pop("width", None)
            height = kwargs.pop("height", None)
            canvas_kwargs = {"highlightthickness": 0, "bg": parent_bg}
            if width is not None:
                canvas_kwargs["width"] = width
            if height is not None:
                canvas_kwargs["height"] = height
            tk.Canvas.__init__(self, parent, **canvas_kwargs)
            self.radius = radius
            self.padding = padding
            self.command = command
            self.text = text
            self.fg = fg
            self.bg_color = bg
            self.hover = hover or bg
            self._id = None
            self._text_id = None
            self.bind("<Button-1>", self._on_click)
            self.bind("<Enter>", self._on_enter)
            self.bind("<Leave>", self._on_leave)
            self.bind("<Configure>", lambda e: self._draw())

        def _draw(self):
            self.delete("all")
            w = self.winfo_width()
            h = self.winfo_height()
            if w <= 1 or h <= 1:
                return
            r = min(self.radius, h // 2, w // 2)
            x1, y1, x2, y2 = 2, 2, w - 2, h - 2
            # corners via arcs and rectangles
            self.create_arc(x1, y1, x1 + 2 * r, y1 + 2 * r, start=90, extent=90, fill=self.bg_color, outline=self.bg_color)
            self.create_arc(x2 - 2 * r, y1, x2, y1 + 2 * r, start=0, extent=90, fill=self.bg_color, outline=self.bg_color)
            self.create_arc(x1, y2 - 2 * r, x1 + 2 * r, y2, start=180, extent=90, fill=self.bg_color, outline=self.bg_color)
            self.create_arc(x2 - 2 * r, y2 - 2 * r, x2, y2, start=270, extent=90, fill=self.bg_color, outline=self.bg_color)
            self.create_rectangle(x1 + r, y1, x2 - r, y2, fill=self.bg_color, outline=self.bg_color)
            self.create_rectangle(x1, y1 + r, x2, y2 - r, fill=self.bg_color, outline=self.bg_color)
            self._text_id = self.create_text(w // 2, h // 2, text=self.text, fill=self.fg, font=("Segoe UI", 10, "bold"))

        def _on_click(self, _=None):
            if callable(self.command):
                self.command()

        def _on_enter(self, _=None):
            self.bg_color, self._prev = self.hover, self.bg_color
            self._draw()

        def _on_leave(self, _=None):
            if hasattr(self, "_prev"):
                self.bg_color = self._prev
                self._draw()

    class AppCaja(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title("Caja del Negocio")
            self.geometry("980x640")
            self.minsize(900, 580)
            self.configure(bg="#f5f7fa")

            self.db = Database()
            self.current_theme = "light"

            self.estilo_base()
            self.crear_widgets()
            self.cargar_movimientos()
            self.actualizar_resumen()
            self.protocol("WM_DELETE_WINDOW", self.on_close)

        def on_close(self):
            self.db.cerrar()
            self.destroy()

        def estilo_base(self):
            style = ttk.Style(self)
            try:
                style.theme_use("clam")
            except Exception:
                pass
            colors = THEMES.get(self.current_theme, THEMES["light"])

            primary = colors["primary"]
            danger = colors["danger"]
            bg = colors["bg"]
            panel_bg = colors["panel_bg"]

            style.configure("TFrame", background=bg)
            style.configure("TLabel", background=bg)
            style.configure("TLabelframe", background=panel_bg)
            style.configure("TLabelframe.Label", background=panel_bg)

            style.configure("Titulo.TLabel", font=("Segoe UI", 18, "bold"), background=bg, foreground=colors.get("text"))
            style.configure("Subtitulo.TLabel", font=("Segoe UI", 11, "bold"), background=bg, foreground=colors.get("text"))
            style.configure("Grande.TButton", font=("Segoe UI", 11, "bold"), padding=8)
            style.configure("Accent.TButton", font=("Segoe UI", 11, "bold"), foreground="#ffffff", background=primary)
            style.map("Accent.TButton", background=[("active", primary), ("pressed", primary)])
            style.configure("Danger.TButton", font=("Segoe UI", 11, "bold"), foreground="#ffffff", background=danger)
            style.map("Danger.TButton", background=[("active", danger), ("pressed", danger)])

            style.configure("Treeview", rowheight=28, font=("Segoe UI", 10), background=panel_bg, fieldbackground=panel_bg)
            style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

            # actualizar fondo de la ventana
            try:
                self.configure(bg=bg)
            except Exception:
                pass

            # actualizar colores de filas si el tree ya existe
            try:
                self.tree.tag_configure("odd", background=colors.get("row_odd"))
                self.tree.tag_configure("even", background=colors.get("row_even"))
            except Exception:
                pass

        # Theme switching removed; app uses fixed 'light' theme


        def crear_widgets(self):
            contenedor = ttk.Frame(self, padding=15)
            contenedor.pack(fill="both", expand=True)

            titulo = ttk.Label(contenedor, text="Control de ingresos y egresos", style="Titulo.TLabel")
            titulo.pack(anchor="w", pady=(0, 12))

            panel_superior = ttk.Frame(contenedor)
            panel_superior.pack(fill="x", pady=(0, 12))

            # Tema fijo: light (sin conmutador)

            self.crear_formulario(panel_superior)
            self.crear_resumen(panel_superior)
            self.crear_tabla(contenedor)

        def crear_formulario(self, parent):
            marco = ttk.LabelFrame(parent, text="Cargar movimiento", padding=12)
            marco.pack(side="left", fill="both", expand=True, padx=(0, 8))

            ttk.Label(marco, text="Fecha (AAAA-MM-DD):", style="Subtitulo.TLabel").grid(row=0, column=0, sticky="w", pady=5)
            self.fecha_var = tk.StringVar(value=date.today().isoformat())
            ttk.Entry(marco, textvariable=self.fecha_var, width=20).grid(row=0, column=1, sticky="ew", pady=5)

            ttk.Label(marco, text="Tipo:", style="Subtitulo.TLabel").grid(row=1, column=0, sticky="w", pady=5)
            self.tipo_var = tk.StringVar(value="Ingreso")
            ttk.Combobox(
                marco,
                textvariable=self.tipo_var,
                values=["Ingreso", "Egreso"],
                state="readonly",
                width=18,
            ).grid(row=1, column=1, sticky="ew", pady=5)

            ttk.Label(marco, text="Categoría:", style="Subtitulo.TLabel").grid(row=2, column=0, sticky="w", pady=5)
            self.categoria_var = tk.StringVar()
            self.categoria_combo = ttk.Combobox(marco, textvariable=self.categoria_var, width=28)
            self.categoria_combo["values"] = CATEGORIAS_SUGERIDAS
            self.categoria_combo.grid(row=2, column=1, sticky="ew", pady=5)

            ttk.Label(marco, text="Descripción:", style="Subtitulo.TLabel").grid(row=3, column=0, sticky="w", pady=5)
            self.descripcion_var = tk.StringVar()
            ttk.Entry(marco, textvariable=self.descripcion_var, width=30).grid(row=3, column=1, sticky="ew", pady=5)

            ttk.Label(marco, text="Monto:", style="Subtitulo.TLabel").grid(row=4, column=0, sticky="w", pady=5)
            self.monto_var = tk.StringVar()
            ttk.Entry(marco, textvariable=self.monto_var, width=20).grid(row=4, column=1, sticky="ew", pady=5)

            botones = ttk.Frame(marco)
            botones.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))

            colors = THEMES.get(self.current_theme, THEMES["light"])
            guardar_btn = RoundedButton(botones, text="Guardar", command=self.guardar_movimiento, bg=colors["primary"], fg="#ffffff", width=110, height=34)
            guardar_btn.pack(side="left", padx=(0, 6))
            limpiar_btn = RoundedButton(botones, text="Limpiar", command=self.limpiar_formulario, bg="#9aa4b2", fg="#ffffff", width=90, height=34)
            limpiar_btn.pack(side="left")

            marco.columnconfigure(1, weight=1)

        def crear_resumen(self, parent):
            marco = ttk.LabelFrame(parent, text="Resumen", padding=12)
            marco.pack(side="left", fill="both", expand=True, padx=(8, 0))

            hoy = date.today().isoformat()
            mes_actual = date.today().strftime("%Y-%m")

            self.lbl_ingresos_dia = ttk.Label(marco, text="Ingresos del día: $0.00", font=("Arial", 12, "bold"))
            self.lbl_ingresos_dia.pack(anchor="w", pady=6)

            self.lbl_egresos_dia = ttk.Label(marco, text="Egresos del día: $0.00", font=("Arial", 12, "bold"))
            self.lbl_egresos_dia.pack(anchor="w", pady=6)

            self.lbl_saldo_dia = ttk.Label(marco, text="Saldo del día: $0.00", font=("Arial", 13, "bold"))
            self.lbl_saldo_dia.pack(anchor="w", pady=(6, 16))

            ttk.Separator(marco, orient="horizontal").pack(fill="x", pady=8)

            self.lbl_mes = ttk.Label(marco, text=f"Mes actual: {mes_actual}", font=("Arial", 11, "bold"))
            self.lbl_mes.pack(anchor="w", pady=4)

            self.lbl_ingresos_mes = ttk.Label(marco, text="Ingresos del mes: $0.00", font=("Arial", 11))
            self.lbl_ingresos_mes.pack(anchor="w", pady=4)

            self.lbl_egresos_mes = ttk.Label(marco, text="Egresos del mes: $0.00", font=("Arial", 11))
            self.lbl_egresos_mes.pack(anchor="w", pady=4)

            self.lbl_saldo_mes = ttk.Label(marco, text="Saldo del mes: $0.00", font=("Arial", 12, "bold"))
            self.lbl_saldo_mes.pack(anchor="w", pady=4)

            self.lbl_fecha_resumen = ttk.Label(marco, text=f"Resumen del día: {hoy}", font=("Arial", 10))
            self.lbl_fecha_resumen.pack(anchor="w", pady=(14, 0))

        def crear_tabla(self, parent):
            marco = ttk.LabelFrame(parent, text="Movimientos", padding=10)
            marco.pack(fill="both", expand=True)

            filtros = ttk.Frame(marco)
            filtros.pack(fill="x", pady=(0, 8))

            ttk.Label(filtros, text="Desde (AAAA-MM-DD):").pack(side="left")
            self.filtro_desde_var = tk.StringVar()
            ttk.Entry(filtros, textvariable=self.filtro_desde_var, width=14).pack(side="left", padx=(6, 12))

            ttk.Label(filtros, text="Hasta (AAAA-MM-DD):").pack(side="left")
            self.filtro_hasta_var = tk.StringVar()
            ttk.Entry(filtros, textvariable=self.filtro_hasta_var, width=14).pack(side="left", padx=(6, 12))

            colors = THEMES.get(self.current_theme, THEMES["light"])
            filtrar_btn = RoundedButton(filtros, text="Filtrar", command=self.cargar_movimientos, bg=colors["primary"], fg="#ffffff", width=90, height=30)
            filtrar_btn.pack(side="left", padx=(0, 6))
            ttk.Button(filtros, text="Ver todo", command=self.limpiar_filtros).pack(side="left", padx=(0, 6))
            eliminar_btn = RoundedButton(filtros, text="Eliminar seleccionado", command=self.eliminar_seleccionado, bg=colors["danger"], fg="#ffffff", width=160, height=30)
            eliminar_btn.pack(side="right")

            columnas = ("id", "fecha", "tipo", "categoria", "descripcion", "monto")
            self.tree = ttk.Treeview(marco, columns=columnas, show="headings")

            self.tree.heading("id", text="ID")
            self.tree.heading("fecha", text="Fecha")
            self.tree.heading("tipo", text="Tipo")
            self.tree.heading("categoria", text="Categoría")
            self.tree.heading("descripcion", text="Descripción")
            self.tree.heading("monto", text="Monto")

            self.tree.column("id", width=60, anchor="center")
            self.tree.column("fecha", width=110, anchor="center")
            self.tree.column("tipo", width=100, anchor="center")
            self.tree.column("categoria", width=170)
            self.tree.column("descripcion", width=320)
            self.tree.column("monto", width=120, anchor="e")

            # Alternado de colores para filas (se aplican como tags al insertar)
            # Tonos suaves que combinan con panel_bg (#eef6fb)
            self.tree.tag_configure("odd", background="#f7fbff")
            self.tree.tag_configure("even", background="#eaf5fc")

            scroll_y = ttk.Scrollbar(marco, orient="vertical", command=self.tree.yview)
            self.tree.configure(yscrollcommand=scroll_y.set)

            self.tree.pack(side="left", fill="both", expand=True)
            scroll_y.pack(side="right", fill="y")

        def guardar_movimiento(self):
            fecha = self.fecha_var.get().strip()
            tipo = self.tipo_var.get().strip()
            categoria = self.categoria_var.get().strip()
            descripcion = self.descripcion_var.get().strip()
            monto_texto = self.monto_var.get().strip()

            try:
                self.db.agregar_movimiento(fecha, tipo, categoria, descripcion, monto_texto)
            except ValidationError as exc:
                messagebox.showerror("Error", str(exc))
                return
            except Exception as exc:
                messagebox.showerror("Error", f"No se pudo guardar el movimiento: {exc}")
                return

            messagebox.showinfo("Éxito", "Movimiento guardado correctamente.")
            self.limpiar_formulario()
            self.cargar_movimientos()
            self.actualizar_resumen()

        def limpiar_formulario(self):
            self.fecha_var.set(date.today().isoformat())
            self.tipo_var.set("Ingreso")
            self.categoria_var.set("")
            self.descripcion_var.set("")
            self.monto_var.set("")

        def cargar_movimientos(self):
            for item in self.tree.get_children():
                self.tree.delete(item)

            fecha_desde = self.filtro_desde_var.get().strip() or None
            fecha_hasta = self.filtro_hasta_var.get().strip() or None

            try:
                movimientos = self.db.obtener_movimientos(fecha_desde, fecha_hasta)
            except ValidationError as exc:
                messagebox.showerror("Error", str(exc))
                return

            for idx, mov in enumerate(movimientos):
                mov_id, fecha, tipo, categoria, descripcion, monto = mov
                tag = "even" if idx % 2 else "odd"
                self.tree.insert("", "end", values=(mov_id, fecha, tipo, categoria, descripcion, f"$ {monto:,.2f}"), tags=(tag,))

        def limpiar_filtros(self):
            self.filtro_desde_var.set("")
            self.filtro_hasta_var.set("")
            self.cargar_movimientos()

        def eliminar_seleccionado(self):
            seleccionado = self.tree.selection()
            if not seleccionado:
                messagebox.showwarning("Atención", "Debe seleccionar un movimiento para eliminar.")
                return

            item = self.tree.item(seleccionado[0])
            movimiento_id = item["values"][0]

            confirmar = messagebox.askyesno("Confirmar", "¿Seguro que desea eliminar el movimiento seleccionado?")
            if not confirmar:
                return

            self.db.eliminar_movimiento(int(movimiento_id))
            self.cargar_movimientos()
            self.actualizar_resumen()
            messagebox.showinfo("Éxito", "Movimiento eliminado correctamente.")

        def actualizar_resumen(self):
            hoy = date.today().isoformat()
            mes_actual = date.today().strftime("%Y-%m")

            ingresos_dia, egresos_dia, saldo_dia = self.db.obtener_resumen_dia(hoy)
            ingresos_mes, egresos_mes, saldo_mes = self.db.obtener_resumen_mes(mes_actual)

            self.lbl_ingresos_dia.config(text=f"Ingresos del día: $ {ingresos_dia:,.2f}")
            self.lbl_egresos_dia.config(text=f"Egresos del día: $ {egresos_dia:,.2f}")
            self.lbl_saldo_dia.config(text=f"Saldo del día: $ {saldo_dia:,.2f}")

            self.lbl_mes.config(text=f"Mes actual: {mes_actual}")
            self.lbl_ingresos_mes.config(text=f"Ingresos del mes: $ {ingresos_mes:,.2f}")
            self.lbl_egresos_mes.config(text=f"Egresos del mes: $ {egresos_mes:,.2f}")
            self.lbl_saldo_mes.config(text=f"Saldo del mes: $ {saldo_mes:,.2f}")
            self.lbl_fecha_resumen.config(text=f"Resumen del día: {hoy}")


def imprimir_resumen_consola(db: Database):
    hoy = date.today().isoformat()
    mes_actual = date.today().strftime("%Y-%m")
    ingresos_dia, egresos_dia, saldo_dia = db.obtener_resumen_dia(hoy)
    ingresos_mes, egresos_mes, saldo_mes = db.obtener_resumen_mes(mes_actual)

    print("\n=== RESUMEN ===")
    print(f"Día {hoy} | Ingresos: $ {ingresos_dia:,.2f} | Egresos: $ {egresos_dia:,.2f} | Saldo: $ {saldo_dia:,.2f}")
    print(f"Mes {mes_actual} | Ingresos: $ {ingresos_mes:,.2f} | Egresos: $ {egresos_mes:,.2f} | Saldo: $ {saldo_mes:,.2f}")


def ejecutar_modo_consola(args):
    db = Database(args.db)
    try:
        if args.add:
            fecha, tipo, categoria, descripcion, monto = args.add
            movimiento_id = db.agregar_movimiento(fecha, tipo, categoria, descripcion, monto)
            print(f"Movimiento guardado con ID {movimiento_id}.")

        movimientos = db.obtener_movimientos(args.desde, args.hasta)
        print("\n=== MOVIMIENTOS ===")
        if not movimientos:
            print("No hay movimientos cargados.")
        else:
            for mov_id, fecha, tipo, categoria, descripcion, monto in movimientos:
                print(f"[{mov_id}] {fecha} | {tipo:<7} | {categoria:<15} | {descripcion:<20} | $ {monto:,.2f}")

        imprimir_resumen_consola(db)
    except ValidationError as exc:
        print(f"Error de validación: {exc}")
        sys.exit(1)
    finally:
        db.cerrar()

def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Caja simple para ingresos y egresos")
    parser.add_argument("--db", default=DB_NAME, help="Ruta de la base de datos SQLite")
    parser.add_argument("--cli", action="store_true", help="Forzar el modo consola")
    parser.add_argument("--desde", help="Filtrar desde una fecha AAAA-MM-DD")
    parser.add_argument("--hasta", help="Filtrar hasta una fecha AAAA-MM-DD")
    parser.add_argument(
        "--add",
        nargs=5,
        metavar=("FECHA", "TIPO", "CATEGORIA", "DESCRIPCION", "MONTO"),
        help="Agregar un movimiento desde consola",
    )
    parser.add_argument("--test", action="store_true", help="Ejecutar pruebas")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    
    if TK_AVAILABLE and not args.cli:
        app = AppCaja()
        try:
            app.mainloop()
        except KeyboardInterrupt:
            try:
                app.on_close()
            except Exception:
                pass
            print("Aplicación interrumpida por el usuario.")
        return

    if not TK_AVAILABLE and not args.cli:
        print("Tkinter no está disponible en este entorno. Se ejecutará en modo consola.")

    ejecutar_modo_consola(args)


if __name__ == "__main__":
    main()
