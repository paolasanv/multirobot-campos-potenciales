import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("../datos/prueba.csv")
df = df[df["estado"] == "control"]

plt.plot(df["x_def"], df["y_def"], label="defensor")
plt.plot(df["x_atac"], df["y_atac"], label="atacante")
plt.plot(df["x_prot"], df["y_prot"], label="protegido")
plt.axis("equal"); plt.legend(); plt.show()
