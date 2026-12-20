import argparse
import itertools
import os
import re
import subprocess
import matplotlib.pyplot as plt
import pandas as pd

BINARIO = "./dijkstra.exe"

CAPITALES_PROVINCIA = [
    "MADRID",
    "BARCELONA",
    "VALENCIA",
    "SEVILLA",
    "ZARAGOZA",
    "MALAGA",
    "MURCIA",
    "PALMA",
    "LAS PALMAS",
    "BILBAO",
    "ALICANTE",
    "CORDOBA",
    "VALLADOLID",
    "VIGO",
    "GIJON",
    "HOSPITALET",
    "A CORUNA",
    "GRANADA",
    "ELCHE",
    "OVIEDO",
    "SANTA CRUZ DE TENERIFE",
    "BADALONA",
    "CARTAGENA",
    "TERRASSA",
    "JEREZ",
    "SABADELL",
    "MOSTOLES",
    "ALCALA DE HENARES",
    "PAMPLONA",
    "FUENLABRADA",
    "ALMERIA",
    "LEGANES",
    "SAN SEBASTIAN",
    "BURGOS",
    "SANTANDER",
    "CASTELLON",
    "ALBACETE",
    "GETAFE",
    "ALCORCON",
    "LOGROÑO",
    "BADAJOZ",
    "SALAMANCA",
    "HUELVA",
    "LERIDA",
    "MARBELLA",
    "TARRAGONA",
    "LEON",
    "CADIZ",
    "JAEN",
    "OURENSE",
    "LUGO",
    "GIRONA",
    "SANTIAGO",
    "CACERES",
    "MELILLA",
    "CEUTA",
    "TOLEDO",
    "GUADALAJARA",
    "CUENCA",
    "CIUDAD REAL",
    "SEGOVIA",
    "AVILA",
    "SORIA",
    "HUESCA",
    "TERUEL",
    "PALENCIA",
    "ZAMORA",
    "VITORIA",
]

PARES_MANUALES = [
    (0, 1),
    (0, 2),
    (1, 2),
]


def buscar_estaciones(termino):
    nodos = pd.read_csv("nodos.csv")
    mask = nodos["stop_name"].astype(str).str.contains(termino, case=False, na=False)
    matches = nodos.loc[mask, ["node_id", "stop_id", "stop_name"]]
    if matches.empty:
        print(f"No se encontraron estaciones con '{termino}'.")
    else:
        print(matches.head(25).to_string(index=False))


def seleccionar_capitales(nodos, capitales, por_capital=1):
    seleccionados = []
    vistos = set()

    for cap in capitales:
        cap_norm = (
            cap.upper()
            .replace("Á", "A")
            .replace("É", "E")
            .replace("Í", "I")
            .replace("Ó", "O")
            .replace("Ú", "U")
        )
        nombres_norm = (
            nodos["stop_name"]
            .astype(str)
            .str.upper()
            .str.replace("Á", "A", regex=False)
            .str.replace("É", "E", regex=False)
            .str.replace("Í", "I", regex=False)
            .str.replace("Ó", "O", regex=False)
            .str.replace("Ú", "U", regex=False)
        )

        candidatos = nodos[nombres_norm.str.startswith(cap_norm, na=False)]
        if candidatos.empty:
            candidatos = nodos[nombres_norm.str.contains(cap_norm, na=False)]

        cont = 0
        for fila in candidatos.itertuples(index=False):
            nid = int(fila.node_id)
            if nid not in vistos:
                vistos.add(nid)
                seleccionados.append((cap, nid, fila.stop_name))
                cont += 1
                if cont >= por_capital:
                    break

    return seleccionados


