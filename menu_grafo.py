import os
import re
import subprocess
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
    "BILBAO",
    "ALICANTE",
    "CORDOBA",
    "VALLADOLID",
    "VIGO",
    "GIJON",
    "GRANADA",
    "OVIEDO",
    "CARTAGENA",
    "BADAJOZ",
    "CACERES",
    "TOLEDO",
    "LEON",
]


def buscar_estaciones(nodos, termino):
    mask = nodos["stop_name"].astype(str).str.contains(termino, case=False, na=False)
    matches = nodos.loc[mask, ["node_id", "stop_id", "stop_name"]]
    if matches.empty:
        print(f"\nNo se encontraron estaciones con '{termino}'.\n")
        return None
    print("\nEstaciones encontradas:")
    print(matches.head(20).to_string(index=False))
    print()
    return matches


def seleccionar_capitales(nodos, capitales):
    seleccionados = []
    vistos = set()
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

    for cap in capitales:
        cap_norm = (
            cap.upper()
            .replace("Á", "A")
            .replace("É", "E")
            .replace("Í", "I")
            .replace("Ó", "O")
            .replace("Ú", "U")
        )
        candidatos = nodos[nombres_norm.str.startswith(cap_norm, na=False)]
        if candidatos.empty:
            candidatos = nodos[nombres_norm.str.contains(cap_norm, na=False)]

        for fila in candidatos.itertuples(index=False):
            nid = int(fila.node_id)
            if nid not in vistos:
                vistos.add(nid)
                seleccionados.append((cap, nid, fila.stop_name))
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
    m_ruta = re.search(r"Ruta:\s*(.+)", out)

    return {
        "conectado": not sin_camino,
        "tiempo_min": float(m_tiempo.group(1)) if m_tiempo else None,
        "paradas": int(m_paradas.group(1)) if m_paradas else None,
        "nodos_pq": int(m_nodos.group(1)) if m_nodos else None,
        "ms": float(m_ms.group(1)) if m_ms else None,
        "ruta": m_ruta.group(1).strip() if m_ruta else "",
    }


def opcion_1_madrid_capitales(nodos):
    caps = seleccionar_capitales(nodos, CAPITALES_PROVINCIA)
    if not caps:
        print("\nNo se encontraron capitales en nodos.csv.\n")
        return

    origen_id = caps[0][1]
    print(f"\nCalculando rutas desde {caps[0][2]} [ID {origen_id}] hacia otras capitales...\n")
    print(f"{'Destino':<32} {'Min(m)':>8} {'Med(m)':>9} {'Par M/A':>9}")
    print("-" * 62)

    for cap, dest_id, sname in caps[1:]:
        r_min = ejecutar_dijkstra("grafo_min.txt", origen_id, dest_id)
        r_med = ejecutar_dijkstra("grafo_media.txt", origen_id, dest_id)
        nombre_corto = f"[{dest_id}] {sname}"[:31]
        if r_min["conectado"] and r_med["conectado"]:
            par_str = f"{r_min['paradas']}/{r_med['paradas']}"
            print(f"{nombre_corto:<32} {r_min['tiempo_min']:>8.1f} {r_med['tiempo_min']:>9.2f} {par_str:>9}")
        else:
            print(f"{nombre_corto:<32} {'---':>8} {'---':>9} {'---':>9}")
    print()


def pedir_id_estacion(nodos, etiqueta):
    while True:
        entrada = input(f"Introduce {etiqueta} (node_id numérico o parte del nombre): ").strip()
        if not entrada:
            continue
        if entrada.isdigit():
            nid = int(entrada)
            if 0 <= nid < len(nodos):
                return nid
            print(f"ID fuera de rango [0, {len(nodos) - 1}].")
        else:
            matches = buscar_estaciones(nodos, entrada)
            if matches is not None and not matches.empty:
                sel = input("Escribe el node_id elegido de la lista anterior: ").strip()
                if sel.isdigit() and int(sel) in set(matches["node_id"]):
                    return int(sel)
                print("Selección no válida.")


