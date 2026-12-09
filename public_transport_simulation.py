"""
PUBLIC TRANSPORTATION / BUS ARRIVAL SIMULATION
------------------------------------------------
A complete, single-file Python project using only the Python standard library.

Run:
    python public_transport_simulation.py

Features:
- Interactive Tkinter dashboard
- Simulates passenger arrivals, bus arrivals, boarding and bus capacity
- Configurable simulation duration, bus interval, capacity and passenger arrival rate
- Reports average waiting time, passengers served/left behind, bus utilization
- Displays queue and passenger-service charts
- Exports detailed simulation results to CSV

No pip installation is required. Python 3.9+ recommended.
"""

import csv
import random
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from collections import deque


class PublicTransportSimulation:
    def __init__(self, root):
        self.root = root
        self.root.title("Public Transportation | Bus Arrival Simulation")
        self.root.geometry("1120x760")
        self.root.minsize(940, 650)
        self.root.configure(bg="#f3f6fb")

        self.results = []
        self.summary = {}
        self._build_ui()

    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f3f6fb")
        style.configure("TLabel", background="#f3f6fb", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 21, "bold"), foreground="#183153")
        style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#52647a")
        style.configure("TLabelframe", background="#f3f6fb")
        style.configure("TLabelframe.Label", background="#f3f6fb",
                        foreground="#183153", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8)

        header = ttk.Frame(self.root, padding=(22, 18, 22, 8))
        header.pack(fill="x")
        ttk.Label(header, text="PUBLIC TRANSPORTATION", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Bus Arrival & Passenger Queue Simulation",
                  style="Sub.TLabel").pack(anchor="w", pady=(3, 0))

        body = ttk.Frame(self.root, padding=(22, 10, 22, 18))
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body, width=285)
        left.pack(side="left", fill="y", padx=(0, 16))
        left.pack_propagate(False)

        settings = ttk.LabelFrame(left, text="Simulation Settings", padding=14)
        settings.pack(fill="x")
        self.duration = self._setting(settings, "Simulation duration (minutes)", "240")
        self.interval = self._setting(settings, "Bus arrival interval (minutes)", "15")
        self.capacity = self._setting(settings, "Bus capacity (passengers)", "40")
        self.rate = self._setting(settings, "Passenger arrivals per minute", "2.5")
        self.seed = self._setting(settings, "Random seed (optional)", "42")

        ttk.Button(settings, text="▶  RUN SIMULATION",
                   command=self.run_simulation).pack(fill="x", pady=(14, 6))
        ttk.Button(settings, text="↻  RESET",
                   command=self.reset).pack(fill="x")

        notes = ttk.LabelFrame(left, text="How it works", padding=12)
        notes.pack(fill="x", pady=(14, 0))
        note = ("1. Passengers arrive randomly at the bus stop.\n\n"
                "2. A bus arrives at the configured interval.\n\n"
                "3. Waiting passengers board until the bus is full.\n\n"
                "4. Remaining passengers wait for the next bus.\n\n"
                "5. The simulation calculates waiting time and service performance.")
        ttk.Label(notes, text=note, wraplength=240, justify="left").pack(anchor="w")

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        cards = ttk.Frame(right)
        cards.pack(fill="x")
        self.metric_vars = {}
        metrics = [
            ("Passengers arrived", "arrived"),
            ("Passengers served", "served"),
            ("Average wait", "wait"),
            ("Left waiting", "left"),
        ]
        for i, (label, key) in enumerate(metrics):
            card = tk.Frame(cards, bg="white", highlightbackground="#dce4ef",
                            highlightthickness=1, padx=12, pady=12)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 7, 0))
            cards.columnconfigure(i, weight=1)
            tk.Label(card, text=label, bg="white", fg="#63748a",
                     font=("Segoe UI", 9)).pack(anchor="w")
            var = tk.StringVar(value="—")
            self.metric_vars[key] = var
            tk.Label(card, textvariable=var, bg="white", fg="#183153",
                     font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(5, 0))

        chart_frame = ttk.LabelFrame(right, text="Simulation Charts", padding=10)
        chart_frame.pack(fill="both", expand=True, pady=(14, 12))
        self.canvas = tk.Canvas(chart_frame, bg="white", highlightthickness=0, height=300)
        self.canvas.pack(fill="both", expand=True)

        table_frame = ttk.LabelFrame(right, text="Bus Arrival Details", padding=8)
        table_frame.pack(fill="both", expand=True)
        columns = ("bus", "time", "boarded", "remaining", "occupancy")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=7)
        headings = {
            "bus": "Bus #", "time": "Arrival (min)", "boarded": "Boarded",
            "remaining": "Queue after bus", "occupancy": "Occupancy"
        }
        widths = {"bus": 65, "time": 115, "boarded": 95,
                  "remaining": 130, "occupancy": 110}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="center")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        footer = ttk.Frame(self.root, padding=(22, 0, 22, 14))
        footer.pack(fill="x")
        self.status = tk.StringVar(value="Ready. Enter settings and run the simulation.")
        ttk.Label(footer, textvariable=self.status, style="Sub.TLabel").pack(side="left")
        self.export_button = ttk.Button(footer, text="Export CSV",
                                         command=self.export_csv, state="disabled")
        self.export_button.pack(side="right")

    def _setting(self, parent, label, default):
        ttk.Label(parent, text=label).pack(anchor="w", pady=(7, 3))
        var = tk.StringVar(value=default)
        ttk.Entry(parent, textvariable=var).pack(fill="x")
        return var

    def run_simulation(self):
        try:
            duration = int(self.duration.get())
            interval = int(self.interval.get())
            capacity = int(self.capacity.get())
            rate = float(self.rate.get())
            seed_text = self.seed.get().strip()
            seed = int(seed_text) if seed_text else None
            if duration <= 0 or interval <= 0 or capacity <= 0 or rate < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid settings",
                "Enter positive whole numbers for duration, interval and capacity; "
                "passenger arrival rate must be zero or greater. Random seed must be an integer."
            )
            return

        rng = random.Random(seed)
        # Each passenger is represented by their arrival minute.
        queue = deque()
        passenger_arrivals = []
        bus_rows = []
        waiting_times = []
        total_arrived = 0
        total_served = 0
        queue_points = []
        service_points = []
        next_bus = interval
        bus_number = 0

        for minute in range(duration + 1):
            # Poisson-like passenger arrivals, approximated by a random count.
            # Fractional rates are handled by a Bernoulli extra passenger.
            whole = int(rate)
            count = whole
            if rng.random() < (rate - whole):
                count += 1
            for _ in range(count):
                queue.append(minute)
                passenger_arrivals.append(minute)
                total_arrived += 1

            if minute > 0 and minute == next_bus:
                bus_number += 1
                boarded = min(len(queue), capacity)
                for _ in range(boarded):
                    arrival_time = queue.popleft()
                    waiting_times.append(minute - arrival_time)
                total_served += boarded
                occupancy = boarded / capacity * 100
                bus_rows.append({
                    "bus": bus_number,
                    "time": minute,
                    "boarded": boarded,
                    "remaining": len(queue),
                    "occupancy": f"{occupancy:.1f}%"
                })
                next_bus += interval

            queue_points.append((minute, len(queue)))
            service_points.append((minute, total_served))

        average_wait = sum(waiting_times) / len(waiting_times) if waiting_times else 0
        max_queue = max((q for _, q in queue_points), default=0)
        avg_occupancy = (
            sum(int(float(row["occupancy"].replace("%", "")) * 10) for row in bus_rows)
            / (len(bus_rows) * 10)
            if bus_rows else 0
        )
        self.results = bus_rows
        self.summary = {
            "duration": duration,
            "interval": interval,
            "capacity": capacity,
            "rate": rate,
            "arrived": total_arrived,
            "served": total_served,
            "left": len(queue),
            "wait": average_wait,
            "max_queue": max_queue,
            "buses": bus_number,
            "occupancy": avg_occupancy,
            "queue_points": queue_points,
            "service_points": service_points,
        }

        self.metric_vars["arrived"].set(str(total_arrived))
        self.metric_vars["served"].set(str(total_served))
        self.metric_vars["wait"].set(f"{average_wait:.1f} min")
        self.metric_vars["left"].set(str(len(queue)))

        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in bus_rows:
            self.tree.insert("", "end", values=(
                row["bus"], row["time"], row["boarded"],
                row["remaining"], row["occupancy"]
            ))

        self.draw_charts()
        self.export_button.configure(state="normal")
        self.status.set(
            f"Completed: {bus_number} buses | Max queue: {max_queue} | "
            f"Average bus occupancy: {avg_occupancy:.1f}%"
        )

    def draw_charts(self):
        self.canvas.delete("all")
        if not self.summary:
            return
        width = max(self.canvas.winfo_width(), 500)
        height = max(self.canvas.winfo_height(), 260)
        margin_left, margin_right, margin_top, margin_bottom = 55, 22, 30, 38
        plot_w = width - margin_left - margin_right
        plot_h = height - margin_top - margin_bottom
        points = self.summary["queue_points"]
        max_q = max(1, self.summary["max_queue"])
        duration = max(1, self.summary["duration"])

        self.canvas.create_text(width / 2, 13, text="Passenger queue length over time",
                                fill="#183153", font=("Segoe UI", 11, "bold"))
        # Axes and grid.
        for i in range(5):
            y = margin_top + plot_h * i / 4
            value = max_q * (4 - i) / 4
            self.canvas.create_line(margin_left, y, width - margin_right, y,
                                    fill="#e8edf4")
            self.canvas.create_text(margin_left - 10, y, text=f"{value:.0f}",
                                    anchor="e", fill="#65758b", font=("Segoe UI", 8))
        self.canvas.create_line(margin_left, margin_top, margin_left,
                                margin_top + plot_h, fill="#8795a8")
        self.canvas.create_line(margin_left, margin_top + plot_h,
                                width - margin_right, margin_top + plot_h,
                                fill="#8795a8")
        self.canvas.create_text(margin_left, height - 15, text="0 min",
                                fill="#65758b", font=("Segoe UI", 8))
        self.canvas.create_text(width - margin_right, height - 15,
                                text=f"{duration} min", anchor="e",
                                fill="#65758b", font=("Segoe UI", 8))

        coords = []
        step = max(1, len(points) // 500)
        sampled = points[::step]
        if sampled[-1] != points[-1]:
            sampled.append(points[-1])
        for minute, q in sampled:
            x = margin_left + (minute / duration) * plot_w
            y = margin_top + plot_h - (q / max_q) * plot_h
            coords.extend([x, y])
        if len(coords) >= 4:
            self.canvas.create_line(*coords, fill="#2878c7", width=2,
                                    smooth=True)
        self.canvas.create_text(width / 2, height - 2,
                                text="Simulation time (minutes)",
                                fill="#65758b", font=("Segoe UI", 8))

    def export_csv(self):
        if not self.results:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="bus_simulation_results.csv"
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Public Transportation - Bus Arrival Simulation"])
                writer.writerow(["Simulation duration (minutes)", self.summary["duration"]])
                writer.writerow(["Bus interval (minutes)", self.summary["interval"]])
                writer.writerow(["Bus capacity", self.summary["capacity"]])
                writer.writerow(["Passenger arrivals per minute", self.summary["rate"]])
                writer.writerow(["Total passengers arrived", self.summary["arrived"]])
                writer.writerow(["Total passengers served", self.summary["served"]])
                writer.writerow(["Passengers still waiting", self.summary["left"]])
                writer.writerow(["Average waiting time (minutes)", round(self.summary["wait"], 2)])
                writer.writerow(["Maximum queue length", self.summary["max_queue"]])
                writer.writerow(["Average bus occupancy (%)", round(self.summary["occupancy"], 2)])
                writer.writerow([])
                writer.writerow(["Bus #", "Arrival minute", "Passengers boarded",
                                 "Queue after bus", "Occupancy"])
                for row in self.results:
                    writer.writerow([row["bus"], row["time"], row["boarded"],
                                     row["remaining"], row["occupancy"]])
            messagebox.showinfo("Export complete", f"Results saved to:\n{path}")
        except OSError as exc:
            messagebox.showerror("Export error", str(exc))

    def reset(self):
        self.results = []
        self.summary = {}
        for key in self.metric_vars:
            self.metric_vars[key].set("—")
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.canvas.delete("all")
        self.export_button.configure(state="disabled")
        self.status.set("Reset complete. Enter settings and run a new simulation.")


def main():
    root = tk.Tk()
    PublicTransportSimulation(root)
    root.mainloop()


if __name__ == "__main__":
    main()
