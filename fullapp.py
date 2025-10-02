import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from matplotlib.widgets import SpanSelector

matplotlib.use("TkAgg")


class FuncEditorApp:
    def __init__(self, root):
        self.root = root
        root.title("Function Plot Editor")
        self.build_ui()

        self.x = None
        self.ys = []
        self.lines = []
        self.spans = []
        self.selected_slice = []
        self.current_subplot_index = None

    def build_ui(self):
        frm = ttk.Frame(self.root, padding=8)
        frm.grid(sticky="nsew")

        # Make 2 columns in root frame
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        frm.columnconfigure(0, weight=0)  # Inputs column fixed width
        frm.columnconfigure(1, weight=1)  # Plot column expands
        frm.rowconfigure(0, weight=1)     # Entire height

        # Inputs frame in column 0
        ctrl = ttk.LabelFrame(frm, text="Inputs", padding=6)
        ctrl.grid(row=0, column=0, sticky="nw")

        ttk.Label(ctrl, text="Functions f(x) = (one per line)").grid(row=0, column=0, sticky="w")
        self.func_text = tk.Text(ctrl, width=40, height=6)
        self.func_text.insert("1.0", "np.sin(x)\nnp.cos(x)\nnp.cos(x) + 5*x - x")
        self.func_text.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(0,5))

        ttk.Label(ctrl, text="x min").grid(row=2, column=0, sticky="e")
        self.xmin = ttk.Entry(ctrl, width=8)
        self.xmin.insert(0, "-10")
        self.xmin.grid(row=2, column=1, sticky="w")

        ttk.Label(ctrl, text="x max").grid(row=2, column=2, sticky="e")
        self.xmax = ttk.Entry(ctrl, width=8)
        self.xmax.insert(0, "10")
        self.xmax.grid(row=2, column=3, sticky="w")

        ttk.Label(ctrl, text="x step").grid(row=3, column=0, sticky="e")
        self.xstep = ttk.Entry(ctrl, width=8)
        self.xstep.insert(0, "0.01")
        self.xstep.grid(row=3, column=1, sticky="w")

        ttk.Label(ctrl, text="y lower").grid(row=3, column=2, sticky="e")
        self.ylow = ttk.Entry(ctrl, width=8)
        self.ylow.insert(0, "-2")
        self.ylow.grid(row=3, column=3, sticky="w")

        ttk.Label(ctrl, text="y upper").grid(row=4, column=0, sticky="e")
        self.yhigh = ttk.Entry(ctrl, width=8)
        self.yhigh.insert(0, "2")
        self.yhigh.grid(row=4, column=1, sticky="w")

        plot_btn = ttk.Button(ctrl, text="Plot", command=self.plot_functions)
        plot_btn.grid(row=4, column=2, columnspan=2, sticky="ew", pady=5)

        # Scrollable plot area in column 1
        fig_scroll_frame = ttk.Frame(frm)
        fig_scroll_frame.grid(row=0, column=1, sticky="nsew", padx=(10,0))
        frm.rowconfigure(0, weight=1)
        fig_scroll_frame.columnconfigure(0, weight=1)
        fig_scroll_frame.rowconfigure(0, weight=1)

        # Create canvas and scrollbar for plots
        self.canvas_container = tk.Canvas(fig_scroll_frame)
        self.canvas_container.grid(row=0, column=0, sticky='nsew')

        vscroll = ttk.Scrollbar(fig_scroll_frame, orient=tk.VERTICAL, command=self.canvas_container.yview)
        vscroll.grid(row=0, column=1, sticky='ns')

        self.canvas_container.configure(yscrollcommand=vscroll.set)

        self.inner_frame = ttk.Frame(self.canvas_container)
        self.canvas_container.create_window((0, 0), window=self.inner_frame, anchor='nw')

        self.inner_frame.bind("<Configure>", self.on_frame_configure)

        # Matplotlib figure inside inner_frame
        self.fig = Figure(figsize=(9, 9))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.inner_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill='both', expand=True)

        # Toolbar below plot area
        toolbar_frame = ttk.Frame(fig_scroll_frame)
        toolbar_frame.grid(row=1, column=0, columnspan=2, sticky="ew")

        toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        toolbar.update()
        toolbar.pack(side=tk.BOTTOM, fill=tk.X)

        # Bind keyboard
        self.root.bind("<Up>", self.on_key_up)
        self.root.bind("<Down>", self.on_key_down)

    def on_frame_configure(self, event):
        # Update scroll region to encompass inner frame
        self.canvas_container.configure(scrollregion=self.canvas_container.bbox("all"))

    def safe_eval_func(self, expr, x):
        allowed = {"np": np, "x": x, "sin": np.sin, "cos": np.cos, "tan": np.tan,
                   "exp": np.exp, "log": np.log, "sqrt": np.sqrt, "pi": np.pi,
                   "abs": np.abs, "arctan": np.arctan, "arcsin": np.arcsin,
                   "arccos": np.arccos, "sinh": np.sinh, "cosh": np.cosh,
                   "tanh": np.tanh, "floor": np.floor, "ceil": np.ceil}
        return eval(expr, {"__builtins__": {}}, allowed)

    def plot_functions(self):
        exprs = self.func_text.get("1.0", "end").strip().split("\n")
        exprs = [e.strip() for e in exprs if e.strip()]
        if not exprs:
            messagebox.showerror("Input error", "Please enter at least one function.")
            return

        try:
            xmin = float(self.xmin.get())
            xmax = float(self.xmax.get())
            step = float(self.xstep.get())
            ylow = float(self.ylow.get())
            yhigh = float(self.yhigh.get())
        except ValueError:
            messagebox.showerror("Input error", "Numeric fields must be valid numbers.")
            return

        if step <= 0 or xmax <= xmin:
            messagebox.showerror("Input error", "Ensure x max > x min and step > 0.")
            return

        self.x = np.arange(xmin, xmax + step, step)
        self.ys = []
        self.lines = []
        self.spans = []
        self.selected_slice = [None] * len(exprs)
        self.current_subplot_index = None

        # Clear figure, create subplots stacked vertically
        self.fig.clf()

        n = len(exprs)
        self.axes = [self.fig.add_subplot(n, 1, i + 1) for i in range(n)]

        for ax in self.axes:
            ax.set_xlim(xmin, xmax)
            ax.set_ylim(ylow, yhigh)
            ax.set_xlabel("x")
            ax.set_ylabel("f(x)")

        for i, (ax, expr) in enumerate(zip(self.axes, exprs)):
            try:
                temp = self.safe_eval_func(expr, self.x)
                # Convert scalar to full array matching x shape:
                if np.isscalar(temp):
                    y = np.full_like(self.x, fill_value=temp, dtype=float)
                else:
                    y = np.array(temp, dtype=float)
            except Exception as e:
                messagebox.showerror("Function error", f"Function {i + 1} could not be evaluated:\n{e}")
                return
            self.ys.append(y)
            line, = ax.plot(self.x, y, lw=1.5, picker=5)
            ax.set_title(f"f{i + 1}(x) = {expr}")
            self.lines.append(line)

            # Create SpanSelector per subplot
            def make_onselect(idx):
                def on_select(xmin, xmax):
                    self.current_subplot_index = idx
                    self.handle_span_select(idx, xmin, xmax)
                return on_select

            if i < len(self.spans):
                self.spans[i].disconnect_events()
            span = SpanSelector(ax, make_onselect(i), "horizontal",
                                useblit=True, props=dict(alpha=0.3, facecolor="orange"))
            self.spans.append(span)

        self.fig.tight_layout()
        self.canvas.draw_idle()

    def handle_span_select(self, func_idx, xmin, xmax):
        if self.x is None or func_idx is None:
            return
        i0 = np.searchsorted(self.x, xmin, side="left")
        i1 = np.searchsorted(self.x, xmax, side="right")
        i0 = max(0, i0)
        i1 = min(len(self.x) - 1, i1)
        if i1 <= i0:
            self.selected_slice[func_idx] = None
            self.redraw_with_selection()
            return
        self.selected_slice[func_idx] = (i0, i1)
        self.redraw_with_selection()

    def redraw_with_selection(self):
        if not self.lines:
            return
        for ax, y, line, idx in zip(self.axes, self.ys, self.lines, range(len(self.ys))):
            for line in ax.lines[:]:
                line.remove()
            ax.plot(self.x, y, lw=1.5, color="tab:blue")
            if self.selected_slice[idx] is not None:
                i0, i1 = self.selected_slice[idx]
                ax.plot(self.x[i0:i1], y[i0:i1], lw=3, color="red")

        self.canvas.draw_idle()

    def modify_selected(self, delta):
        idx = self.current_subplot_index
        if idx is None or not self.selected_slice or self.selected_slice[idx] is None:
            return
        i0, i1 = self.selected_slice[idx]
        self.ys[idx][i0:i1] += delta
        self.redraw_with_selection()

    def on_key_up(self, event):
        if not self.ys or self.current_subplot_index is None:   
            return
        ax = self.axes[self.current_subplot_index]
        yrange = ax.get_ylim()
        delta = (yrange[1] - yrange[0]) * 0.02
        self.modify_selected(delta)

    def on_key_down(self, event):
        if not self.ys or self.current_subplot_index is None:
            return
        ax = self.axes[self.current_subplot_index]
        yrange = ax.get_ylim()
        delta = -(yrange[1] - yrange[0]) * 0.02
        self.modify_selected(delta)


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1300x700")  # larger window to see scrollbar action
    app = FuncEditorApp(root)
    root.mainloop()