def ejecutar_dijkstra(grafo_path, origen, destino):
    res = subprocess.run(
        [BINARIO, grafo_path, str(origen), str(destino), "nodos.csv"],
        capture_output=True,
        text=True,
        check=True,
    )
    out = res.stdout
    sin_camino = "No existe camino" in out

    m_tiempo = re.search(r"Tiempo minimo acumulado:\s*([\d.]+)", out)
    m_paradas = re.search(r"Paradas en el camino:\s*(\d+)", out)
    m_nodos = re.search(r"Nodos extraidos de PQ:\s*(\d+)", out)
    m_ms = re.search(r"Tiempo ejecucion Dijkstra:\s*([\d.]+)", out)

    return {
        "conectado": not sin_camino,
        "tiempo_min": float(m_tiempo.group(1)) if m_tiempo else None,
        "paradas": int(m_paradas.group(1)) if m_paradas else None,
        "nodos_pq": int(m_nodos.group(1)) if m_nodos else None,
        "ms": float(m_ms.group(1)) if m_ms else None,
    }


def imprimir_tabla_bonita(df):
    if df.empty:
        print("No hay resultados para mostrar.")
        return

    filas_bonitas = []
    for r in df.itertuples(index=False):
        trayecto_corto = str(r.trayecto)
        if len(trayecto_corto) > 28:
            trayecto_corto = trayecto_corto[:25] + "..."

        min_str = f"{r.min_dur_total:.1f}" if pd.notna(r.min_dur_total) else "-"
        med_str = f"{r.media_dur_total:.2f}" if pd.notna(r.media_dur_total) else "-"
        dif_str = f"+{r.dif_media_min:.2f}" if pd.notna(r.dif_media_min) else "-"
        par_str = (
            f"{int(r.paradas_min)}/{int(r.paradas_media)}"
            if pd.notna(r.paradas_min) and pd.notna(r.paradas_media)
            else "-/-"
        )
        nod_str = (
            f"{int(r.nodos_min)}/{int(r.nodos_media)}"
            if pd.notna(r.nodos_min) and pd.notna(r.nodos_media)
            else "-/-"
        )
        ms_str = (
            f"{r.ms_min:.2f}/{r.ms_media:.2f}"
            if pd.notna(r.ms_min) and pd.notna(r.ms_media)
            else "-/-"
        )
        ok_str = "SI" if r.conectado_min else "NO"

        filas_bonitas.append([
            f"{int(r.origen_id)}->{int(r.destino_id)}",
            trayecto_corto,
            ok_str,
            min_str,
            med_str,
            dif_str,
            par_str,
            nod_str,
            ms_str,
        ])

    cabeceras = [
        "IDs",
        "Trayecto (Origen -> Destino)",
        "Ruta",
        "Min(m)",
        "Med(m)",
        "Dif(m)",
        "Par M/A",
        "Nod M/A",
        "ms M/A",
    ]

    anchos = [len(h) for h in cabeceras]
    for fila in filas_bonitas:
        for i, val in enumerate(fila):
            anchos[i] = max(anchos[i], len(str(val)))

    def fmt_fila(vals):
        celdas = []
        for i, val in enumerate(vals):
            s = str(val)
            if i in (0, 2, 6, 7):
                celdas.append(s.center(anchos[i]))
            elif i == 1:
                celdas.append(s.ljust(anchos[i]))
            else:
                celdas.append(s.rjust(anchos[i]))
        return "│ " + " │ ".join(celdas) + " │"

    top = "┌─" + "─┬─".join("─" * w for w in anchos) + "─┐"
    sep = "├─" + "─┼─".join("─" * w for w in anchos) + "─┤"
    bot = "└─" + "─┴─".join("─" * w for w in anchos) + "─┘"

    print()
    print(top)
    print(fmt_fila(cabeceras))
    print(sep)
    for fila in filas_bonitas:
        print(fmt_fila(fila))
    print(bot)
    print("Leyenda: Min/Med/Dif = duracion min, media y diferencia en minutos | Par/Nod/ms M/A = grafo min / media")
    print()


