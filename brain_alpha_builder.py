"""
WorldQuant BRAIN Alpha Builder
Educational research assistant. It does NOT connect to or submit to WorldQuant BRAIN.
Python 3.10+; standard library only.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3, csv, random, re, datetime, os, sys

# In a PyInstaller EXE, __file__ points to a temporary folder, so use the EXE location.
APP_DIR = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "brain_alpha_builder.db")

DEFAULT_FIELDS = [
    "returns", "close", "open", "high", "low", "volume", "vwap",
    "adv20", "cap", "sharesout", "eps", "sales", "assets", "debt",
    "cash", "grossmargin", "operating_income"
]
# These are illustrative Fast Expression patterns. Confirm fields/operators in your
# own BRAIN data catalog and Learn documentation before running them.
TEMPLATES = [
    ("Short-term reversal", "rank(-ts_delta(close, 5))"),
    ("Momentum", "rank(ts_delta(close, 20))"),
    ("Volume surprise", "rank(volume / (adv20 + 1))"),
    ("Price vs VWAP", "rank((close - vwap) / (vwap + 0.0001))"),
    ("Intraday range", "rank((high - low) / (close + 0.0001))"),
    ("Return volatility", "rank(-ts_std_dev(returns, 20))"),
    ("Return momentum", "rank(ts_mean(returns, 10))"),
    ("Volume trend", "rank(ts_delta(volume, 5) / (adv20 + 1))"),
    ("Price trend consistency", "rank(ts_mean(returns, 20) / (ts_std_dev(returns, 20) + 0.0001))"),
    ("Fundamental value proxy", "rank((sales - debt) / (cap + 0.0001))"),
    ("Profitability proxy", "rank(grossmargin)"),
    ("Cash vs assets", "rank(cash / (assets + 0.0001))"),
    ("Earnings vs price", "rank(eps / (close + 0.0001))"),
    ("Low leverage", "rank(-debt / (assets + 0.0001))"),
    ("Price-volume relationship", "rank(ts_corr(returns, volume, 20))"),
    ("Mean reversion z-score", "rank(-(close - ts_mean(close, 20)) / (ts_std_dev(close, 20) + 0.0001))"),
    ("High-low range contraction", "rank(-ts_mean((high - low) / (close + 0.0001), 10))"),
    ("Volume stability", "rank(-ts_std_dev(volume, 20) / (adv20 + 1))"),
    ("Operating income yield", "rank(operating_income / (cap + 0.0001))"),
    ("Asset efficiency", "rank(sales / (assets + 0.0001))"),
]

METRIC_DEFAULTS = {
    "Sharpe Delay 0": 2.0,
    "Fitness Delay 0": 1.3,
    "Sharpe Delay 1": 1.25,
    "Fitness Delay 1": 1.0,
    "Turnover min (%)": 1.0,
    "Turnover max (%)": 70.0,
    "Max abs weight (%)": 10.0,
    "Self-correlation max": 0.70,
}

def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created TEXT, name TEXT, expression TEXT, delay INTEGER,
        status TEXT, sharpe REAL, fitness REAL, turnover REAL,
        max_weight REAL, self_corr REAL, sub_sharpe REAL, notes TEXT
    )""")
    con.commit()
    con.close()

