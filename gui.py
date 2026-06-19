from pathlib import Path
import queue
import re
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.exporter import export_summary
from app.processor import SummaryResult, build_summary


class AssetReportApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Resumen de Activos")
        self.geometry("520x330")
        self.minsize(700, 520)
        self.configure(bg="#f4f6f8")

        self.status_var = tk.StringVar(value="Seleccione una carpeta para iniciar.")
        self.detail_var = tk.StringVar(value="Se procesarán los archivos .xlsx de la carpeta elegida.")
        self.progress_var = tk.DoubleVar(value=0)
        self.recursive_var = tk.BooleanVar(value=True)
        self.messages: queue.Queue[tuple[str, object]] = queue.Queue()

        self._configure_style()
        self._build_ui()
        self.after(100, self._poll_messages)

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Root.TFrame", background="#f4f6f8")
        style.configure("Panel.TFrame", background="#ffffff", relief="flat")
        style.configure(
            "Title.TLabel",
            background="#ffffff",
            foreground="#1f2937",
            font=("Segoe UI", 16, "bold"),
        )
        style.configure(
            "Body.TLabel",
            background="#ffffff",
            foreground="#4b5563",
            font=("Segoe UI", 10),
        )
        style.configure(
            "Status.TLabel",
            background="#ffffff",
            foreground="#2563eb",
            font=("Segoe UI", 10),
        )
        style.configure(
            "Option.TCheckbutton",
            background="#ffffff",
            foreground="#374151",
            font=("Segoe UI", 10),
        )
        style.configure(
            "Primary.TButton",
            font=("Segoe UI", 11, "bold"),
            padding=(18, 10),
            foreground="#ffffff",
            background="#1f4f7a",
        )
        style.configure(
            "Horizontal.TProgressbar",
            troughcolor="#e5e7eb",
            background="#1f4f7a",
            bordercolor="#e5e7eb",
            lightcolor="#1f4f7a",
            darkcolor="#1f4f7a",
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#173d61"), ("disabled", "#9ca3af")],
            foreground=[("disabled", "#f9fafb")],
        )

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        container = ttk.Frame(self, style="Root.TFrame", padding=24)
        container.grid(row=0, column=0, sticky="nsew")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        panel = ttk.Frame(container, style="Panel.TFrame", padding=28)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.columnconfigure(0, weight=1)

        ttk.Label(panel, text="Resumen de Activos de Información", style="Title.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
            pady=(0, 10),
        )
        ttk.Label(
            panel,
            text="Seleccione la carpeta que contiene los archivos Excel. Cuando el resumen esté listo, se pedirá dónde guardarlo.",
            style="Body.TLabel",
            wraplength=420,
        ).grid(row=1, column=0, sticky="w", pady=(0, 24))

        self.select_button = ttk.Button(
            panel,
            text="Procesar archivos",
            style="Primary.TButton",
            command=self._select_folder,
        )
        self.select_button.grid(row=2, column=0, sticky="ew", pady=(0, 22))

        self.recursive_check = ttk.Checkbutton(
            panel,
            text="Buscar también en subcarpetas",
            variable=self.recursive_var,
            style="Option.TCheckbutton",
        )
        self.recursive_check.grid(row=3, column=0, sticky="w", pady=(0, 18))

        self.progress = ttk.Progressbar(
            panel,
            mode="determinate",
            maximum=100,
            variable=self.progress_var,
            style="Horizontal.TProgressbar",
        )
        self.progress.grid(row=4, column=0, sticky="ew", pady=(0, 16))
        self.progress.grid_remove()

        ttk.Label(panel, textvariable=self.status_var, style="Status.TLabel", wraplength=420).grid(
            row=5,
            column=0,
            sticky="w",
            pady=(0, 8),
        )
        ttk.Label(panel, textvariable=self.detail_var, style="Body.TLabel", wraplength=420).grid(
            row=6,
            column=0,
            sticky="w",
        )

    def _select_folder(self) -> None:
        selected = filedialog.askdirectory(title="Seleccione la carpeta con archivos Excel")
        if not selected:
            return

        input_dir = Path(selected).expanduser()
        if not input_dir.exists() or not input_dir.is_dir():
            messagebox.showerror("Carpeta inválida", "La carpeta seleccionada no existe o no es válida.")
            return

        self.select_button.configure(state="disabled")
        self.recursive_check.configure(state="disabled")
        self.progress_var.set(0)
        self.progress.grid()
        self.status_var.set("Procesando archivos...")
        self.detail_var.set(str(input_dir))
        self.update_idletasks()

        worker = threading.Thread(
            target=self._run_processing,
            args=(input_dir, self.recursive_var.get()),
            daemon=True,
        )
        worker.start()

    def _run_processing(self, input_dir: Path, recursive: bool) -> None:
        try:
            result = build_summary(
                input_dir=input_dir,
                recursive=recursive,
                progress_callback=lambda message: self.messages.put(("progress", message)),
            )
            self.messages.put(("ready", result))
        except Exception as exc:
            self.messages.put(("error", exc))

    def _poll_messages(self) -> None:
        while True:
            try:
                kind, payload = self.messages.get_nowait()
            except queue.Empty:
                break

            if kind == "progress":
                self.status_var.set(str(payload))
                self._update_progress(str(payload))
            elif kind == "ready":
                self._ask_output_and_save(payload)
            elif kind == "error":
                self._finish_error(payload)

        self.after(100, self._poll_messages)

    def _ask_output_and_save(self, result: SummaryResult) -> None:
        self.progress_var.set(100)
        self.update_idletasks()
        self.progress.grid_remove()
        self.status_var.set("Resumen listo. Seleccione dónde guardarlo.")
        output_name = filedialog.asksaveasfilename(
            title="Guardar resumen",
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="resumen.xlsx",
        )

        if not output_name:
            self.select_button.configure(state="normal")
            self.recursive_check.configure(state="normal")
            self.status_var.set("Guardado cancelado.")
            self.detail_var.set("Puede seleccionar otra carpeta para generar el resumen nuevamente.")
            return

        output_path = Path(output_name)
        if output_path.suffix.lower() != ".xlsx":
            output_path = output_path.with_suffix(".xlsx")

        try:
            export_summary(result.summary, output_path)
        except Exception as exc:
            self._finish_error(exc)
            return

        self.select_button.configure(state="normal")
        self.recursive_check.configure(state="normal")
        self.status_var.set("Resumen guardado correctamente.")
        self.detail_var.set(f"Guardado en: {output_path}")
        self._open_file(output_path)
        self._show_result_window(output_path, result)

    def _finish_error(self, error: object) -> None:
        self.progress.grid_remove()
        self.select_button.configure(state="normal")
        self.recursive_check.configure(state="normal")
        self.status_var.set("No se pudo generar el resumen.")
        self.detail_var.set(str(error))
        messagebox.showerror("Error", str(error))

    def _update_progress(self, message: str) -> None:
        match = re.search(r"Procesados\s+(\d+)/(\d+)", message)
        if not match:
            return

        processed = int(match.group(1))
        total = int(match.group(2))
        if total > 0:
            self.progress_var.set(processed / total * 100)

    def _show_result_window(self, output_path: Path, result: SummaryResult) -> None:
        window = tk.Toplevel(self)
        window.title("Resumen generado")
        window.geometry("640x420")
        window.minsize(560, 360)
        window.transient(self)
        window.grab_set()

        container = ttk.Frame(window, padding=18)
        container.grid(row=0, column=0, sticky="nsew")
        window.columnconfigure(0, weight=1)
        window.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(2, weight=1)

        ttk.Label(
            container,
            text="Archivo guardado correctamente",
            font=("Segoe UI", 13, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        ttk.Label(
            container,
            text=f"Ubicación: {output_path}",
            wraplength=580,
        ).grid(row=1, column=0, sticky="w", pady=(0, 14))

        frame = ttk.Frame(container)
        frame.grid(row=2, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        text = tk.Text(frame, wrap="word", height=12)
        text.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        text.configure(yscrollcommand=scrollbar.set)

        messages = self._format_result_messages(result)
        text.insert("1.0", messages)
        text.configure(state="disabled")

        ttk.Button(window, text="Cerrar", command=window.destroy).grid(
            row=1,
            column=0,
            sticky="e",
            padx=18,
            pady=(0, 18),
        )

    def _format_result_messages(self, result: SummaryResult) -> str:
        lines = [
            f"Archivos encontrados: {result.files_found}",
            f"Archivos procesados: {result.files_processed}",
            f"Activos detectados: {result.total_assets}",
            "",
            "Advertencias y errores:",
        ]

        if not result.warnings and not result.errors:
            lines.append("Sin advertencias.")
            return "\n".join(lines)

        for warning in result.warnings:
            lines.append(f"- Advertencia: {warning}")
        for error in result.errors:
            lines.append(f"- Error: {error}")

        return "\n".join(lines)

    def _open_file(self, output_path: Path) -> None:
        try:
            if sys.platform.startswith("win"):
                os.startfile(output_path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(output_path)])
            else:
                subprocess.Popen(["xdg-open", str(output_path)])
        except Exception as exc:
            messagebox.showwarning(
                "No se pudo abrir el archivo",
                f"El archivo se guardó correctamente, pero no se pudo abrir automáticamente.\n\n{exc}",
            )


if __name__ == "__main__":
    AssetReportApp().mainloop()