def main():
    parser = argparse.ArgumentParser(description="Ejecuta experimentos con Dijkstra")
    parser.add_argument("--buscar", type=str, help="Busca estaciones en nodos.csv")
    parser.add_argument(
        "--capitales",
        action="store_true",
        help="Genera y prueba combinaciones entre capitales de provincia encontradas",
    )
    parser.add_argument(
        "--ambos-sentidos",
        action="store_true",
        help="Con --capitales, prueba ida y vuelta (A->B y B->A)",
    )
    parser.add_argument(
        "--limite-pares",
        type=int,
        default=25,
        help="Máximo de pares de capitales a evaluar (por defecto: 25)",
    )
    args = parser.parse_args()

    if args.buscar:
        buscar_estaciones(args.buscar)
        return

    if not os.path.exists(BINARIO):
        raise FileNotFoundError(
            f"No existe {BINARIO}. Compila antes con: g++ -O2 -std=c++17 dijkstra.cpp -o dijkstra.exe"
        )

    nodos = pd.read_csv("nodos.csv")
    id_a_nombre = dict(zip(nodos["node_id"], nodos["stop_name"]))

    if args.capitales:
        caps_halladas = seleccionar_capitales(nodos, CAPITALES_PROVINCIA, por_capital=1)
        print(f"Capitales/estaciones encontradas en nodos.csv: {len(caps_halladas)}")
        for cap, nid, sname in caps_halladas[:15]:
            print(f"  - {cap}: [{nid}] {sname}")

        ids_caps = [nid for _, nid, _ in caps_halladas]
        if args.ambos_sentidos:
            pares_candidatos = list(itertools.permutations(ids_caps, 2))
        else:
            pares_candidatos = list(itertools.combinations(ids_caps, 2))

        pares_a_probar = pares_candidatos[: args.limite_pares]
        salida_csv = "resultados_capitales.csv"
        salida_png = "comparacion_capitales.png"
        titulo_grafica = "Duración total entre estaciones de capitales (Dijkstra)"
    else:
        pares_a_probar = PARES_MANUALES
        salida_csv = "resultados_experimentos.csv"
        salida_png = "comparacion_tiempos.png"
        titulo_grafica = "Comparación de duración total por trayecto (Dijkstra)"

    filas = []
    for o, d in pares_a_probar:
        r_min = ejecutar_dijkstra("grafo_min.txt", o, d)
        r_med = ejecutar_dijkstra("grafo_media.txt", o, d)
        etiqueta = f"{str(id_a_nombre.get(o, o))[:14]} -> {str(id_a_nombre.get(d, d))[:14]}"
        dif_dur = (
            round(r_med["tiempo_min"] - r_min["tiempo_min"], 2)
            if r_min["tiempo_min"] is not None and r_med["tiempo_min"] is not None
            else None
        )
        filas.append({
            "origen_id": o,
            "destino_id": d,
            "trayecto": etiqueta,
            "conectado_min": r_min["conectado"],
            "min_dur_total": r_min["tiempo_min"],
            "media_dur_total": r_med["tiempo_min"],
            "dif_media_min": dif_dur,
            "paradas_min": r_min["paradas"],
            "paradas_media": r_med["paradas"],
            "nodos_min": r_min["nodos_pq"],
            "nodos_media": r_med["nodos_pq"],
            "ms_min": r_min["ms"],
            "ms_media": r_med["ms"],
        })

    df = pd.DataFrame(filas)
    df.to_csv(salida_csv, index=False)
    imprimir_tabla_bonita(df)

    df_plot = df.dropna(subset=["min_dur_total", "media_dur_total"])
    if df_plot.empty:
        print("Ningún par tiene ruta conectada en los pares evaluados.")
        return

    ax = df_plot.plot(
        x="trayecto",
        y=["min_dur_total", "media_dur_total"],
        kind="bar",
        figsize=(11, 5),
    )
    ax.set_title(titulo_grafica)
    ax.set_ylabel("Tiempo (minutos)")
    ax.set_xlabel("Trayecto (Origen -> Destino)")
    ax.legend(["Peso: duración mínima", "Peso: duración media"])
    plt.xticks(rotation=25, ha="right")
    plt.tight_layout()
    plt.savefig(salida_png, dpi=200)
    print(f"Guardados: {salida_csv} y {salida_png}")


if __name__ == "__main__":
    main()
