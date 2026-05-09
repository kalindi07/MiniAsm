import tkinter as tk
from tkinter import ttk, font
import re
import time


# ─── ASSEMBLER CORE ────────────────────────────────────────────────────────────

class MiniASMAssembler:
    def __init__(self):
        self.opcodes = {
            "MOV":   "01",
            "ADD":   "02",
            "SUB":   "03",
            "MUL":   "06",
            "DIV":   "07",
            "CMP":   "08",
            "JMP":   "04",
            "JEQ":   "09",
            "JNE":   "0A",
            "PRINT": "05",
            "HALT":  "FF",
        }
        self.symbol_table   = {}
        self.object_code    = []
        self.intermediate   = []
        self.errors         = []
        self.warnings       = []
        self.memory_counter = 100

    def pass1(self, lines):
        address = 0
        for line_no, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line or line.startswith(";"):
                continue
            line = line.split(";")[0].strip()
            if not line:
                continue

            if line.endswith(":"):
                label = line[:-1]
                if not re.match(r"^\w+$", label):
                    self.errors.append(f"Line {line_no}: Invalid label name '{label}'")
                elif label in self.symbol_table:
                    self.errors.append(f"Line {line_no}: Duplicate label '{label}'")
                else:
                    self.symbol_table[label] = address

            elif line.upper().startswith("DATA"):
                m = re.match(r"DATA\s*\(\s*(\w+)\s*,\s*(\d+)\s*\)", line, re.IGNORECASE)
                if m:
                    var, val = m.group(1), int(m.group(2))
                    if var in self.symbol_table:
                        self.errors.append(f"Line {line_no}: Duplicate variable '{var}'")
                    else:
                        self.symbol_table[var] = self.memory_counter
                        self.memory_counter += 1
                        if val > 9999:
                            self.warnings.append(f"Line {line_no}: Value {val} may exceed register size")
                else:
                    self.errors.append(f"Line {line_no}: Invalid DATA syntax — expected DATA(name, value)")
            else:
                address += 1

    def pass2(self, lines):
        for line_no, raw in enumerate(lines, start=1):
            line = raw.strip().split(";")[0].strip()
            if not line or line.endswith(":") or line.upper().startswith("DATA"):
                continue

            m = re.match(r"(\w+)\s*\((.*?)\)", line)
            if not m:
                self.errors.append(f"Line {line_no}: Invalid instruction syntax — expected INSTR(op1,op2,...)")
                continue

            instr    = m.group(1).upper()
            operands = [op.strip() for op in m.group(2).split(",") if op.strip()]

            if instr not in self.opcodes:
                self.errors.append(f"Line {line_no}: Unknown instruction '{instr}'")
                continue

            opcode       = self.opcodes[instr]
            machine_line = opcode
            resolved_ops = []

            for op in operands:
                if op in self.symbol_table:
                    resolved = f"{self.symbol_table[op]:04d}"
                    machine_line += f" {resolved}"
                    resolved_ops.append((op, resolved))
                elif re.match(r"^\d+$", op):
                    resolved = f"{int(op):04d}"
                    machine_line += f" {resolved}"
                    resolved_ops.append((op, resolved))
                else:
                    machine_line += f" {op}"
                    resolved_ops.append((op, op))
                    if not re.match(r"^[A-Z]$", op, re.IGNORECASE):
                        self.warnings.append(f"Line {line_no}: Operand '{op}' unresolved")

            original = f"{instr}({', '.join(operands)})"
            self.intermediate.append((line_no, original, resolved_ops, machine_line))
            self.object_code.append((opcode, instr, operands, machine_line))

    def assemble(self, source_code):
        self.symbol_table   = {}
        self.object_code    = []
        self.intermediate   = []
        self.errors         = []
        self.warnings       = []
        self.memory_counter = 100

        lines = source_code.splitlines()
        self.pass1(lines)
        self.pass2(lines)

        return {
            "symbols":      self.symbol_table,
            "object_code":  self.object_code,
            "intermediate": self.intermediate,
            "errors":       self.errors,
            "warnings":     self.warnings,
        }


# ─── SYNTAX HIGHLIGHTER ────────────────────────────────────────────────────────

