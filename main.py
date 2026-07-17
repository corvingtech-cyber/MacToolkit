"""
MacToolkit — Herramienta de administración para macOS
Equivalente a El Tío Corving, pero para Mac.
Requiere: Python 3.9+ con tkinter (incluido en python.org, NO en Homebrew)
"""
import os, sys, threading, subprocess, shutil, time, stat, platform
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ── Colores ────────────────────────────────────────────────────────────────────
BG    = "#1a0000"
BG2   = "#2a0000"
FG    = "#ffcccc"
FG2   = "#cc8888"
RED   = "#ff4444"
GREEN = "#44ff88"
YELLOW= "#ffdd44"
BLUE  = "#88aaff"

# ── Utilidades ─────────────────────────────────────────────────────────────────
def human_size(n):
    for u in ("B","KB","MB","GB","TB"):
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"

def run(cmd, **kw):
    """Ejecuta un comando shell y devuelve (stdout, stderr, returncode)."""
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    return r.stdout, r.stderr, r.returncode

def run_sudo(cmd):
    """Ejecuta con sudo usando osascript (pide contraseña gráficamente)."""
    script = f'do shell script "{cmd}" with administrator privileges'
    r = subprocess.run(["osascript", "-e", script],
                       capture_output=True, text=True)
    return r.stdout, r.stderr, r.returncode

# ── Estilos ────────────────────────────────────────────────────────────────────
def apply_styles(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=FG,
                    fieldbackground=BG2, bordercolor="#550000",
                    darkcolor=BG2, lightcolor=BG2,
                    troughcolor=BG2, selectbackground="#550000",
                    selectforeground=FG, font=("Helvetica Neue", 10))
    style.configure("TFrame",      background=BG)
    style.configure("TLabelframe", background=BG, bordercolor="#550000")
    style.configure("TLabelframe.Label", background=BG, foreground=RED,
                    font=("Helvetica Neue", 10, "bold"))
    style.configure("TNotebook",   background=BG, bordercolor="#550000")
    style.configure("TNotebook.Tab", background=BG2, foreground=FG2,
                    padding=(12, 5))
    style.map("TNotebook.Tab",
              background=[("selected", BG)],
              foreground=[("selected", FG)])
    style.configure("TButton", background="#3a0000", foreground=FG,
                    bordercolor="#550000", padding=(8, 4))
    style.map("TButton",
              background=[("active", "#550000")],
              foreground=[("active", "#ffffff")])
    style.configure("Danger.TButton", background="#660000", foreground="#ffaaaa")
    style.configure("Success.TButton", background="#004400", foreground="#aaffaa")
    style.configure("TRadiobutton", background=BG, foreground=FG)
    style.configure("TCheckbutton", background=BG, foreground=FG)
    style.configure("TCombobox",    fieldbackground=BG2, foreground=FG,
                    selectbackground="#550000")
    style.configure("TScrollbar",   background=BG2, troughcolor=BG,
                    arrowcolor=FG2)
    style.configure("TProgressbar", background=RED, troughcolor=BG2)
    style.configure("Treeview", background=BG2, foreground=FG,
                    fieldbackground=BG2, rowheight=22)
    style.configure("Treeview.Heading", background="#3a0000", foreground=FG2)
    style.map("Treeview", background=[("selected","#550000")])

