import math
import tkinter as tk
from tkinter import ttk

import matplotlib
import modern_robotics as mr
import numpy as np

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends._backend_tk import NavigationToolbar2Tk
from matplotlib.figure import Figure

# Created with Copilot with some manual edits to improve clarity and maintainability.
class TwistScrewApp:
    """Interactive visualization of spatial and body screw coordinates."""

    def __init__(self, root):
        self.root = root
        self.root.title("Twist and Screw Analysis")
        self.root.geometry("1250x850")
        self._normalizing = False
        self._resolution_error = ""

        self.default_values = {
            "px": "0",
            "py": "0",
            "pz": "0",
            "roll": "0",
            "pitch": "0",
            "yaw": "0",
            "wx": "0",
            "wy": "0",
            "wz": "1",
            "qx": "0",
            "qy": "0",
            "qz": "0",
            "h": "0",
            "vx": "0",
            "vy": "0",
            "vz": "1",
            "theta": "0",
            "dtheta": "0",
        }
        self.values = {
            name: tk.StringVar(value=value)
            for name, value in self.default_values.items()
        }
        self.mode = tk.StringVar(value="rotation")
        for name in ("vx", "vy", "vz"):
            self.values[name].set("0")
        # Replaced slider-bound DoubleVars; the spinbox variables below preserve
        # partially edited text until its value can be validated.
        # self.theta = tk.DoubleVar(value=0.0)
        # self.dtheta = tk.DoubleVar(value=0.0)
        self.theta = tk.StringVar(value="0")
        self.dtheta = tk.StringVar(value="0")
        self.orientation_resolution = tk.StringVar(value="0.1")
        self.theta_resolution = tk.StringVar(value="1")
        self.dtheta_resolution = tk.StringVar(value="1")
        self.resolution_spinboxes = {
            "orientation": [],
            "theta": [],
            "dtheta": [],
        }
        self.w_magnitude = tk.StringVar(value="1.0000")
        self.v_magnitude = tk.StringVar(value="1.0000")
        self.plot_options = {
            name: tk.BooleanVar(value=name in ("{s}", "{b}"))
            for name in (
                "{s}",
                "S{s}",
                "V{s}",
                "{b0}",
                "S{b0}",
                "V{b0}",
                "{b1}",
                "S{b1}",
                "V{b1}",
            )
        }
        self.input_status = tk.StringVar(value="")
        self.output_texts = {}
        self.entries = {}
        self._scroll_canvases = []

        main = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True)
        left = ttk.PanedWindow(main, orient=tk.VERTICAL, width=440)
        right = ttk.Frame(main)
        main.add(left, weight=0)
        main.add(right, weight=1)

        controls = self._make_scrollable_panel(left, weight=3)
        outputs = self._make_scrollable_panel(left, weight=2)
        self.root.bind_all("<MouseWheel>", self._scroll_active_panel)
        self._build_controls(controls)
        self._build_outputs(outputs)

        self.figure = Figure(figsize=(8, 7), dpi=100)
        self.ax = self.figure.add_subplot(111, projection="3d")
        self.canvas = FigureCanvasTkAgg(self.figure, master=right)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.toolbar = NavigationToolbar2Tk(self.canvas, right)
        self.toolbar.update()

        for variable in self.values.values():
            variable.trace_add("write", self._on_input_changed)
        self.theta.trace_add("write", self._on_input_changed)
        self.dtheta.trace_add("write", self._on_input_changed)
        for variable in self.plot_options.values():
            variable.trace_add("write", self._on_input_changed)
        self._update_editable_state()
        self.update_plot()

    def _make_scrollable_panel(self, parent, weight):
        frame = ttk.Frame(parent)
        parent.add(frame, weight=weight)
        canvas = tk.Canvas(frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=canvas.yview)
        content = ttk.Frame(canvas, padding=10)
        window = canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        content.bind(
            "<Configure>",
            lambda _event, panel=canvas: panel.configure(
                scrollregion=panel.bbox("all")
            ),
        )
        canvas.bind(
            "<Configure>",
            lambda event, panel=canvas, item=window: panel.itemconfigure(
                item, width=event.width
            ),
        )
        self._scroll_canvases.append(canvas)
        return content

    def _scroll_active_panel(self, event):
        pointer_x = self.root.winfo_pointerx()
        pointer_y = self.root.winfo_pointery()
        for canvas in self._scroll_canvases:
            left = canvas.winfo_rootx()
            top = canvas.winfo_rooty()
            if (
                left <= pointer_x <= left + canvas.winfo_width()
                and top <= pointer_y <= top + canvas.winfo_height()
            ):
                canvas.yview_scroll(int(-event.delta / 120), "units")
                break

    def _build_controls(self, parent):
        ttk.Label(parent, text="Pose and screw inputs", font=("TkDefaultFont", 10, "bold")).pack(
            anchor="w", pady=(0, 5)
        )
        self._add_spinbox_row(
            parent,
            ("px", "py", "pz"),
            "Position (px, py, pz)",
            increment=0.1,
        )
        self._add_spinbox_row(
            parent,
            ("roll", "pitch", "yaw"),
            "Orientation (Roll, Pitch, Yaw; degrees)",
            increment=1.0,
            # resolution=self.orientation_resolution,
            # resolution_key="orientation",
        )

        mode_row = ttk.Frame(parent)
        mode_row.pack(fill=tk.X, pady=4)
        ttk.Radiobutton(
            mode_row,
            text="Rotation",
            variable=self.mode,
            value="rotation",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Radiobutton(
            mode_row,
            text="Translation Only",
            variable=self.mode,
            value="translation",
            command=self._on_mode_changed,
        ).pack(side=tk.LEFT)

        self._add_entry_row(
            parent, ("wx", "wy", "wz"), "Angular direction (wx, wy, wz)", "w_magnitude"
        )
        self._add_entry_row(parent, ("qx", "qy", "qz", "h"), "Axis point and pitch (qx, qy, qz, h)")
        self._add_entry_row(
            parent, ("vx", "vy", "vz"), "Linear direction (vx, vy, vz)", "v_magnitude"
        )
        # Previous scale calls are retained as comments; the spinbox replacements
        # are the active controls immediately below.
        # self._add_scroll_row(parent, "Theta", self.theta, self.theta_resolution, -2 * math.pi, 2 * math.pi)
        # self._add_scroll_row(parent, "dTheta", self.dtheta, self.dtheta_resolution, -2 * math.pi, 2 * math.pi)
        # self._add_step_spinbox_row(
        #     parent,
        #     "Theta",
        #     self.theta,
        #     self.theta_resolution,
        #     "theta",
        # )
        # self._add_step_spinbox_row(
        #     parent,
        #     "dTheta",
        #     self.dtheta,
        #     self.dtheta_resolution,
        #     "dtheta",
        # )
        self._add_spinbox_row(parent, ["theta"], "Theta",resolution=self.theta_resolution, resolution_key="theta")
        self._add_spinbox_row(parent, ["dtheta"], "dTheta", resolution=self.dtheta_resolution, resolution_key="dtheta")


        ttk.Label(parent, text="Plot", font=("TkDefaultFont", 10, "bold")).pack(
            anchor="w", pady=(8, 2)
        )
        plots = ttk.Frame(parent)
        plots.pack(fill=tk.X)
        for index, name in enumerate(self.plot_options):
            ttk.Checkbutton(
                plots,
                text=name,
                variable=self.plot_options[name],
            ).grid(row=index // 3, column=index % 3, sticky="w", padx=(0, 12))
        ttk.Button(parent, text="Reset Position", command=self.reset_position).pack(
            fill=tk.X, pady=(8, 4)
        )
        ttk.Button(parent, text="Reset View", command=self.reset_view).pack(
            fill=tk.X, pady=(0, 4)
        )
        ttk.Label(parent, textvariable=self.input_status, foreground="firebrick").pack(
            anchor="w"
        )

    def _add_spinbox_row(
        self, parent, names, title, increment=None, resolution=None, resolution_key=None
    ):
        ttk.Label(parent, text=title).pack(anchor="w", pady=(4, 1))
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=(0, 2))
        spinboxes = []
        if resolution is not None:
            initial_increment = float(resolution.get())
        elif increment is not None:
            initial_increment = increment
        else:
            raise ValueError("A spinbox increment or resolution is required.")

        for name in names:
            cell = ttk.Frame(row)
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
            label = name
            if name == "roll":
                label = "Roll"
            elif name == "pitch":
                label = "Pitch"
            elif name == "yaw":
                label = "Yaw"
            ttk.Label(cell, text=label).pack(anchor="w")
            spinbox = ttk.Spinbox(
                cell,
                from_=-1_000_000,
                to=1_000_000,
                increment=initial_increment,
                textvariable=self.values[name],
                width=10,
            )
            spinbox.pack(fill=tk.X)
            self.entries[name] = spinbox
            spinboxes.append(spinbox)

        if resolution is not None:
            if resolution_key is None:
                raise ValueError("A resolution key is required for this spinbox row.")
            self.resolution_spinboxes[resolution_key].extend(spinboxes)
            self._add_resolution_input(row, resolution, spinboxes)

    def _add_step_spinbox_row(self, parent, title, variable, resolution, key):
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(row, text=title, width=8).pack(side=tk.LEFT)
        spinbox = ttk.Spinbox(
            row,
            textvariable=variable,
            from_=-1_000_000,
            to=1_000_000,
            increment=float(resolution.get()),
            width=14,
        )
        spinbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.resolution_spinboxes[key].append(spinbox)
        self._add_resolution_input(row, resolution, (spinbox,))

    def _add_resolution_input(self, parent, variable, spinboxes):
        cell = ttk.Frame(parent)
        cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))
        ttk.Label(cell, text="Resolution").pack(anchor="w")
        entry = ttk.Entry(cell, textvariable=variable, width=8)
        entry.pack(fill=tk.X)
        entry.bind(
            "<FocusOut>",
            lambda _event, widgets=tuple(spinboxes), value=variable: self._set_spinbox_resolution(
                widgets, value
            ),
        )
        entry.bind(
            "<Return>",
            lambda _event, widgets=tuple(spinboxes), value=variable: self._set_spinbox_resolution(
                widgets, value
            ),
        )

    def _set_spinbox_resolution(self, spinboxes, variable):
        try:
            resolution = float(variable.get())
        except ValueError:
            resolution = 0.0
        if not math.isfinite(resolution) or resolution <= 0:
            self._resolution_error = "Resolution must be a positive finite number."
            self.input_status.set(self._resolution_error)
            return
        for spinbox in spinboxes:
            spinbox.configure(increment=resolution)
        self._resolution_error = ""
        self.input_status.set("")
        self.update_plot()

    def _add_entry_row(self, parent, names, title, magnitude_name=None):
        ttk.Label(parent, text=title).pack(anchor="w", pady=(4, 1))
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=(0, 2))
        for name in names:
            cell = ttk.Frame(row)
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
            label = name
            if name == "roll":
                label = "Roll"
            elif name == "pitch":
                label = "Pitch"
            elif name == "yaw":
                label = "Yaw"
            ttk.Label(cell, text=label).pack(anchor="w")
            entry = ttk.Entry(cell, textvariable=self.values[name], width=10)
            entry.pack(fill=tk.X)
            self.entries[name] = entry
            vector = self._vector_for_field(name)
            if vector is not None:
                entry.bind(
                    "<FocusOut>",
                    lambda _event, fields=vector: self._normalize_if_focus_left_category(
                        fields
                    ),
                )
        if magnitude_name is not None:
            cell = ttk.Frame(row)
            cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
            ttk.Label(cell, text="Magnitude").pack(anchor="w")
            variable = getattr(self, magnitude_name)
            ttk.Label(cell, textvariable=variable, relief=tk.SUNKEN, anchor="e").pack(
                fill=tk.X, pady=2
            )

    def _vector_for_field(self, name):
        if name in ("wx", "wy", "wz"):
            return ("wx", "wy", "wz")
        if name in ("vx", "vy", "vz"):
            return ("vx", "vy", "vz")
        return None

    '''
    # Legacy scale controls are preserved as comments; the spinbox replacements
    # are _add_step_spinbox_row and _set_spinbox_resolution above.
    # def _add_scroll_row(self, parent, title, variable, resolution, lower, upper):
    #     row = ttk.Frame(parent)
    #     row.pack(fill=tk.X, pady=(5, 0))
    #     ttk.Label(row, text=title, width=8).pack(side=tk.LEFT)
    #     scale = tk.Scale(
    #         row,
    #         variable=variable,
    #         from_=lower,
    #         to=upper,
    #         orient=tk.HORIZONTAL,
    #         resolution=0.1,
    #         showvalue=True,
    #         command=lambda _value: self.update_plot(),
    #     )
    #     scale.pack(side=tk.LEFT, fill=tk.X, expand=True)
    #     resolution_entry = ttk.Entry(row, textvariable=resolution, width=7)
    #     ttk.Label(row, text="Resolution").pack(side=tk.LEFT, padx=(4, 2))
    #     resolution_entry.pack(side=tk.LEFT, padx=(4, 0))
    #     resolution_entry.bind(
    #         "<FocusOut>",
    #         lambda _event, widget=scale, text=resolution: self._set_resolution(widget, text),
    #     )
    #     resolution_entry.bind(
    #         "<Return>",
    #         lambda _event, widget=scale, text=resolution: self._set_resolution(widget, text),
    #     )
    #     resolution.trace_add(
    #         "write", lambda *_args, widget=scale, text=resolution: self._set_resolution(widget, text)
    #     )
    #
    # def _set_resolution(self, scale, variable):
    #     try:
    #         value = float(variable.get())
    #     except ValueError:
    #         self.input_status.set("Scroll resolution must be a positive finite number.")
    #         return
    #     if not math.isfinite(value) or value <= 0:
    #         self.input_status.set("Scroll resolution must be a positive finite number.")
    #         return
    #     scale.configure(resolution=value)
    #     self.input_status.set("")
    #     self.update_plot()
    '''

    def _build_outputs(self, parent):
        ttk.Label(parent, text="Computed transforms and twists", font=("TkDefaultFont", 10, "bold")).pack(
            anchor="w", pady=(0, 4)
        )
        for title, key, height in (
            ("Tsb(0)", "Tsb0", 5),
            ("Tsb(1)", "Tsb1", 10),
            ("S{s}    S{b}    S{b}1", "screws", 8),
            ("V{s}    V{b}    V{b}1", "twists", 8),
        ):
            ttk.Label(parent, text=title).pack(anchor="w", pady=(5, 1))
            text = tk.Text(
                parent, height=height, width=50, font=("Consolas", 9), wrap=tk.NONE
            )
            text.pack(fill=tk.X)
            text.configure(state=tk.DISABLED)
            self.output_texts[key] = text

    def _set_output(self, key, value):
        widget = self.output_texts[key]
        widget.configure(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert("1.0", value)
        widget.configure(state=tk.DISABLED)

    @staticmethod
    def _format_matrix(matrix):
        return "\n".join(
            "[ " + "  ".join(f"{value: .4f}" for value in row) + " ]"
            for row in matrix
        )

    @staticmethod
    def _format_vector(vector):
        return "\n".join(f"{value: .4f}" for value in np.asarray(vector).reshape(-1))

    @staticmethod
    def _format_component_table(spatial, body, updated_body, prefix):
        labels = ("wx", "wy", "wz", "vx", "vy", "vz")
        headings = (f"{prefix}{{s}}", f"{prefix}{{b}}", f"{prefix}{{b}}1")
        lines = [
            f"{'':<8}" + "".join(f"{heading:>14}" for heading in headings)
        ]
        vectors = (spatial, body, updated_body)
        for index, label in enumerate(labels):
            component = (
                f"{label}{{s}}",
                f"{label}{{b}}",
                f"{label}{{b}}1",
            )
            lines.append(
                f"{component[0]:<8}"
                + "".join(f"{vector[index]:>14.4f}" for vector in vectors)
            )
        return "\n".join(lines)

    @staticmethod
    def exp_mat(screw, theta):
        """Return exp([screw] * theta) using the Modern Robotics SE(3) exponential."""
        vector = np.asarray(screw, dtype=float).reshape(6)
        se3 = np.zeros((4, 4), dtype=float)
        se3[:3, :3] = mr.VecToso3(vector[:3])
        se3[:3, 3] = vector[3:]
        return mr.MatrixExp6(se3 * theta)

    def _read_values(self):
        values = {}
        for name, variable in self.values.items():
            try:
                value = float(variable.get())
            except ValueError as error:
                raise ValueError(f"{name} must be a number.") from error
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite.")
            values[name] = value
        # self.theta.set(values['theta'])
        # self.dtheta.set(values['dtheta'])
        return values

    @staticmethod
    def _rotation_matrix(roll, pitch, yaw):
        roll, pitch, yaw = map(math.radians, (roll, pitch, yaw))
        cr, sr = math.cos(roll), math.sin(roll)
        cp, sp = math.cos(pitch), math.sin(pitch)
        cy, sy = math.cos(yaw), math.sin(yaw)
        return np.array(
            [
                [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                [-sp, cp * sr, cp * cr],
            ],
            dtype=float,
        )

    @staticmethod
    def _unit_vector(values, name):
        magnitude = float(np.linalg.norm(values))
        if magnitude <= 1e-12:
            raise ValueError(f"{name} must not be the zero vector.")
        return values / magnitude, magnitude

    def _normalize_fields(self, names):
        if self._normalizing or self.mode.get() == "translation" and names[0] == "wx":
            return
        try:
            vector = np.array([float(self.values[name].get()) for name in names])
        except ValueError:
            return
        magnitude = float(np.linalg.norm(vector))
        if magnitude <= 1e-12 or not math.isfinite(magnitude):
            return
        self._normalizing = True
        try:
            for name, component in zip(names, vector / magnitude):
                self.values[name].set(f"{component:.8g}")
        finally:
            self._normalizing = False
        self.update_plot()

    def _normalize_if_focus_left_category(self, names):
        self.root.after_idle(self._normalize_if_focus_left_category_idle, names)

    def _normalize_if_focus_left_category_idle(self, names):
        if self._normalizing:
            return
        focused_widget = self.root.focus_get()
        if focused_widget in (self.entries[name] for name in names):
            return
        self._normalize_fields(names)

    def _on_input_changed(self, *_args):
        if not self._normalizing:
            self.update_plot()

    def _on_mode_changed(self):
        if self.mode.get() == "translation":
            locked_names = ("wx", "wy", "wz")
            editable_defaults = ("vx", "vy", "vz")
        else:
            locked_names = ("vx", "vy", "vz")
            editable_defaults = ("wx", "wy", "wz")
        for name in locked_names:
            self.values[name].set("0")
        for name in editable_defaults:
            self.values[name].set(self.default_values[name])
        self._update_editable_state()
        self.update_plot()

    def _update_editable_state(self):
        locked = ("wx", "wy", "wz") if self.mode.get() == "translation" else (
            "vx",
            "vy",
            "vz",
        )
        for name in ("wx", "wy", "wz", "vx", "vy", "vz"):
            self.entries[name].configure(
                state=tk.DISABLED if name in locked else tk.NORMAL
            )

    def compute_screwtwist(self):
        values = self._read_values()
        p = np.array([values[name] for name in ("px", "py", "pz")])
        q = np.array([values[name] for name in ("qx", "qy", "qz")])
        rotation = self._rotation_matrix(
            values["roll"], values["pitch"], values["yaw"]
        )
        Tsb0 = np.eye(4)
        Tsb0[:3, :3] = rotation
        Tsb0[:3, 3] = p

        omega_values = np.array([values[name] for name in ("wx", "wy", "wz")])
        velocity_values = np.array([values[name] for name in ("vx", "vy", "vz")])
        w_magnitude = float(np.linalg.norm(omega_values))
        v_magnitude = float(np.linalg.norm(velocity_values))
        self.w_magnitude.set(f"{w_magnitude:.4f}")
        self.v_magnitude.set(f"{v_magnitude:.4f}")

        if self.mode.get() == "rotation":
            omega, _ = self._unit_vector(omega_values, "Angular direction")
            Ss = np.asarray(mr.ScrewToAxis(q, omega, values["h"])).reshape(6, 1)
        else:
            velocity, _ = self._unit_vector(velocity_values, "Linear direction")
            w_magnitude = 0.0
            self.w_magnitude.set("0.0000")
            Ss = np.concatenate((np.zeros(3), velocity)).reshape(6, 1)

        Sb = np.asarray(mr.Adjoint(np.linalg.inv(Tsb0)) @ Ss).reshape(6, 1)
        try:
            # deg, deg/s
            theta = float(values["theta"]) 
            dtheta = float(values["dtheta"])
        except ValueError as error:
            raise ValueError("Theta and dTheta must be numbers.") from error
        if not math.isfinite(theta) or not math.isfinite(dtheta):
            raise ValueError("Theta and dTheta must be finite.")

        if self.mode.get()== "rotation": theta*=np.pi/180
        
        Tsb1_1 = self.exp_mat(Ss, theta) @ Tsb0
        Tsb1_2 = Tsb0 @ self.exp_mat(Sb, theta)
        Sb1 = np.asarray(mr.Adjoint(np.linalg.inv(Tsb1_1)) @ Ss).reshape(6, 1)
        if self.mode.get() == "rotation":
            Vs = Ss * dtheta * np.pi/180
            Vb = Sb * dtheta * np.pi/180
            Vb1 = Sb1 * dtheta * np.pi/180
        else:
            Vs = Ss * dtheta 
            Vb = Sb * dtheta 
            Vb1 = Sb1 * dtheta 

        return {
            "p": p,
            "q": q,
            "omega": omega_values,
            "mode": self.mode.get(),
            "rotation": rotation,
            "Tsb0": Tsb0,
            "Tsb1_1": Tsb1_1,
            "Tsb1_2": Tsb1_2,
            "Sb1": Sb1.reshape(6),
            "Vb1": Vb1.reshape(6),
            "Ss": Ss.reshape(6),
            "Sb": Sb.reshape(6),
            "Vs": Vs.reshape(6),
            "Vb": Vb.reshape(6),
            "whb_draw": rotation @ Sb[:3, 0],
            "vhb_draw": rotation @ Sb[3:, 0],
            "wb_draw": rotation @ Vb[:3, 0],
            "vb_draw": rotation @ Vb[3:, 0],
            "whb1_draw": Tsb1_1[:3, :3] @ Sb1[:3, 0],
            "vhb1_draw": Tsb1_1[:3, :3] @ Sb1[3:, 0],
            "wb1_draw": Tsb1_1[:3, :3] @ Vb1[:3, 0],
            "vb1_draw": Tsb1_1[:3, :3] @ Vb1[3:, 0],
        }

    def _draw_arrow(self, start, vector, color, label, linestyle="-"):
        start = np.asarray(start, dtype=float)
        vector = np.asarray(vector, dtype=float)
        if float(np.linalg.norm(vector)) <= 1e-12:
            return
        self.ax.quiver(
            *start,
            *vector,
            color=color,
            linewidth=1.7,
            linestyle=linestyle,
            arrow_length_ratio=0.12,
        )
        endpoint = start + vector
        self.ax.text(
            endpoint[0],
            endpoint[1],
            endpoint[2],
            label,
            color=color,
            fontweight="bold",
        )
        self._plot_points.extend((start, endpoint))

    def _draw_frame(self, origin, rotation, suffix, linestyle):
        colors = ("red", "green", "blue")
        for index, color in enumerate(colors):
            direction = rotation[:, index]
            self._draw_arrow(
                origin, direction, color, f"{'xyz'[index]}{suffix}", linestyle
            )

    def _draw_screw(self, origin, angular, linear, labels, linestyle):
        self._draw_arrow(origin, angular, "dimgray", labels + "_w", linestyle)
        self._draw_arrow(origin, linear, "gray", labels + "_v", linestyle)

    def _draw_twist(self, origin, angular, linear, labels, linestyle):
        self._draw_arrow(origin, angular, "indigo", labels + "_w", linestyle)
        self._draw_arrow(origin, linear, "purple", labels + "_v", linestyle)



    def _draw_scene(self, result):
        elevation, azimuth = self.ax.elev, self.ax.azim
        self.ax.clear()
        self.ax.view_init(elev=elevation, azim=azimuth)
        self.ax.grid(False)
        for axis in (self.ax.xaxis, self.ax.yaxis, self.ax.zaxis):
            # Matplotlib adds this 3D pane method dynamically; it is absent from axis stubs.
            getattr(axis, "set_pane_color")((1.0, 1.0, 1.0, 0.0))

        self._plot_points = [np.zeros(3), result["p"]]
        if self.plot_options["{s}"].get():
            self._draw_frame(np.zeros(3), np.eye(3), "_s", "--")
        if self.plot_options["{b0}"].get():
            self._draw_frame(result["p"], result["rotation"], "_b", ":")
        if self.plot_options["{b1}"].get():
            transform1 = result["Tsb1_1"]
            self._draw_frame(
                transform1[:3, 3], transform1[:3, :3], "_b1", "--"
            )
        if self.plot_options["S{s}"].get():
            self._draw_screw(
                np.zeros(3), result["Ss"][:3], result["Ss"][3:], "S_s", "-"
            )
        if self.plot_options["S{b0}"].get():
            self._draw_screw(
                result["p"],
                result["whb_draw"],
                result["vhb_draw"],
                "S_b",
                "--",
            )
        if self.plot_options["V{s}"].get():
            self._draw_twist(
                np.zeros(3), result["Vs"][:3], result["Vs"][3:], "V_s", "-"
            )
        if self.plot_options["V{b0}"].get():
            self._draw_twist(
                result["p"],
                result["wb_draw"],
                result["vb_draw"],
                "V_b",
                "--",
            )
        if self.plot_options["S{b1}"].get():
            self._draw_screw(
                result["Tsb1_1"][:3, 3],
                result["whb1_draw"],
                result["vhb1_draw"],
                "S_b1",
                "--",
            )
        if self.plot_options["V{b1}"].get():
            self._draw_twist(
                result["Tsb1_1"][:3, 3],
                result["wb1_draw"],
                result["vb1_draw"],
                "V_b1",
                "--",
            )
        if result["mode"] == "rotation":
            q = result["q"]
            omega = result["omega"]
            omega_magnitude = float(np.linalg.norm(omega))
            self._plot_points.append(q)
            self._draw_arrow(
                q,
                omega,
                "lightgray",
                f"||w||={omega_magnitude:.3g}",
            )

        extent = max(
            2.0,
            max(float(np.max(np.abs(point))) for point in self._plot_points) + 0.6,
        )
        if result["mode"] == "rotation":
            direction = result["omega"] / np.linalg.norm(result["omega"])
            q = result["q"]
            span = min(
                (extent - abs(q[index])) / abs(direction[index])
                for index in range(3)
                if abs(direction[index]) > 1e-12
            )
            axis_start = q - span * direction
            axis_end = q + span * direction
            self.ax.plot(
                [axis_start[0], axis_end[0]],
                [axis_start[1], axis_end[1]],
                [axis_start[2], axis_end[2]],
                color="lightgray",
                linestyle="--",
                linewidth=1.5,
            )
        self.ax.plot([-extent, extent], [0, 0], [0, 0], color="black", linewidth=0.8)
        self.ax.plot([0, 0], [-extent, extent], [0, 0], color="black", linewidth=0.8)
        self.ax.plot([0, 0], [0, 0], [-extent, extent], color="black", linewidth=0.8)
        self.ax.text(extent, 0, 0, "X", color="black")
        self.ax.text(0, extent, 0, "Y", color="black")
        self.ax.text(0, 0, extent, "Z", color="black")
        self.ax.set_xlim(-extent, extent)
        self.ax.set_ylim(-extent, extent)
        self.ax.set_zlim(-extent, extent)
        self.ax.set_xlabel("X", color="black")
        self.ax.set_ylabel("Y", color="black")
        self.ax.set_zlabel("Z", color="black")
        self.ax.set_box_aspect((1, 1, 1))
        self.canvas.draw_idle()

    def update_plot(self, *_args):
        try:
            result = self.compute_screwtwist()
        except (ValueError, np.linalg.LinAlgError) as error:
            self.input_status.set(str(error))
            for key in self.output_texts:
                self._set_output(key, "")
            self.ax.clear()
            self.ax.grid(False)
            self.canvas.draw_idle()
            return

        self.input_status.set(self._resolution_error)
        self._set_output("Tsb0", self._format_matrix(result["Tsb0"]))
        self._set_output(
            "Tsb1",
            "Tsb(1) from spatial screw:\n"
            + self._format_matrix(result["Tsb1_1"])
            + "\n\nTsb(1) from body screw:\n"
            + self._format_matrix(result["Tsb1_2"]),
        )
        # The previous vertical Ss/Sb and Vs/Vb displays are retained here as
        # comments; the component-aligned tables below replace them.
        # self._set_output("screws", "Ss:\n" + self._format_vector(result["Ss"]) + "\n\nSb:\n" + self._format_vector(result["Sb"]))
        # self._set_output("twists", "Vs:\n" + self._format_vector(result["Vs"]) + "\n\nVb:\n" + self._format_vector(result["Vb"]))
        self._set_output(
            "screws",
            self._format_component_table(
                result["Ss"], result["Sb"], result["Sb1"], "S"
            ),
        )
        self._set_output(
            "twists",
            self._format_component_table(
                result["Vs"], result["Vb"], result["Vb1"], "V"
            ),
        )
        self._draw_scene(result)

    def reset_position(self):
        self._normalizing = True
        try:
            for name, value in self.default_values.items():
                self.values[name].set(value)
            for name in ("vx", "vy", "vz"):
                self.values[name].set("0")
            self.mode.set("rotation")
            self.theta.set("0")
            self.dtheta.set("0")
            self.orientation_resolution.set("0.1")
            self.theta_resolution.set("0.1")
            self.dtheta_resolution.set("0.1")
            for name, variable in self.plot_options.items():
                variable.set(name in ("{s}", "{b}"))
        finally:
            self._normalizing = False

        for key, variable in (
            ("orientation", self.orientation_resolution),
            ("theta", self.theta_resolution),
            ("dtheta", self.dtheta_resolution),
        ):
            resolution = float(variable.get())
            for spinbox in self.resolution_spinboxes[key]:
                spinbox.configure(increment=resolution)
        self._resolution_error = ""
        self._update_editable_state()
        self.update_plot()

    def reset_view(self):
        self.ax.view_init(elev=25, azim=35)
        self.canvas.draw_idle()


if __name__ == "__main__":
    root = tk.Tk()
    app = TwistScrewApp(root)
    root.mainloop()


# The earlier partial implementation is preserved below for reference. Its
# replacement is the TwistScrewApp implementation above; use it for all UI and
# screw/exponential calculations.
#
# import tkinter as tk
# import math
# import matplotlib
# from matplotlib.figure import Figure
# from tkinter import ttk
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# from matplotlib.backends._backend_tk import NavigationToolbar2Tk
# matplotlib.use('TkAgg')
# import numpy as np
#
# class TwistScrewApp:
#     def __init__(self, root):
#         self.root = root
#         self.root.title("Twist and Screw Analysis")
#         self.root.geometry("800x600")
#
#         self.rotating=tk.BooleanVar(value=True)
#         self.translating_only=tk.BooleanVar(value=False)
#
#         self.p=np.zeros((1,3))
#         self.rpy=np.zeros((1,3))
#         self.h=tk.DoubleVar(value=0.0)
#         self.q=np.zeros((1,3))
#         self.w_rot=np.zeros((1,3))
#         self.v=np.zeros((1,3))
#         self.th=tk.DoubleVar(value=0.0)
#         self.dth=tk.DoubleVar(value=0.0)
#
#     def exp_mat(self,S,theta):
#         w=S[0:3,0]
#         v=S[3:6,0]
#
#         Sbr=np.array([[0, -w[2], w[1], v[0]],
#                     [w[2], 0, -w[0], v[1]],
#                     [-w[1], w[0], 0, v[2]],
#                     [0, 0, 0, 0]])
#
#         res=np.eye(4)+Sbr*theta+np.dot(Sbr,Sbr)*(1-math.cos(theta))+np.dot(Sbr,Sbr,Sbr)*(theta-math.sin(theta))
#         return res
#
#     def compute_screwtwist(self):
#         h = self.h.get()
#         qs = self.q
#         w_rot = self.w_rot
#         p=self.p
#         rpy=self.rpy
#         v=self.v
#
#         c_roll=math.cos(rpy[0,0])
#         s_roll=math.sin(rpy[0,0])
#         c_pitch=math.cos(rpy[0,1])
#         s_pitch=math.sin(rpy[0,1])
#         c_yaw=math.cos(rpy[0,2])
#         s_yaw=math.sin(rpy[0,2])
#
#         rotmat=np.array([[c_yaw*c_pitch, c_yaw*s_pitch*s_roll-s_yaw*c_roll, c_yaw*s_pitch*c_roll+s_yaw*s_roll],
#                       [s_yaw*c_pitch, s_yaw*s_pitch*s_roll+c_yaw*c_roll, s_yaw*s_pitch*c_roll-c_yaw*s_roll],
#                       [-s_pitch, c_pitch*s_roll, c_pitch*c_roll]]   )
#
#         Tsb0=np.zeros((4,4))
#         Tsb0[0:3,0:3]=rotmat
#         Tsb0[0:3,3]=p[0,:]
#
#         w_rot_norm=np.linalg.norm(w_rot)
#         if w_rot_norm>1e-6:
#             w_rot_unit=w_rot/w_rot_norm
#             Ss=np.zeros((6,1))
#             Ss[0:3,0]=w_rot_unit[0,:]
#             Ss[3:6,0]=np.cross(-w_rot_unit[0,:],qs[0,:])+h*w_rot_unit[0,:]
#
#             w_rot_unit_b=np.zeros((1,3))
#             w_rot_unit_b=np.dot(rotmat.T,w_rot_unit[0,:])
#             qb=np.dot(rotmat.T,qs[0,:]-p[0,:])
#             Sb=np.zeros((6,1))
#             Sb[0:3,0]=w_rot_unit_b[0,:]
#             Sb[3:6,0]=np.cross(-w_rot_unit_b[0,:],qb)+h*w_rot_unit_b[0,:]
#
#         else:
#             w_rot_unit=np.zeros((1,3))
#             Ss=np.zeros((6,1))
#             Ss[0:3,0]=w_rot_unit[0,:]
#             Ss[3:6,0]=v[0,:]
#             Sb=np.zeros((6,1))
#             Sb[0:3,0]=w_rot_unit[0,:]
#             Sb[3:6,0]=np.dot(rotmat.T,v[0,:])
#
#
#         Tsb1_1=exp_mat(Ss,self.th.get())@Tsb0
#         Tsb1_2=Tsb0@exp_mat(Sb,self.th.get())
#
#         Vs=Ss*self.dth.get()
#         Vb=Sb*self.dth.get()
#
#         whb_draw=rotmat.T@Sb[0:3,0]
#         vhb_draw=rotmat.T@Sb[3:6,0]
#         wb_draw=rotmat.T@Vb[0:3,0]
#         vb_draw=rotmat.T@Vb[3:6,0]
#
#
# if __name__ == "__main__":
#     root = tk.Tk()
#     app = TwistScrewApp(root)
#     root.mainloop()