def basic_expression_check(expr, fields):
    errors = []
    if not expr.strip():
        errors.append("Expression is empty.")
    if not re.fullmatch(r"[A-Za-z0-9_.,+\-*/()\s]+", expr):
        errors.append("Expression contains unsupported characters.")
    if expr.count("(") != expr.count(")"):
        errors.append("Parentheses are unbalanced.")
    if re.search(r",\s*\)", expr) or re.search(r"\(\s*,", expr):
        errors.append("Possible missing function argument.")
    known_ops = {
        "rank", "ts_delta", "ts_rank", "ts_mean", "ts_std_dev", "ts_corr",
        "group_neutralize", "winsorize", "zscore", "abs", "sign", "log",
        "sqrt", "min", "max", "power", "scale", "normalize"
    }
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr)
    for token in tokens:
        if token not in known_ops and token not in fields:
            errors.append(f"Unknown field/operator '{token}'. Check it in your BRAIN data catalog.")
    if not re.search(r"\b(rank|zscore|scale|normalize|ts_rank)\s*\(", expr):
        errors.append("Expression has no obvious cross-sectional normalization/ranking operator.")
    return errors

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("WorldQuant BRAIN Alpha Builder")
        self.geometry("1180x790")
        self.minsize(980, 650)
        self.fields = DEFAULT_FIELDS[:]
        self.current_id = None
        init_db()
        self.build_ui()
        self.refresh_table()

    def build_ui(self):
        style = ttk.Style(self)
        try: style.theme_use("clam")
        except tk.TclError: pass
        header = ttk.Frame(self, padding=12)
        header.pack(fill="x")
        ttk.Label(header, text="BRAIN ALPHA BUILDER", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(header, text="Generate • Check • Simulate in BRAIN • Record metrics • Qualify",
                  font=("Segoe UI", 10)).pack(anchor="w")
        note = ttk.Label(self, text="Important: This is an independent research helper, not an official WorldQuant product. It does not access your account, run BRAIN simulations, or submit Alphas.",
                         foreground="#9b3d16", wraplength=1120)
        note.pack(anchor="w", padx=14, pady=(0,8))

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=8)
        self.gen_tab = ttk.Frame(self.tabs, padding=10)
        self.review_tab = ttk.Frame(self.tabs, padding=10)
        self.settings_tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(self.gen_tab, text="1. Generate candidates")
        self.tabs.add(self.review_tab, text="2. Review & qualify")
        self.tabs.add(self.settings_tab, text="3. Settings & help")
        self.build_generate()
        self.build_review()
        self.build_settings()

    def build_generate(self):
        top = ttk.Frame(self.gen_tab); top.pack(fill="x", pady=4)
        ttk.Label(top, text="Generate candidates for:").pack(side="left")
        self.delay_var = tk.StringVar(value="Both (0 and 1)")
        ttk.Combobox(top, textvariable=self.delay_var, values=["Both (0 and 1)", "Delay 0 only", "Delay 1 only"],
                     state="readonly", width=20).pack(side="left", padx=8)
        ttk.Label(top, text="Candidate target per delay:").pack(side="left", padx=(18,4))
        self.target_var = tk.IntVar(value=3)
        ttk.Spinbox(top, from_=1, to=20, textvariable=self.target_var, width=5).pack(side="left")
        ttk.Button(top, text="Generate until target passes", command=self.generate).pack(side="left", padx=12)

        ttk.Label(self.gen_tab, text="Expression candidates (structural checks only)", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12,4))
        self.gen_output = tk.Text(self.gen_tab, height=23, wrap="word", font=("Consolas", 10))
        self.gen_output.pack(fill="both", expand=True)
        self.gen_output.insert("end", "Choose delay and click Generate. The app will try varied expressions until the requested number pass its local structural checks, or it reaches the search limit.\n\n")
        ttk.Label(self.gen_tab, text="After generation, run each expression in BRAIN's own Simulator. Enter the actual returned metrics in the Review tab.",
                  foreground="#555").pack(anchor="w", pady=8)

    def build_review(self):
        pane = ttk.Panedwindow(self.review_tab, orient="horizontal"); pane.pack(fill="both", expand=True)
        left = ttk.Frame(pane, padding=4); right = ttk.Frame(pane, padding=8)
        pane.add(left, weight=3); pane.add(right, weight=2)
        cols = ("id","delay","name","status","sharpe","fitness","turnover")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", height=22)
        widths = {"id":45,"delay":55,"name":180,"status":120,"sharpe":70,"fitness":70,"turnover":80}
        for c in cols:
            self.tree.heading(c, text=c.upper()); self.tree.column(c, width=widths[c], anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.load_selected)
        btns = ttk.Frame(left); btns.pack(fill="x", pady=6)
        ttk.Button(btns, text="Refresh", command=self.refresh_table).pack(side="left")
        ttk.Button(btns, text="Export CSV", command=self.export_csv).pack(side="left", padx=5)
        ttk.Button(btns, text="Delete selected", command=self.delete_selected).pack(side="left")
        ttk.Label(right, text="Candidate details / actual BRAIN results", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.detail_name = tk.StringVar()
        self.detail_delay = tk.StringVar()
        self.detail_status = tk.StringVar(value="Generated")
        ttk.Label(right, text="Name").pack(anchor="w", pady=(8,0))
        ttk.Entry(right, textvariable=self.detail_name).pack(fill="x")
        ttk.Label(right, text="Delay").pack(anchor="w", pady=(8,0))
        ttk.Entry(right, textvariable=self.detail_delay, state="readonly").pack(fill="x")
        ttk.Label(right, text="Expression").pack(anchor="w", pady=(8,0))
        self.detail_expr = tk.Text(right, height=5, wrap="word", font=("Consolas", 9))
        self.detail_expr.pack(fill="x")
        self.metric_vars = {}
        for key in ["Sharpe","Fitness","Turnover (%)","Max abs weight (%)","Self-correlation","Sub-universe Sharpe"]:
            ttk.Label(right, text=key).pack(anchor="w", pady=(5,0))
            var = tk.StringVar()
            ttk.Entry(right, textvariable=var).pack(fill="x")
            self.metric_vars[key] = var
        ttk.Label(right, text="Notes").pack(anchor="w", pady=(5,0))
        self.notes = tk.Text(right, height=4, wrap="word")
        self.notes.pack(fill="x")
        ttk.Label(right, text="Qualification status").pack(anchor="w", pady=(6,0))
        ttk.Label(right, textvariable=self.detail_status, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Button(right, text="Save metrics & evaluate", command=self.save_metrics).pack(fill="x", pady=10)

    def build_settings(self):
        ttk.Label(self.settings_tab, text="1. Data fields", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(self.settings_tab, text="Edit this list to match fields actually available in your BRAIN dataset. One field per line.").pack(anchor="w", pady=3)
        self.fields_box = tk.Text(self.settings_tab, height=8, wrap="word", font=("Consolas", 10))
        self.fields_box.pack(fill="x")
        self.fields_box.insert("1.0", "\n".join(self.fields))
        ttk.Label(self.settings_tab, text="2. Preliminary metric thresholds", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(14,4))
        ttk.Label(self.settings_tab, text="These are commonly cited reference thresholds, not a guarantee or an official fixed specification. Verify current checks inside BRAIN.").pack(anchor="w")
        self.threshold_vars = {}
        grid = ttk.Frame(self.settings_tab); grid.pack(anchor="w", pady=6)
        for i,(k,v) in enumerate(METRIC_DEFAULTS.items()):
            ttk.Label(grid, text=k).grid(row=i//2, column=(i%2)*2, sticky="w", padx=4, pady=4)
            var = tk.StringVar(value=str(v)); self.threshold_vars[k]=var
            ttk.Entry(grid, textvariable=var, width=9).grid(row=i//2, column=(i%2)*2+1, padx=4)
        ttk.Button(self.settings_tab, text="Save settings", command=self.save_settings).pack(anchor="w", pady=8)
        help_text = (
            "WORKFLOW\n"
            "1) Open WorldQuant BRAIN and use its current Learn/data catalog to confirm field names and operator syntax.\n"
            "2) In this app, edit fields above so they match your selected dataset/universe.\n"
            "3) Generate candidates. Local checks only catch obvious issues; they cannot prove an expression is valid in BRAIN.\n"
            "4) Copy an expression into BRAIN, select the intended instrument type, region, universe, neutralization, decay, truncation and delay.\n"
            "5) Run the official simulation. Copy actual Sharpe, Fitness, Turnover, max weight, self-correlation and sub-universe results here.\n"
            "6) Save & evaluate. Only candidates marked 'PRELIMINARY PASS' meet the thresholds entered here.\n"
            "7) Review BRAIN's own Check/Submit page and submit manually if it passes.\n\n"
            "LIMITATIONS\n"
            "• No WorldQuant API/account connection or automated submission.\n"
            "• No invented performance numbers. Metrics must come from the official BRAIN simulation.\n"
            "• Generated templates are starting hypotheses. Some fields/operators may not exist in your dataset or current language version.\n"
            "• A local structural pass is not a BRAIN syntax validation or submission acceptance."
        )
        ttk.Label(self.settings_tab, text=help_text, justify="left", wraplength=1050).pack(anchor="w", pady=10)

    def save_settings(self):
        self.fields = [x.strip() for x in self.fields_box.get("1.0","end").splitlines() if x.strip()]
        messagebox.showinfo("Settings saved", f"Loaded {len(self.fields)} field names for local checks.")

    def generate(self):
        self.save_settings()
        try: target = max(1, min(20, int(self.target_var.get())))
        except Exception: target = 3
        choice = self.delay_var.get()
        delays = [0,1] if choice.startswith("Both") else ([0] if "0" in choice else [1])
        self.gen_output.delete("1.0","end")
        total = 0; accepted = 0
        for delay in delays:
            passed = 0; tries = 0
            items = TEMPLATES[:]
            random.shuffle(items)
            # Generate expression variants from a finite pool; do not fabricate metrics.
            while passed < target and tries < 300:
                tries += 1
                name, expr = items[(tries-1) % len(items)]
                # Add a small variation to diversify candidates.
                if tries > len(items):
                    expr = f"rank(ts_mean({self.fields[0]}, {random.choice([5,10,20,40])}))" if self.fields else expr
                    name = name + " variation"
                errs = basic_expression_check(expr, self.fields)
                if not errs:
                    con = sqlite3.connect(DB_PATH)
                    cur = con.execute("INSERT INTO candidates(created,name,expression,delay,status,notes) VALUES(?,?,?,?,?,?)",
                        (datetime.datetime.now().isoformat(timespec="seconds"), name, expr, delay, "Needs BRAIN simulation", "Local structural check passed; official simulation pending."))
                    cid = cur.lastrowid; con.commit(); con.close()
                    passed += 1; accepted += 1; total += 1
                    self.gen_output.insert("end", f"[LOCAL CHECK PASS] ID {cid} | Delay {delay} | {name}\n{expr}\n\n")
                # avoid endless duplicate loops
                if tries >= len(items) and passed >= len(items): break
            self.gen_output.insert("end", f"Delay {delay}: {passed}/{target} structurally checked candidates generated (attempts: {tries}).\n\n")
        self.gen_output.insert("end", f"Total generated: {total}. These are NOT performance-qualified until you run BRAIN simulations and enter the real results.\n")
        self.refresh_table()
        self.tabs.select(self.review_tab)

    def refresh_table(self):
        if not hasattr(self, "tree"): return
        for x in self.tree.get_children(): self.tree.delete(x)
        con = sqlite3.connect(DB_PATH)
        rows = con.execute("SELECT id,delay,name,status,sharpe,fitness,turnover FROM candidates ORDER BY id DESC").fetchall()
        con.close()
        for r in rows: self.tree.insert("", "end", iid=str(r[0]), values=tuple("" if v is None else v for v in r))

    def load_selected(self, event=None):
        sel = self.tree.selection()
        if not sel: return
        cid = int(sel[0]); con = sqlite3.connect(DB_PATH)
        row = con.execute("SELECT id,name,expression,delay,status,sharpe,fitness,turnover,max_weight,self_corr,sub_sharpe,notes FROM candidates WHERE id=?", (cid,)).fetchone()
        con.close()
        if not row: return
        self.current_id = cid
        self.detail_name.set(row[1]); self.detail_delay.set(str(row[3])); self.detail_status.set(row[4])
        self.detail_expr.delete("1.0","end"); self.detail_expr.insert("1.0",row[2] or "")
        vals = [row[5],row[6],row[7],row[8],row[9],row[10]]
        for (k,var),v in zip(self.metric_vars.items(), vals): var.set("" if v is None else str(v))
        self.notes.delete("1.0","end"); self.notes.insert("1.0",row[11] or "")

    def save_metrics(self):
        if not self.current_id:
            messagebox.showwarning("Select candidate","Select a candidate first."); return
        def num(key):
            s=self.metric_vars[key].get().strip()
            return None if not s else float(s)
        try:
            sharpe=num("Sharpe"); fitness=num("Fitness"); turnover=num("Turnover (%)")
            weight=num("Max abs weight (%)"); corr=num("Self-correlation"); sub=num("Sub-universe Sharpe")
            th={k:float(v.get()) for k,v in self.threshold_vars.items()}
            con=sqlite3.connect(DB_PATH)
            delay_row=con.execute("SELECT delay FROM candidates WHERE id=?", (self.current_id,)).fetchone()
            con.close()
            delay=int(delay_row[0]) if delay_row else 0
            sharpe_min=th["Sharpe Delay 0"] if delay == 0 else th["Sharpe Delay 1"]
            fitness_min=th["Fitness Delay 0"] if delay == 0 else th["Fitness Delay 1"]
        except ValueError:
            messagebox.showerror("Invalid metric","Enter numbers only. Leave unavailable metrics blank."); return
        # Do not mark pass unless every required metric is supplied.
        required=[sharpe,fitness,turnover,weight,corr,sub]
        if any(v is None for v in required):
            status="Incomplete metrics"
            reasons=["Enter all six metrics from the BRAIN simulation, including sub-universe Sharpe."]
        else:
            reasons=[]
            if sharpe <= sharpe_min: reasons.append(f"Sharpe must be > {sharpe_min} for Delay {delay}")
            if fitness <= fitness_min: reasons.append(f"Fitness must be > {fitness_min} for Delay {delay}")
            if not (turnover > th["Turnover min (%)"] and turnover < th["Turnover max (%)"]): reasons.append("Turnover outside configured range")
            if weight >= th["Max abs weight (%)"]: reasons.append(f"Maximum absolute weight must be < {th['Max abs weight (%)']}%")
            if abs(corr) >= th["Self-correlation max"]: reasons.append(f"Absolute self-correlation must be < {th['Self-correlation max']}")
            if sub <= 0: reasons.append("Sub-universe Sharpe must be positive (verify exact BRAIN requirement)")
            status="PRELIMINARY PASS" if not reasons else "Does not pass local thresholds"
        note=self.notes.get("1.0","end").strip()
        if reasons: note=(note+"\n" if note else "")+"Evaluation: "+"; ".join(reasons)
        con=sqlite3.connect(DB_PATH)
        con.execute("""UPDATE candidates SET name=?,status=?,sharpe=?,fitness=?,turnover=?,max_weight=?,self_corr=?,sub_sharpe=?,notes=? WHERE id=?""",
            (self.detail_name.get(),status,sharpe,fitness,turnover,weight,corr,sub,note,self.current_id))
        con.commit(); con.close()
        self.detail_status.set(status); self.refresh_table()
        messagebox.showinfo("Evaluation", status+"\n"+"\n".join(reasons if reasons else ["All configured local thresholds passed. Check the official BRAIN submission page."]))

    def delete_selected(self):
        sel=self.tree.selection()
        if not sel: return
        if not messagebox.askyesno("Delete","Delete selected candidate?"): return
        con=sqlite3.connect(DB_PATH); con.execute("DELETE FROM candidates WHERE id=?", (int(sel[0]),)); con.commit(); con.close()
        self.current_id=None; self.refresh_table()

    def export_csv(self):
        path=filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv")], initialfile="brain_alpha_candidates.csv")
        if not path: return
        con=sqlite3.connect(DB_PATH)
        rows=con.execute("SELECT id,created,name,expression,delay,status,sharpe,fitness,turnover,max_weight,self_corr,sub_sharpe,notes FROM candidates ORDER BY id").fetchall()
        con.close()
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f); w.writerow(["ID","Created","Name","Expression","Delay","Status","Sharpe","Fitness","Turnover","Max weight","Self correlation","Sub-universe Sharpe","Notes"]); w.writerows(rows)
        messagebox.showinfo("Export complete",f"Saved {len(rows)} records.")

if __name__ == "__main__":
    App().mainloop()