def opcion_2_ruta_personalizada(nodos):
    print("\n--- RUTA PERSONALIZADA ---")
    origen = pedir_id_estacion(nodos, "el ORIGEN")
    destino = pedir_id_estacion(nodos, "el DESTINO")

    r_min = ejecutar_dijkstra("grafo_min.txt", origen, destino)
    r_med = ejecutar_dijkstra("grafo_media.txt", origen, destino)

    print(f"\nOrigen:  [{origen}] {nodos.loc[nodos['node_id'] == origen, 'stop_name'].values[0]}")
    print(f"Destino: [{destino}] {nodos.loc[nodos['node_id'] == destino, 'stop_name'].values[0]}")

    if not r_min["conectado"]:
        print("No existe camino entre estas estaciones en el grafo.\n")
        return

    print(f"\n[Grafo duración mínima] Tiempo: {r_min['tiempo_min']:.2f} min | Paradas: {r_min['paradas']} | Nodos PQ: {r_min['nodos_pq']} | {r_min['ms']:.2f} ms")
    print(f"Ruta mínima: {r_min['ruta']}")
    print(f"\n[Grafo duración media]  Tiempo: {r_med['tiempo_min']:.2f} min | Paradas: {r_med['paradas']} | Nodos PQ: {r_med['nodos_pq']} | {r_med['ms']:.2f} ms")
    print(f"Ruta media:  {r_med['ruta']}\n")


def opcion_3_ida_y_vuelta(nodos):
    print("\n--- COMPARATIVA IDA Y VUELTA (GRAFO DIRIGIDO) ---")
    a = pedir_id_estacion(nodos, "la estación A")
    b = pedir_id_estacion(nodos, "la estación B")

    ida_min = ejecutar_dijkstra("grafo_min.txt", a, b)
    vuelta_min = ejecutar_dijkstra("grafo_min.txt", b, a)
    ida_med = ejecutar_dijkstra("grafo_media.txt", a, b)
    vuelta_med = ejecutar_dijkstra("grafo_media.txt", b, a)

    print("\nSentido A -> B:")
    if ida_min["conectado"]:
        print(f"  Mínima: {ida_min['tiempo_min']:.2f} min ({ida_min['paradas']} paradas) | Media: {ida_med['tiempo_min']:.2f} min ({ida_med['paradas']} paradas)")
    else:
        print("  Sin ruta conectada.")

    print("Sentido B -> A:")
    if vuelta_min["conectado"]:
        print(f"  Mínima: {vuelta_min['tiempo_min']:.2f} min ({vuelta_min['paradas']} paradas) | Media: {vuelta_med['tiempo_min']:.2f} min ({vuelta_med['paradas']} paradas)")
    else:
        print("  Sin ruta conectada.\n")
    print()


def main():
    if not os.path.exists(BINARIO):
        print(f"No se encontró {BINARIO}. Compila antes con: g++ -O2 -std=c++17 dijkstra.cpp -o dijkstra.exe")
        return
    if not os.path.exists("nodos.csv") or not os.path.exists("grafo_min.txt") or not os.path.exists("grafo_media.txt"):
        print("Faltan nodos.csv o grafos. Ejecuta antes: python preparar_grafo.py")
        return

    nodos = pd.read_csv("nodos.csv")

    while True:
        print("=" * 52)
        print("   MENÚ DE RUTAS FERROVIARIAS (RENFE - DIJKSTRA)")
        print("=" * 52)
        print("1. Tiempos mínimos y medios desde Madrid a capitales")
        print("2. Calcular ruta personalizada (Origen -> Destino)")
        print("3. Comparar ida y vuelta (A -> B y B -> A)")
        print("4. Buscar estación por nombre")
        print("0. Salir")
        opcion = input("Elige una opción: ").strip()

        if opcion == "1":
            opcion_1_madrid_capitales(nodos)
        elif opcion == "2":
            opcion_2_ruta_personalizada(nodos)
        elif opcion == "3":
            opcion_3_ida_y_vuelta(nodos)
        elif opcion == "4":
            termino = input("Texto a buscar: ").strip()
            if termino:
                buscar_estaciones(nodos, termino)
        elif opcion == "0":
            print("¡Hasta luego!")
            break
        else:
            print("Opción no válida, prueba de nuevo.\n")


if __name__ == "__main__":
    main()
