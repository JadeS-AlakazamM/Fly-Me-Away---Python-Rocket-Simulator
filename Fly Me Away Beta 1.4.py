# Controls:
# Pitch Left (Upward) = A or Left Arrow
# Pitch Right (Gravity Turn) = D or Right Arrow
# Increase Throttle = (+10%) = W
# Decrease Throttle = (-10%) = S
# Decouple Stage 1 = SPACEBAR

import tkinter as tk
from tkinter import ttk
import math
import random

ENGINES = {
    "SpaceX Merlin 1D (Kerosene/LOX)": {
        "thrust": 845_000,
        "isp_sl": 282,
        "isp_vac": 311,
        "mass": 470,
    },
    "SpaceX Raptor 2 (Methane/LOX)": {
        "thrust": 2_256_000,
        "isp_sl": 327,
        "isp_vac": 350,
        "mass": 1_600,
    },
    "Rocketdyne F-1 (Saturn V)": {
        "thrust": 6_770_000,
        "isp_sl": 263,
        "isp_vac": 304,
        "mass": 8_400,
    },
    "Aerojet RL-10 (Hydrolox Upper)": {
        "thrust": 110_000,
        "isp_sl": 200,
        "isp_vac": 465,
        "mass": 277,
    }
}

TANKS = {
    "Small Upper Tank (12t)": {"dry": 1_200, "fuel": 10_800},
    "Medium Booster Tank (50t)": {"dry": 4_000, "fuel": 46_000},
    "Heavy Core Tank (150t)": {"dry": 10_000, "fuel": 140_000},
    "Super Heavy Tank (400t)": {"dry": 24_000, "fuel": 376_000},
}

PAYLOADS: {
    "CubeSat Dispenser (500 kg)": 500,
    "Starlink Stack (15,000 kg)": 15_000,
    "Apollo Capsule (30,000 kg)": 30_000,
}

G_CONST = 6.67430e-11
M_EARTH = 5.972e24
R_EARTH = 6_371_000.0
G0 = 9.80665
RHO_0 = 1.225
SCALE_HEIGHT = 8_500.0
KARMAN_LINE = 100_000.0
DRAG_COEFF = 0.35
CROSS_AREA = 10.5

class RocketSimulator:
    def __init__(self, root):
        self.root = root
        self.root.title("Fly Me Away - Beta 1.4 - Windows Version -  Realistic 2D Rocket Launch Simulator")
        self.root.geometry("1150x740")
        self.root.configure(bg="#12151e")
        
        self.running = False
        self.time_warp = 1
        self.dt = 0.05
        
        self.reset_flight_variables()
        
        star_sizes = (1, 2)
        self.stars = list(
            (random.randint(0, 850), random.randint(0, 740), random.choice(star_sizes))
            for _ in range(140)
        )
        
        self.build_ui()
        self.bind_keys()
        self.update_vab_stats()
        self.draw_scene()
        
    def reset_flight_variables(self):
        self.sim_time = 0.0
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.pitch = 90.0
        self.throttle = 1.0
        self.stage = 1
        self.max_alt = 0.0
        self.max_q = 0.0
        self.crashed = False
        self.in_orbit = False
        self.trajectory = list()
        self.status_msg = "ON LAUNCHPAD - READY FOR IGNITION"
        
        self.s1_fuel = 0.0
        self.s1_dry = 0.0
        self.s1_engine = None
        self.s1_count = 1
        
        self.s2_fuel = 0.0
        self.s2_dry = 0.0
        self.s2_engine = None
        self.payload_mass = 0.0
        
    def build_ui(self):
        left = tk.Frame(self, root, width=330, bg="#1b202e", padx=12, pady=10)
        left.pack(side=tk.LEFT, fill=tk.Y)
        left.pack_propagate(False)
        
        tk.Label(left, text="VECHILE ASSEMBLY (VAB)", font=("Consolas", 13, "bold"),
                 bg="#1b202e", fg="#4cc9f0").pack(anchor="w", pady=(0, 8))
        
        self.payload_var = tk.StringVar(value="Starlink Stack (15,000 kg)")
        self._make_dropdown(left, "Payload:", self.payload_var, list (PAYLOADS.keys()))
        
        tk.Label(left, text="--- STAGE 2 (UPPER) ---", font=("Consolas", 10, "bold"),
                 bg="#1b202e", fg="#f72585").pack(anchor="w", pady=(8, 2))
        self.s2_tank_var = tk.StringVar(value="Meduim Booster Tank (50t)")
        self._make_dropdown(left, "S2 Fuel Tank:", self.s2_tank_var, list(TANKS.keys()))
        
        self.s2_eng_var = tk.StringVar(value="Aerojet RL-10 (Hydrolox Upper)")
        self._make_dropdown(left, "S2 Engine (x1):", self.s2_eng_var, list(ENGINES.keys()))
        
        tk.Label(left, text="--- STAGE 1 (BOOSTER) ---", font=("Consolas", 10, "bold"),
                 bg="#1b202e", fg="#f72585").pack(anchor="w", pady=(8, 2))
        self.s1_tank_var = tk.StringVar(value="Heavy Core Tank (150t)")
        self._make_dropdown(left, "S1 Fuel Tank:", self.s1_tank_var, list(TANKS.keys()))