# registro.py

import csv
import os
import time
import numpy as np


def _wrap(a):
    return float(np.arctan2(np.sin(a), np.cos(a)))


class RegistroCSV:

    COLUMNAS = [
        "t", "estado", "enviado",
        # poses
        "x_prot", "y_prot", "th_prot",
        "x_atac", "y_atac", "th_atac",
        "x_def", "y_def", "th_def",
        # meta del defensor
        "x_obj", "y_obj",
        # errores
        "err_obj_x", "err_obj_y", "err_obj_dist", "err_obj_theta",
        "err_atac_dist", "err_atac_theta",
        # distancias entre robots
        "d_atac_prot", "d_def_prot", "d_def_atac",
        # órdenes atacante
        "v_atac", "w_atac", "vr_atac", "vl_atac",
        # órdenes defensor
        "v_def", "w_def", "vr_def", "vl_def",
        # alcances del atacante
        "en_contacto", "evento_alcance", "n_alcances",
    ]

    # Margen para volver a "armar" la detección (histéresis), en metros
    MARGEN_HISTERESIS = 0.05

    def __init__(self, carpeta="datos", prefijo="corrida"):
        os.makedirs(carpeta, exist_ok=True)
        nombre = time.strftime(f"{prefijo}_%Y%m%d_%H%M%S.csv")
        self.ruta = os.path.join(carpeta, nombre)

        self.archivo = open(self.ruta, "w", newline="")
        self.writer = csv.DictWriter(self.archivo, fieldnames=self.COLUMNAS)
        self.writer.writeheader()

        self.t0 = time.time()
        self._filas = 0

        # Conteo de alcances del atacante al protegido
        self.n_alcances = 0
        self.en_contacto = False

    def _escribir(self, fila):
        fila["t"] = round(time.time() - self.t0, 4)
        self.writer.writerow({c: fila.get(c, "") for c in self.COLUMNAS})
        self._filas += 1
        # Vaciar el buffer cada cierto número de filas
        if self._filas % 20 == 0:
            self.archivo.flush()

    def registrar_control(self, p_prot, p_atac, p_def, objetivo,
                          cmd_atac, cmd_def, dist_seg_atac, enviado):
        """
        p_*           : dict con x, y, theta
        objetivo      : (x, y) punto medio atacante-protegido
        cmd_*         : (v, w, vr, vl)
        dist_seg_atac : distancia de seguridad del atacante (atacante.dist_seguridad)
        """
        x_obj, y_obj = objetivo

        # Defensor -> punto medio
        ex = x_obj - p_def["x"]
        ey = y_obj - p_def["y"]
        err_obj_theta = _wrap(np.arctan2(ey, ex) - p_def["theta"])

        # Atacante -> protegido
        dxa = p_prot["x"] - p_atac["x"]
        dya = p_prot["y"] - p_atac["y"]
        d_ap = np.hypot(dxa, dya)
        err_atac_theta = _wrap(np.arctan2(dya, dxa) - p_atac["theta"])

        # --- Detección de alcance (flanco de subida con histéresis) ---
        evento_alcance = 0
        if not self.en_contacto and d_ap < dist_seg_atac:
            # Empieza la repulsión: el atacante alcanzó al protegido
            self.en_contacto = True
            self.n_alcances += 1
            evento_alcance = 1
        elif self.en_contacto and d_ap > dist_seg_atac + self.MARGEN_HISTERESIS:
            # Ya se alejó lo suficiente: se rearma la detección
            self.en_contacto = False

        fila = {
            "estado": "control", "enviado": int(enviado),
            "x_prot": p_prot["x"], "y_prot": p_prot["y"], "th_prot": p_prot["theta"],
            "x_atac": p_atac["x"], "y_atac": p_atac["y"], "th_atac": p_atac["theta"],
            "x_def": p_def["x"], "y_def": p_def["y"], "th_def": p_def["theta"],
            "x_obj": x_obj, "y_obj": y_obj,
            "err_obj_x": ex, "err_obj_y": ey,
            "err_obj_dist": np.hypot(ex, ey), "err_obj_theta": err_obj_theta,
            "err_atac_dist": d_ap - dist_seg_atac, "err_atac_theta": err_atac_theta,
            "d_atac_prot": d_ap,
            "d_def_prot": np.hypot(p_def["x"] - p_prot["x"], p_def["y"] - p_prot["y"]),
            "d_def_atac": np.hypot(p_def["x"] - p_atac["x"], p_def["y"] - p_atac["y"]),
            "v_atac": cmd_atac[0], "w_atac": cmd_atac[1],
            "vr_atac": cmd_atac[2], "vl_atac": cmd_atac[3],
            "v_def": cmd_def[0], "w_def": cmd_def[1],
            "vr_def": cmd_def[2], "vl_def": cmd_def[3],
            "en_contacto": int(self.en_contacto),
            "evento_alcance": evento_alcance,
            "n_alcances": self.n_alcances,
        }
        self._escribir(fila)

    def registrar_perdida(self):
        """Falta algún ArUco: se registra solo el tiempo, el estado y el conteo."""
        self._escribir({"estado": "perdido", "enviado": 0,
                        "n_alcances": self.n_alcances})

    def cerrar(self):
        self.archivo.flush()
        self.archivo.close()
        print(f"Datos guardados en: {self.ruta}")
        print(f"Alcances del atacante: {self.n_alcances}")