# ══════════════════════════════════════════════════════════════════════════════
# Tab: Renombrar equipo
# ══════════════════════════════════════════════════════════════════════════════
class TabRename(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._build()

    def _build(self):
        ttk.Label(self, text="Renombrar equipo Mac",
                  font=("Helvetica Neue", 14, "bold")).pack(anchor="w", padx=16, pady=(14,2))
        ttk.Label(self,
                  text="Cambia el nombre del equipo en red, Bluetooth y sistema.",
                  foreground=FG2).pack(anchor="w", padx=16, pady=(0,10))

        info_frame = ttk.LabelFrame(self, text="  Nombre actual  ", padding=12)
        info_frame.pack(fill="x", padx=16, pady=(0,8))

        self._lbl_current = ttk.Label(info_frame, text="Cargando…", foreground=FG2)
        self._lbl_current.pack(anchor="w")
        ttk.Button(info_frame, text="↻ Actualizar",
                   command=self._load_current).pack(anchor="w", pady=(6,0))

        new_frame = ttk.LabelFrame(self, text="  Nuevo nombre  ", padding=12)
        new_frame.pack(fill="x", padx=16, pady=(0,8))

        ttk.Label(new_frame,
                  text="Solo letras, números y guiones. Sin espacios ni caracteres especiales.",
                  foreground=YELLOW, font=("Helvetica Neue", 9)).pack(anchor="w", pady=(0,6))

        entry_row = ttk.Frame(new_frame)
        entry_row.pack(fill="x")
        self._entry = ttk.Entry(entry_row, font=("Helvetica Neue", 13), width=30)
        self._entry.pack(side="left", padx=(0,8))
        ttk.Button(entry_row, text="✔  Aplicar nombre",
                   style="Success.TButton",
                   command=self._apply).pack(side="left")

        self._lbl_result = ttk.Label(new_frame, text="", foreground=GREEN)
        self._lbl_result.pack(anchor="w", pady=(8,0))

        self._load_current()

    def _load_current(self):
        out, _, _ = run(["scutil", "--get", "ComputerName"])
        name = out.strip() or "(sin nombre)"
        self._lbl_current.configure(text=f"Nombre actual: {name}")

    def _apply(self):
        name = self._entry.get().strip()
        if not name:
            messagebox.showwarning("Nombre vacío", "Escribe un nombre primero.")
            return
        if not all(c.isalnum() or c == "-" for c in name):
            messagebox.showwarning("Nombre inválido",
                "Solo se permiten letras, números y guiones (-).")
            return

        # macOS usa tres nombres: ComputerName, HostName, LocalHostName
        cmds = [
            f"scutil --set ComputerName '{name}'",
            f"scutil --set HostName '{name}'",
            f"scutil --set LocalHostName '{name}'",
        ]
        full_cmd = " && ".join(cmds)
        _, err, code = run_sudo(full_cmd)

        if code == 0:
            self._lbl_result.configure(
                text=f"✔ Nombre cambiado a '{name}'. Reinicia para aplicar en red.",
                foreground=GREEN)
            self._load_current()
        else:
            self._lbl_result.configure(
                text=f"✘ Error: {err.strip()[:120]}", foreground=RED)

# ══════════════════════════════════════════════════════════════════════════════
# Tab: Archivos pesados
# ══════════════════════════════════════════════════════════════════════════════
class TabLargeFiles(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._scanning  = False
        self._checked   = set()
        self._lazy_dirs = {}
        self._build()

    def _build(self):
        ttk.Label(self, text="Archivos y carpetas pesadas",
                  font=("Helvetica Neue", 14, "bold")).pack(anchor="w", padx=16, pady=(14,2))

        ctrl = ttk.Frame(self)
        ctrl.pack(fill="x", padx=16, pady=(0,6))

        ttk.Label(ctrl, text="Carpeta raíz:").pack(side="left")
        self._entry_root = ttk.Entry(ctrl, width=38, font=("Helvetica Neue", 10))
        self._entry_root.insert(0, os.path.expanduser("~"))
        self._entry_root.pack(side="left", padx=(6,4))
        ttk.Button(ctrl, text="📂", width=3,
                   command=self._browse).pack(side="left", padx=(0,8))

        ttk.Label(ctrl, text="Mín:").pack(side="left")
        self._min_mb = ttk.Entry(ctrl, width=6, font=("Helvetica Neue", 10))
        self._min_mb.insert(0, "50")
        self._min_mb.pack(side="left", padx=(4,2))
        ttk.Label(ctrl, text="MB").pack(side="left", padx=(0,10))

        self._btn_scan = ttk.Button(ctrl, text="🔍  Escanear",
                                    command=self._start_scan)
        self._btn_scan.pack(side="left")

        self._lbl_status = ttk.Label(self, text="", foreground=FG2,
                                     font=("Helvetica Neue", 9))
        self._lbl_status.pack(anchor="w", padx=16)

        cols = ("check", "path", "size", "mod")
        tree_frame = tk.Frame(self, bg=BG)
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(4,0))

        vsb = ttk.Scrollbar(tree_frame, orient="vertical")
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal")
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")

        self.tree = ttk.Treeview(tree_frame, columns=cols, show="tree headings",
                                  selectmode="none",
                                  yscrollcommand=vsb.set,
                                  xscrollcommand=hsb.set)
        vsb.configure(command=self.tree.yview)
        hsb.configure(command=self.tree.xview)

        self.tree.heading("#0",     text="")
        self.tree.heading("check",  text="✔")
        self.tree.heading("path",   text="Ruta")
        self.tree.heading("size",   text="Tamaño")
        self.tree.heading("mod",    text="Modificado")
        self.tree.column("#0",      width=0, stretch=False)
        self.tree.column("check",   width=28, stretch=False, anchor="center")
        self.tree.column("path",    width=480)
        self.tree.column("size",    width=90,  anchor="e")
        self.tree.column("mod",     width=130, anchor="center")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<Button-1>",        self._on_click)
        self.tree.bind("<<TreeviewOpen>>",  self._on_expand)

        # Barra inferior
        bot = ttk.Frame(self)
        bot.pack(fill="x", padx=16, pady=6)
        self._lbl_sel = ttk.Label(bot, text="Nada seleccionado", foreground=FG2)
        self._lbl_sel.pack(side="left")
        ttk.Button(bot, text="🗑  Eliminar seleccionados",
                   style="Danger.TButton",
                   command=self._delete_selected).pack(side="right")

    def _browse(self):
        d = filedialog.askdirectory(initialdir=self._entry_root.get())
        if d:
            self._entry_root.delete(0, "end")
            self._entry_root.insert(0, d)

    def _dir_size(self, path):
        total = 0
        try:
            with os.scandir(path) as it:
                for e in it:
                    try:
                        if e.is_file(follow_symlinks=False):
                            total += e.stat().st_size
                        elif e.is_dir(follow_symlinks=False):
                            total += self._dir_size(e.path)
                    except Exception:
                        pass
        except Exception:
            pass
        return total

    def _start_scan(self):
        if self._scanning:
            return
        root = self._entry_root.get().strip()
        if not os.path.isdir(root):
            messagebox.showwarning("Carpeta inválida", f"No existe: {root}")
            return
        try:
            min_bytes = int(self._min_mb.get()) * 1024 * 1024
        except ValueError:
            min_bytes = 50 * 1024 * 1024

        self._scanning = True
        self._btn_scan.configure(state="disabled")
        self._lbl_status.configure(text="Escaneando…")
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._checked.clear()
        self._lazy_dirs.clear()

        def scan():
            results = []
            try:
                with os.scandir(root) as it:
                    for entry in it:
                        try:
                            if entry.is_symlink():
                                continue
                            if entry.is_file(follow_symlinks=False):
                                sz = entry.stat().st_size
                                if sz >= min_bytes:
                                    mtime = time.strftime("%Y-%m-%d",
                                        time.localtime(entry.stat().st_mtime))
                                    results.append(("file", entry.path, sz, mtime))
                            elif entry.is_dir(follow_symlinks=False):
                                sz = self._dir_size(entry.path)
                                if sz >= min_bytes:
                                    mtime = time.strftime("%Y-%m-%d",
                                        time.localtime(entry.stat().st_mtime))
                                    results.append(("dir", entry.path, sz, mtime))
                        except Exception:
                            pass
            except Exception as e:
                self.after(0, self._lbl_status.configure,
                           {"text": f"Error: {e}", "foreground": RED})
                return

            results.sort(key=lambda x: x[2], reverse=True)
            self.after(0, self._populate, results[:200])

        threading.Thread(target=scan, daemon=True).start()

    def _populate(self, results):
        self._scanning = False
        self._btn_scan.configure(state="normal")
        self._lbl_status.configure(
            text=f"{len(results)} elementos encontrados", foreground=FG2)

        for kind, path, sz, mtime in results:
            icon = "📁  " if kind == "dir" else "📄  "
            iid = self.tree.insert("", "end",
                values=("☐", icon + path, human_size(sz), mtime),
                open=False, tags=(kind,))
            if kind == "dir":
                self.tree.insert(iid, "end",
                    values=("", "  ⏳", "", ""), tags=("placeholder",))
                self._lazy_dirs[iid] = path

    def _on_expand(self, event):
        iid = self.tree.focus()
        if iid not in self._lazy_dirs:
            return
        folder = self._lazy_dirs.pop(iid)
        for child in self.tree.get_children(iid):
            self.tree.delete(child)

        def load():
            subdirs = []
            try:
                with os.scandir(folder) as it:
                    for e in it:
                        try:
                            if e.is_dir(follow_symlinks=False):
                                sz = self._dir_size(e.path)
                                if sz > 0:
                                    mdf = time.strftime("%Y-%m-%d",
                                        time.localtime(e.stat().st_mtime))
                                    subdirs.append((e.path, sz, mdf))
                        except Exception:
                            pass
            except Exception:
                pass
            subdirs.sort(key=lambda x: x[1], reverse=True)
            self.after(0, self._insert_children, iid, subdirs[:20])

        threading.Thread(target=load, daemon=True).start()

    def _insert_children(self, parent_iid, subdirs):
        parent_checked = parent_iid in self._checked
        for dpath, sz, mdf in subdirs:
            child_id = self.tree.insert(parent_iid, "end",
                values=("☑" if parent_checked else "☐",
                        "📁  " + dpath, human_size(sz), mdf),
                open=False, tags=("dir",))
            if parent_checked:
                self._checked.add(child_id)
            self.tree.insert(child_id, "end",
                values=("", "  ⏳", "", ""), tags=("placeholder",))
            self._lazy_dirs[child_id] = dpath

    def _on_click(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        tags = self.tree.item(iid, "tags")
        if "placeholder" in tags:
            return
        self._toggle(iid)
        self._update_sel_label()

    def _toggle(self, iid, state=None):
        if state is None:
            state = iid not in self._checked
        if state:
            self._checked.add(iid)
            self.tree.set(iid, "check", "☑")
        else:
            self._checked.discard(iid)
            self.tree.set(iid, "check", "☐")
        for child in self.tree.get_children(iid):
            self._toggle(child, state)

    def _update_sel_label(self):
        n = len(self._checked)
        self._lbl_sel.configure(
            text=f"{n} elemento(s) seleccionado(s)" if n else "Nada seleccionado")

    def _get_path(self, iid):
        raw = self.tree.item(iid, "values")[1]
        return raw.strip().lstrip("📁").lstrip("📄").strip()

    def _delete_selected(self):
        if not self._checked:
            messagebox.showinfo("Nada seleccionado", "Selecciona elementos primero.")
            return

        top_items = [iid for iid in self._checked
                     if self.tree.parent(iid) not in self._checked]
        paths = []
        for iid in top_items:
            p = self._get_path(iid)
            if p and os.path.exists(p):
                paths.append((iid, p))

        if not paths:
            return

        total_size = sum(
            os.path.getsize(p) if os.path.isfile(p) else self._dir_size(p)
            for _, p in paths
        )
        lista = "\n".join(f"  • {p}" for _, p in paths[:10])
        if len(paths) > 10:
            lista += f"\n  … y {len(paths)-10} más"

        if not messagebox.askyesno("⚠ Confirmar eliminación",
            f"Se eliminarán {len(paths)} elemento(s):\n{lista}\n\n"
            f"Espacio a liberar: {human_size(total_size)}\n\n"
            "⚠ Esta acción NO se puede deshacer. ¿Continuar?", icon="warning"):
            return

        def worker():
            for iid, path in paths:
                try:
                    if os.path.isfile(path) or os.path.islink(path):
                        os.remove(path)
                    else:
                        shutil.rmtree(path, onerror=_force_remove)
                    self.after(0, self.tree.delete, iid)
                    self._checked.discard(iid)
                except Exception as e:
                    # Intentar con sudo
                    run_sudo(f"rm -rf '{path}'")
                    self.after(0, self.tree.delete, iid)
                    self._checked.discard(iid)
            self.after(0, self._update_sel_label)

        threading.Thread(target=worker, daemon=True).start()

def _force_remove(func, path, exc_info):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass

# ══════════════════════════════════════════════════════════════════════════════
# Tab: Disco Booteable
# ══════════════════════════════════════════════════════════════════════════════
class TabBootable(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._working = False
        self._build()

    def _build(self):
        ttk.Label(self, text="Crear disco booteable de macOS",
                  font=("Helvetica Neue", 14, "bold")).pack(anchor="w", padx=16, pady=(14,2))
        ttk.Label(self,
                  text="Usa el instalador oficial de macOS descargado desde la App Store "
                       "para crear un USB booteable.",
                  foreground=FG2).pack(anchor="w", padx=16, pady=(0,10))

        # ── Paso 1: Disco destino ────────────────────────────────
        disk_frame = ttk.LabelFrame(self, text="  1. Disco USB destino  ", padding=10)
        disk_frame.pack(fill="x", padx=16, pady=(0,6))

        disk_row = ttk.Frame(disk_frame)
        disk_row.pack(fill="x")
        self.combo_disk = ttk.Combobox(disk_row, state="readonly", width=55,
                                       font=("Helvetica Neue", 10))
        self.combo_disk.pack(side="left", padx=(0,8))
        ttk.Button(disk_row, text="↻ Refrescar",
                   command=self._refresh_disks).pack(side="left")

        ttk.Label(disk_frame,
                  text="⚠  El disco se formateará completamente. Mínimo 16 GB recomendado.",
                  foreground=YELLOW, font=("Helvetica Neue", 9)).pack(anchor="w", pady=(4,0))

        self._disk_map = {}
        self._refresh_disks()

        # ── Paso 2: Versión de macOS ────────────────────────────
        ver_frame = ttk.LabelFrame(self, text="  2. Aplicación instaladora de macOS  ", padding=10)
        ver_frame.pack(fill="x", padx=16, pady=(0,6))

        ttk.Label(ver_frame,
                  text="Descarga el instalador desde la App Store y selecciónalo aquí:",
                  foreground=FG2).pack(anchor="w", pady=(0,6))

        # Instaladores comunes
        INSTALLERS = [
            ("macOS Sequoia",    "/Applications/Install macOS Sequoia.app"),
            ("macOS Sonoma",     "/Applications/Install macOS Sonoma.app"),
            ("macOS Ventura",    "/Applications/Install macOS Ventura.app"),
            ("macOS Monterey",   "/Applications/Install macOS Monterey.app"),
            ("macOS Big Sur",    "/Applications/Install macOS Big Sur.app"),
            ("macOS Catalina",   "/Applications/Install macOS Catalina.app"),
        ]

        self._installer_path = tk.StringVar()
        found = [(n, p) for n, p in INSTALLERS if os.path.exists(p)]

        if found:
            combo_vals = [f"{n}  →  {p}" for n, p in found]
            self.combo_ver = ttk.Combobox(ver_frame, values=combo_vals,
                                          textvariable=self._installer_path,
                                          state="readonly", width=60,
                                          font=("Helvetica Neue", 10))
            self.combo_ver.current(0)
            self._installer_path.set(found[0][1])
            self.combo_ver.pack(anchor="w", pady=(0,6))
            self.combo_ver.bind("<<ComboboxSelected>>", self._on_ver_select)
        else:
            ttk.Label(ver_frame,
                      text="No se detectó ningún instalador en /Applications.",
                      foreground=RED).pack(anchor="w", pady=(0,4))

        browse_row = ttk.Frame(ver_frame)
        browse_row.pack(fill="x")
        self._lbl_installer = ttk.Label(browse_row,
            text=found[0][1] if found else "(ninguno detectado)",
            foreground=FG2, font=("Helvetica Neue", 9))
        self._lbl_installer.pack(side="left", padx=(0,8))
        ttk.Button(browse_row, text="📂 Buscar manualmente",
                   command=self._browse_installer).pack(side="left")

        ttk.Label(ver_frame,
                  text="Si no tienes el instalador: App Store → busca 'macOS Sonoma' → Obtener",
                  foreground=FG2, font=("Helvetica Neue", 8)).pack(anchor="w", pady=(8,0))

        # ── Log + progreso ───────────────────────────────────────
        self._progress_zone = tk.Frame(self, bg=BG)
        # se muestra solo al crear

        self.lbl_status = tk.Label(self, text="", bg=BG, fg=FG,
                                   font=("Helvetica Neue", 11, "bold"))
        self.lbl_status.pack(anchor="w", padx=16)

        self.progress = ttk.Progressbar(self, mode="determinate", length=700)

        log_frame = tk.Frame(self, bg=BG)
        log_frame.pack(fill="x", padx=16, pady=(4,0))
        self.log = tk.Text(log_frame, state="disabled", height=5,
                           bg=BG2, fg=FG, font=("Menlo", 9),
                           relief="flat", borderwidth=0, wrap="word")
        vsb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.log.pack(fill="x")

        # ── Botón crear ─────────────────────────────────────────
        btn_frame = tk.Frame(self, bg=BG)
        btn_frame.pack(pady=12)
        self.btn_create = ttk.Button(btn_frame,
            text="  🔴  Crear USB Booteable  ",
            style="Danger.TButton",
            command=self._start)
        self.btn_create.pack(ipadx=16, ipady=6)

    def _on_ver_select(self, event):
        val = self.combo_ver.get()
        path = val.split("  →  ")[-1].strip() if "→" in val else val
        self._installer_path.set(path)
        self._lbl_installer.configure(text=path)

    def _browse_installer(self):
        path = filedialog.askdirectory(
            title="Selecciona la app instaladora de macOS",
            initialdir="/Applications")
        if path:
            self._installer_path.set(path)
            self._lbl_installer.configure(text=path)

    def _refresh_disks(self):
        self._disk_map.clear()
        out, _, _ = run(["diskutil", "list", "-plist", "external"])
        # Parsear plist para obtener discos externos
        try:
            import plistlib
            data = plistlib.loads(out.encode() if isinstance(out, str) else out)
            disks = data.get("AllDisksAndPartitions", [])
        except Exception:
            disks = []

        display = []
        for disk in disks:
            dev  = disk.get("DeviceIdentifier", "")
            size = disk.get("Size", 0)
            parts = disk.get("Partitions", [])
            label = ""
            if parts:
                label = parts[0].get("VolumeName", "")
            entry = f"/dev/{dev}  —  {human_size(size)}"
            if label:
                entry += f"  [{label}]"
            display.append(entry)
            self._disk_map[entry] = f"/dev/{dev}"

        if display:
            self.combo_disk["values"] = display
            self.combo_disk.current(0)
        else:
            self.combo_disk["values"] = ["(No se detectaron discos externos)"]
            self.combo_disk.current(0)

    def _log(self, msg, color=FG):
        self.log.configure(state="normal")
        tag = f"c{color}"
        self.log.insert("end", msg + "\n", tag)
        self.log.tag_configure(tag, foreground=color)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _start(self):
        if self._working:
            return

        sel = self.combo_disk.get()
        if sel not in self._disk_map:
            messagebox.showwarning("Sin disco",
                "Conecta un USB y pulsa Refrescar.")
            return

        disk = self._disk_map[sel]
        installer = self._installer_path.get().strip()

        if not installer or not os.path.exists(installer):
            messagebox.showwarning("Sin instalador",
                "Selecciona la aplicación instaladora de macOS primero.")
            return

        # createinstallmedia necesita el binario dentro del .app
        create_bin = os.path.join(installer,
            "Contents/Resources/createinstallmedia")
        if not os.path.exists(create_bin):
            messagebox.showerror("Instalador inválido",
                f"No se encontró createinstallmedia en:\n{installer}\n\n"
                "Asegúrate de seleccionar la app instaladora completa (*.app), "
                "no un .dmg ni otro archivo.")
            return

        name_ver = os.path.basename(installer).replace("Install ", "").replace(".app", "")

        if not messagebox.askyesno("⚠ CONFIRMAR",
                f"Se creará un USB booteable de {name_ver} en:\n  {disk}\n\n"
                "⚠ EL DISCO SE BORRARÁ COMPLETAMENTE.\n"
                "Este proceso puede tardar 15-30 minutos. ¿Continuar?",
                icon="warning"):
            return

        self._working = True
        self.btn_create.configure(state="disabled")
        self.progress.pack(fill="x", padx=16, pady=(4,0))

        threading.Thread(target=self._work,
                         args=(disk, installer, create_bin, name_ver),
                         daemon=True).start()

    def _work(self, disk, installer, create_bin, name_ver):
        log  = lambda m, c=FG: self.after(0, self._log, m, c)
        stat = lambda m: self.after(0, self.lbl_status.configure,
                                    {"text": m, "fg": FG})

        try:
            log(f"══ Creando USB booteable: {name_ver} ══", BLUE)
            stat(f"Creando USB booteable de {name_ver}…")

            # Desmontar el disco
            log("\n[1/2] Desmontando disco…", YELLOW)
            _, err, code = run(["diskutil", "unmountDisk", disk])
            if code != 0:
                log(f"   ⚠ unmountDisk: {err.strip()}", YELLOW)

            # createinstallmedia requiere sudo
            log("\n[2/2] Ejecutando createinstallmedia (requiere contraseña)…", YELLOW)
            log(f"   Instalador : {installer}", FG2)
            log(f"   Disco      : {disk}", FG2)
            log("   Esto puede tardar 15-30 minutos…", FG2)

            cmd = (f"'{create_bin}' --volume '{disk}' "
                   f"--applicationpath '{installer}' --nointeraction")
            out, err, code = run_sudo(cmd)

            for line in (out + err).splitlines():
                if line.strip():
                    log(f"   {line}", FG2)

            if code == 0:
                log(f"\n✔ ¡USB booteable de {name_ver} creado correctamente!", GREEN)
                stat("¡Listo!")
                self.after(0, lambda: messagebox.showinfo("¡Listo!",
                    f"✔ USB booteable de {name_ver} creado.\n\n"
                    "Para arrancar en un Mac:\n"
                    "  1. Conecta el USB\n"
                    "  2. Enciende manteniendo ⌥ (Opción/Alt)\n"
                    "  3. Elige el USB en el menú de arranque"))
            else:
                raise RuntimeError(
                    f"createinstallmedia salió con código {code}.\n"
                    f"{(out+err).strip()[-300:]}")

        except Exception as e:
            log(f"\n✘ Error: {e}", RED)
            stat(f"Error: {str(e)[:80]}")
        finally:
            self._working = False
            self.after(0, self.btn_create.configure, {"state": "normal"})
            self.after(0, self.progress.pack_forget)

# ══════════════════════════════════════════════════════════════════════════════
# Tab: Limpieza rápida
# ══════════════════════════════════════════════════════════════════════════════
CACHE_TARGETS = [
    ("Caché del usuario (~/.cache)",     os.path.expanduser("~/.cache"),              True),
    ("Caché de aplicaciones",            os.path.expanduser("~/Library/Caches"),      True),
    ("Logs del sistema (~/Library)",     os.path.expanduser("~/Library/Logs"),        True),
    ("Trash (Papelera)",                 os.path.expanduser("~/.Trash"),              True),
    ("Descargas de software antiguas",   os.path.expanduser("~/Library/Application Support/MobileSync/Backup"), True),
    ("iOS Backups (iTunes/Finder)",      os.path.expanduser("~/Library/Application Support/MobileSync/Backup"), False),
]

class TabClean(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._vars = {}
        self._build()

    def _build(self):
        ttk.Label(self, text="Limpieza rápida",
                  font=("Helvetica Neue", 14, "bold")).pack(anchor="w", padx=16, pady=(14,2))
        ttk.Label(self,
                  text="Elimina caché, logs y archivos temporales del sistema.",
                  foreground=FG2).pack(anchor="w", padx=16, pady=(0,10))

        targets = [
            ("Caché de apps (~/Library/Caches)",
             os.path.expanduser("~/Library/Caches")),
            ("Logs de apps (~/Library/Logs)",
             os.path.expanduser("~/Library/Logs")),
            ("Archivos temporales (/tmp)",
             "/private/tmp"),
            ("Papelera (~/.Trash)",
             os.path.expanduser("~/.Trash")),
            ("Caché Xcode derivados",
             os.path.expanduser("~/Library/Developer/Xcode/DerivedData")),
            ("Simuladores iOS viejos",
             os.path.expanduser("~/Library/Developer/CoreSimulator/Caches")),
            ("Soporte de apps obsoletas",
             os.path.expanduser("~/Library/Application Support/.Trash")),
        ]

        list_frame = ttk.LabelFrame(self, text="  Selecciona qué limpiar  ", padding=10)
        list_frame.pack(fill="both", expand=True, padx=16, pady=(0,8))

        self._rows = []
        for name, path in targets:
            var = tk.BooleanVar(value=True)
            row = ttk.Frame(list_frame)
            row.pack(fill="x", pady=2)
            cb = ttk.Checkbutton(row, text=name, variable=var)
            cb.pack(side="left")
            exists = os.path.exists(path)
            if exists:
                try:
                    sz = self._get_size(path)
                    sz_txt = human_size(sz)
                except Exception:
                    sz_txt = "?"
            else:
                sz_txt = "no existe"
                var.set(False)
                cb.configure(state="disabled")
            ttk.Label(row, text=sz_txt, foreground=FG2,
                      font=("Helvetica Neue", 9)).pack(side="right")
            self._vars[path] = var

        # log
        log_frame = tk.Frame(self, bg=BG)
        log_frame.pack(fill="x", padx=16, pady=(0,4))
        self.log = tk.Text(log_frame, state="disabled", height=5,
                           bg=BG2, fg=FG, font=("Menlo", 9),
                           relief="flat", borderwidth=0, wrap="word")
        vsb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.log.pack(fill="x")

        ttk.Button(self, text="🗑  Limpiar seleccionados",
                   style="Danger.TButton",
                   command=self._clean).pack(pady=8)

    def _get_size(self, path):
        total = 0
        for root, dirs, files in os.walk(path):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except Exception:
                    pass
        return total

    def _log(self, msg, color=FG):
        self.log.configure(state="normal")
        tag = f"c{color}"
        self.log.insert("end", msg + "\n", tag)
        self.log.tag_configure(tag, foreground=color)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _clean(self):
        to_clean = [p for p, v in self._vars.items() if v.get() and os.path.exists(p)]
        if not to_clean:
            messagebox.showinfo("Nada", "Selecciona al menos un elemento.")
            return
        if not messagebox.askyesno("Confirmar",
            f"Se limpiarán {len(to_clean)} carpeta(s). ¿Continuar?",
            icon="warning"):
            return

        def worker():
            freed = 0
            for path in to_clean:
                try:
                    sz = self._get_size(path)
                    shutil.rmtree(path, ignore_errors=True)
                    os.makedirs(path, exist_ok=True)  # recrear vacía
                    freed += sz
                    self.after(0, self._log, f"✔ {path}  ({human_size(sz)})", GREEN)
                except Exception as e:
                    self.after(0, self._log, f"✘ {path}: {e}", RED)
            self.after(0, self._log,
                       f"\n✔ Limpieza completada. Liberados: {human_size(freed)}", GREEN)

        threading.Thread(target=worker, daemon=True).start()

# ══════════════════════════════════════════════════════════════════════════════
# Ventana principal
# ══════════════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("El Tío Corving — Mac Edition")
        self.geometry("900x680")
        self.configure(bg=BG)
        self.resizable(True, True)
        apply_styles(self)
        self._build()

    def _build(self):
        # ── Header ────────────────────────────────────────────────
        header = tk.Frame(self, bg="#3a0000", height=48)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="El Tío Corving",
                 bg="#3a0000", fg=RED,
                 font=("Helvetica Neue", 15, "bold")).pack(side="left", padx=16)
        tk.Label(header, text="Mac Edition",
                 bg="#3a0000", fg=FG2,
                 font=("Helvetica Neue", 10)).pack(side="left")

        # Info del sistema
        hostname, _, _ = run(["scutil", "--get", "ComputerName"])
        macos_ver = platform.mac_ver()[0]
        tk.Label(header,
                 text=f"🍎 {hostname.strip() or 'Mac'}  ·  macOS {macos_ver}",
                 bg="#3a0000", fg=FG2,
                 font=("Helvetica Neue", 9)).pack(side="right", padx=16)

        # ── Notebook ───────────────────────────────────────────────
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        tabs = [
            ("🖥  Renombrar",  TabRename),
            ("📂  Archivos",   TabLargeFiles),
            ("🧹  Limpieza",   TabClean),
            ("💾  Booteable",  TabBootable),
        ]
        for label, Cls in tabs:
            frame = Cls(nb)
            nb.add(frame, text=f"  {label}  ")


if __name__ == "__main__":
    if platform.system() != "Darwin":
        print("Este programa solo funciona en macOS.")
        sys.exit(1)
    app = App()
    app.mainloop()