KEYWORDS      = {"MOV","ADD","SUB","MUL","DIV","CMP","JMP","JEQ","JNE","PRINT","HALT","DATA"}
COLOR_KW      = "#00FFFF"
COLOR_LABEL   = "#FF00FF"
COLOR_NUM     = "#39FF14"
COLOR_COMMENT = "#888888"
COLOR_DATA    = "#FF8800"
COLOR_REG     = "#FFFF00"

def apply_syntax(text_widget):
    code = text_widget.get("1.0", tk.END)
    for tag in ("kw","lbl","num","cmt","dat","reg"):
        text_widget.tag_remove(tag, "1.0", tk.END)

    for i, line in enumerate(code.splitlines(), start=1):
        stripped  = line.strip()
        col_start = len(line) - len(line.lstrip())

        if ";" in line:
            ci = line.index(";")
            text_widget.tag_add("cmt", f"{i}.{ci}", f"{i}.end")

        if stripped.startswith(";"):
            continue

        if stripped.endswith(":"):
            text_widget.tag_add("lbl", f"{i}.{col_start}", f"{i}.{col_start+len(stripped)}")
            continue

        if stripped.upper().startswith("DATA"):
            text_widget.tag_add("dat", f"{i}.{col_start}", f"{i}.{col_start+4}")

        for kw in KEYWORDS:
            if stripped.upper().startswith(kw + "(") or stripped.upper().startswith(kw + " "):
                text_widget.tag_add("kw", f"{i}.{col_start}", f"{i}.{col_start+len(kw)}")

        for m in re.finditer(r"\b\d+\b", line):
            text_widget.tag_add("num", f"{i}.{m.start()}", f"{i}.{m.end()}")

        for m in re.finditer(r"\b([A-Z])\b", line):
            text_widget.tag_add("reg", f"{i}.{m.start()}", f"{i}.{m.end()}")


# ─── CONSTANTS ─────────────────────────────────────────────────────────────────

SAMPLE = """; MiniASM Sample Program
; Computes X + Y and prints the result

DATA(X, 42)
DATA(Y, 18)

START:
MOV(A, X)       ; load X into register A
ADD(A, Y)       ; A = A + Y
PRINT(A)        ; output result
HALT()"""

BG        = "#000000"
PANEL     = "#111111"
BORDER    = "#FF00FF"
ACCENT    = "#00FFFF"
GREEN     = "#39FF14"
RED       = "#FF3131"
YELLOW    = "#FFFF00"
FG        = "#FFFFFF"
FG_DIM    = "#AAAAAA"


# ─── MAIN GUI ──────────────────────────────────────────────────────────────────

class MiniASMGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("MiniASM Assembler")
        self.root.geometry("1180x740")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)

        self.assembler = MiniASMAssembler()
        self._after_id = None

        self._build_ui()
        self._insert_sample()
        self._highlight()

    def _build_ui(self):
        topbar = tk.Frame(self.root, bg="#1A001F", height=52, bd=0)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        tk.Label(topbar, text="MiniASM", font=("Segoe UI", 15, "bold"),
                 bg=PANEL, fg=ACCENT).pack(side="left", padx=20)
        tk.Label(topbar, text="Two-Pass Assembler  v2.0",
                 font=("Segoe UI", 10), bg=PANEL, fg=FG_DIM).pack(side="left")

        self.status_var = tk.StringVar(value="Ready")
        self.status_label = tk.Label(topbar, textvariable=self.status_var,
                                     font=("Segoe UI", 10), bg=PANEL, fg=FG_DIM)
        self.status_label.pack(side="right", padx=20)

        btnbar = tk.Frame(self.root, bg=BG, pady=8)
        btnbar.pack(fill="x", padx=16)

        self._btn(btnbar, "Assemble  [F5]", self.run_assembler, "#2A003F", "#00FFFF", border=BORDER).pack(side="left", padx=(0,8))
        self._btn(btnbar, "Clear Output", self.clear_output, "#2A003F", "#00FFFF", border=BORDER).pack(side="left", padx=(0,8))
        self._btn(btnbar, "Load Sample", self._insert_sample, "#2A003F", "#00FFFF", border=BORDER).pack(side="left")

        self.line_count_var = tk.StringVar(value="Lines: 0")
        tk.Label(btnbar, textvariable=self.line_count_var,
                 font=("Segoe UI", 10), bg=BG, fg=FG_DIM).pack(side="right")

        paned = tk.PanedWindow(self.root, orient="horizontal",
                               bg=BG, sashwidth=6, sashrelief="flat",
                               sashpad=2, bd=0)
        paned.pack(fill="both", expand=True, padx=16, pady=(0,16))

        left = tk.Frame(paned, bg=BG)
        paned.add(left, minsize=380, width=520)

        tk.Label(left, text="SOURCE CODE", font=("Segoe UI", 9, "bold"),
                 bg=BG, fg=FG_DIM).pack(anchor="w", pady=(0,4))

        editor_wrap = tk.Frame(left, bg=BORDER, bd=1)
        editor_wrap.pack(fill="both", expand=True)

        self.line_nums = tk.Text(editor_wrap, width=4, bg="#1A1A1A", fg="#00FFFF",
                                 font=FONT_MONO, state="disabled",
                                 relief="flat", bd=0, pady=6, padx=4)
        self.line_nums.pack(side="left", fill="y")

        tk.Frame(editor_wrap, width=1, bg=BORDER).pack(side="left", fill="y")

        self.source = tk.Text(editor_wrap, bg=PANEL, fg=FG, insertbackground=ACCENT,
                              font=FONT_MONO, relief="flat", bd=0,
                              pady=6, padx=10, undo=True, wrap="none",
                              selectbackground="#5E35B1")
        src_scroll = ttk.Scrollbar(editor_wrap, command=self.source.yview)
        self.source.configure(yscrollcommand=src_scroll.set)
        self.source.pack(side="left", fill="both", expand=True)
        src_scroll.pack(side="right", fill="y")

        self.source.tag_config("kw",  foreground=COLOR_KW)
        self.source.tag_config("lbl", foreground=COLOR_LABEL)
        self.source.tag_config("num", foreground=COLOR_NUM)
        self.source.tag_config("cmt", foreground=COLOR_COMMENT)
        self.source.tag_config("dat", foreground=COLOR_DATA)
        self.source.tag_config("reg", foreground=COLOR_REG)

        self.source.bind("<KeyRelease>", self._on_key)

        right = tk.Frame(paned, bg=BG)
        paned.add(right, minsize=300)

        tk.Label(right, text="ASSEMBLER OUTPUT", font=("Segoe UI", 9, "bold"),
                 bg=BG, fg=FG_DIM).pack(anchor="w", pady=(0,4))

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Vertical.TScrollbar",
            background="#FF00FF",
            troughcolor="#111111",
            bordercolor="#000000",
            arrowcolor="#00FFFF"
            )
        style.configure("Dark.TNotebook", background=BG, borderwidth=0)
        style.configure("Dark.TNotebook.Tab", background=PANEL, foreground=FG_DIM,
                        padding=[14, 6], font=("Segoe UI", 10))
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", "#000000")])

        nb = ttk.Notebook(right, style="Dark.TNotebook")
        nb.pack(fill="both", expand=True)

        self.inter_text = self._make_tab(nb, "Intermediate Code")
        self.obj_text   = self._make_tab(nb, "Machine Code")
        self.sym_text   = self._make_tab(nb, "Symbol Table")
        self.err_text   = self._make_tab(nb, "Errors / Warnings")

        bar = tk.Frame(self.root, bg="#1A001F", height=26)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)
        self.bottom_status = tk.Label(bar, text="", font=("Segoe UI", 9),
                                      bg=PANEL, fg=FG_DIM)
        self.bottom_status.pack(side="left", padx=12)

        self.root.bind("<F5>", lambda e: self.run_assembler())

    def _btn(self, parent, text, cmd, bg, fg, border=None):
        f = tk.Frame(parent, bg=border or bg, bd=1 if border else 0)
        b = tk.Button(f, text=text, command=cmd, bg=bg, fg=fg,
                      font=("Segoe UI", 10, "bold"), relief="flat",
                      padx=14, pady=5, cursor="hand2",
                      activebackground="#FF00FF", activeforeground="#fff")
        b.pack(padx=1, pady=1)
        return f

    def _make_tab(self, nb, title):
        frame = tk.Frame(nb, bg="#0A0A0A")
        nb.add(frame, text=f"  {title}  ")
        t = tk.Text(frame, bg="#050505", fg=FG, font=FONT_MONO, relief="flat",
                    bd=0, pady=8, padx=12, state="disabled",
                    selectbackground="#5E35B1")
        sc = ttk.Scrollbar(frame, command=t.yview)
        t.configure(yscrollcommand=sc.set)
        t.pack(side="left", fill="both", expand=True)
        sc.pack(side="right", fill="y")
        t.tag_config("head",    foreground=ACCENT,  font=("Segoe UI", 10, "bold"))
        t.tag_config("subhead", foreground=YELLOW,  font=("Segoe UI", 9, "bold"))
        t.tag_config("ok",      foreground=GREEN)
        t.tag_config("err",     foreground=RED)
        t.tag_config("warn",    foreground=YELLOW)
        t.tag_config("addr",    foreground=FG_DIM)
        t.tag_config("op",      foreground=COLOR_KW)
        t.tag_config("num",     foreground=COLOR_NUM)
        t.tag_config("sym",     foreground=COLOR_LABEL)
        t.tag_config("arrow",   foreground=COLOR_REG)
        t.tag_config("orig",    foreground=COLOR_DATA)
        return t

    def _insert_sample(self):
        self.source.delete("1.0", tk.END)
        self.source.insert("1.0", SAMPLE.strip())
        self._highlight()

    def _on_key(self, event=None):
        self._update_line_numbers()
        self._debounce_highlight()
        self._update_line_count()

    def _debounce_highlight(self):
        if self._after_id:
            self.root.after_cancel(self._after_id)
        self._after_id = self.root.after(150, self._highlight)

    def _highlight(self):
        apply_syntax(self.source)
        self._update_line_numbers()
        self._update_line_count()

    def _update_line_numbers(self):
        content   = self.source.get("1.0", tk.END)
        num_lines = content.count("\n")
        nums      = "\n".join(str(i) for i in range(1, num_lines + 1))
        self.line_nums.config(state="normal")
        self.line_nums.delete("1.0", tk.END)
        self.line_nums.insert("1.0", nums)
        self.line_nums.config(state="disabled")

    def _update_line_count(self):
        n = self.source.get("1.0", tk.END).count("\n")
        self.line_count_var.set(f"Lines: {n}")

    def run_assembler(self):
        t0      = time.perf_counter()
        source  = self.source.get("1.0", tk.END)
        result  = self.assembler.assemble(source)
        elapsed = (time.perf_counter() - t0) * 1000

        self._render_intermediate(result["intermediate"], result["symbols"])
        self._render_object_code(result["object_code"])
        self._render_symbol_table(result["symbols"])
        self._render_errors(result["errors"], result["warnings"])

        n_err   = len(result["errors"])
        n_warn  = len(result["warnings"])
        n_instr = len(result["object_code"])

        if n_err:
            status = f"  {n_err} error(s)  |  {n_warn} warning(s)"
            self.status_var.set(status)
            self.status_label.config(fg=RED)
            self.bottom_status.config(text=status, fg=RED)
        else:
            status = f"  {n_instr} instruction(s)  |  {n_warn} warning(s)  |  {elapsed:.1f} ms"
            self.status_var.set(status)
            self.status_label.config(fg=GREEN)
            self.bottom_status.config(text=status, fg=GREEN)

    def _write(self, widget, text, tag=None):
        widget.config(state="normal")
        if tag:
            widget.insert(tk.END, text, tag)
        else:
            widget.insert(tk.END, text)

    def _clear_widget(self, widget):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)

    def _render_intermediate(self, intermediate, symbols):
        w = self.inter_text
        self._clear_widget(w)

        self._write(w, " INTERMEDIATE CODE\n", "head")
        self._write(w, " Shows how each instruction is resolved before becoming machine code\n\n", "addr")

        self._write(w, " Symbol Resolutions:\n", "subhead")
        for sym, addr in sorted(symbols.items(), key=lambda x: x[1]):
            kind = "VAR" if addr >= 100 else "LABEL"
            self._write(w, f"   {sym}", "sym")
            self._write(w, "  ->  ", "arrow")
            self._write(w, f"address {addr}  ", "num")
            self._write(w, f"({kind})\n", "addr")

        self._write(w, "\n " + "-" * 60 + "\n\n", "addr")
        self._write(w, f" {'LINE':<6} {'ORIGINAL':<22} {'OPERAND RESOLUTION':<30} MACHINE CODE\n", "head")
        self._write(w, " " + "-" * 60 + "\n", "addr")

        if not intermediate:
            self._write(w, "\n  (no instructions)\n", "addr")
        else:
            for (line_no, original, resolved_ops, machine) in intermediate:
                self._write(w, f"  L{line_no:<5}", "addr")
                self._write(w, f" {original:<22}", "orig")
                resolution_parts = []
                for orig_op, res_op in resolved_ops:
                    if orig_op != res_op:
                        resolution_parts.append(f"{orig_op}->{res_op}")
                    else:
                        resolution_parts.append(orig_op)
                resolution_str = ", ".join(resolution_parts)
                self._write(w, f" {resolution_str:<30}", "arrow")
                self._write(w, f" {machine}\n", "num")

        w.config(state="disabled")

    def _render_object_code(self, code):
        w = self.obj_text
        self._clear_widget(w)

        self._write(w, " FINAL MACHINE CODE\n", "head")
        self._write(w, " Hex opcodes with resolved memory addresses\n\n", "addr")
        self._write(w, f" {'ADDR':<6} {'OPCODE':<10} {'MNEMONIC':<12} OPERANDS\n", "head")
        self._write(w, " " + "-" * 50 + "\n", "addr")

        if not code:
            self._write(w, "\n  (no instructions)\n", "addr")
        else:
            for i, (opcode, instr, operands, machine) in enumerate(code):
                self._write(w, f"  {i:04d}  ", "addr")
                self._write(w, f"  0x{opcode}      ", "num")
                self._write(w, f"{instr:<12}", "op")
                self._write(w, "  " + ", ".join(operands) + "\n")

        self._write(w, "\n " + "-" * 50 + "\n", "addr")
        self._write(w, " Raw machine code output:\n", "subhead")
        for _, _, _, machine in code:
            self._write(w, f"  {machine}\n", "num")

        w.config(state="disabled")

    def _render_symbol_table(self, symbols):
        w = self.sym_text
        self._clear_widget(w)

        self._write(w, " SYMBOL TABLE\n", "head")
        self._write(w, " Built during Pass 1 — maps every name to a memory address\n\n", "addr")
        self._write(w, f" {'SYMBOL':<18} {'ADDRESS':<10} TYPE\n", "head")
        self._write(w, " " + "-" * 38 + "\n", "addr")

        if not symbols:
            self._write(w, "\n  (empty)\n", "addr")
        else:
            labels    = {k: v for k, v in symbols.items() if v < 100}
            variables = {k: v for k, v in symbols.items() if v >= 100}

            if labels:
                self._write(w, "\n  -- LABELS --\n", "subhead")
                for sym, addr in sorted(labels.items(), key=lambda x: x[1]):
                    self._write(w, f"  {sym:<18}", "sym")
                    self._write(w, f"{addr:<10}", "num")
                    self._write(w, "LABEL\n", "addr")

            if variables:
                self._write(w, "\n  -- VARIABLES --\n", "subhead")
                for sym, addr in sorted(variables.items(), key=lambda x: x[1]):
                    self._write(w, f"  {sym:<18}", "sym")
                    self._write(w, f"{addr:<10}", "num")
                    self._write(w, "VAR\n", "addr")

        w.config(state="disabled")

    def _render_errors(self, errors, warnings):
        w = self.err_text
        self._clear_widget(w)
        if not errors and not warnings:
            self._write(w, "\n  Assembly successful - no issues found.\n", "ok")
        else:
            if errors:
                self._write(w, f"  ERRORS ({len(errors)})\n", "head")
                self._write(w, "  " + "-" * 42 + "\n", "addr")
                for e in errors:
                    self._write(w, f"  [ERR]  {e}\n", "err")
                self._write(w, "\n")
            if warnings:
                self._write(w, f"  WARNINGS ({len(warnings)})\n", "head")
                self._write(w, "  " + "-" * 42 + "\n", "addr")
                for wn in warnings:
                    self._write(w, f"  [WARN] {wn}\n", "warn")
        w.config(state="disabled")

    def clear_output(self):
        for w in (self.inter_text, self.obj_text, self.sym_text, self.err_text):
            self._clear_widget(w)
            w.config(state="disabled")
        self.status_var.set("Ready")
        self.status_label.config(fg=FG_DIM)
        self.bottom_status.config(text="", fg=FG_DIM)


# ─── ENTRY ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    root = tk.Tk()
    if "Cascadia Code" in font.families():
        FONT_MONO = ("Cascadia Code", 11)
    elif "Consolas" in font.families():
        FONT_MONO = ("Consolas", 11)
    app = MiniASMGUI(root)
    root.mainloop()