import os
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd

URL_GTFS_POR_DEFECTO = (
    None  # Pon aquí la URL directa del .zip GTFS si disponéis de ella
)


def asegurar_dataset_gtfs(
    ruta_zip="google_transit.zip", url=None, forzar_descarga=False
):
    if os.path.exists(ruta_zip) and not forzar_descarga:
        if zipfile.is_zipfile(ruta_zip):
            print(f"Usando dataset local existente: {ruta_zip}")
            return ruta_zip
        print(
            f"El archivo {ruta_zip} existe pero no es un ZIP válido. Se intentará descargar."
        )

    url_efectiva = url or URL_GTFS_POR_DEFECTO
    if not url_efectiva:
        raise FileNotFoundError(
            f"No se encontró {ruta_zip} y no hay URL configurada para descargarlo."
        )

    print(f"Descargando dataset desde {url_efectiva} ...")
    req = urllib.request.Request(url_efectiva, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp, open(
        ruta_zip, "wb"
    ) as out:
        out.write(resp.read())

    if not zipfile.is_zipfile(ruta_zip):
        raise ValueError(
            "El archivo descargado no es un ZIP válido (revisa si la URL requiere sesión o descarga directa)."
        )

    print(f"Dataset descargado correctamente en: {ruta_zip}")
    return ruta_zip


def extraer_gtfs(ruta_zip, carpeta_destino="gtfs_extraido"):
    os.makedirs(carpeta_destino, exist_ok=True)
    with zipfile.ZipFile(ruta_zip, "r") as zf:
        destino = Path(carpeta_destino).resolve()
        for miembro in zf.infolist():
            ruta_salida = (destino / miembro.filename).resolve()
            if destino not in ruta_salida.parents and ruta_salida != destino:
                raise ValueError(
                    f"Entrada insegura en el ZIP: {miembro.filename}"
                )
        zf.extractall(destino)
    print(f"Archivos GTFS extraídos en: {carpeta_destino}")
    return carpeta_destino


def _segundos_hora(hora):
    """Convierte una hora GTFS (puede ser >23:59:59) a segundos."""
    if hora is None or pd.isna(hora):
        return None
    partes = str(hora).strip().split(":")
    if len(partes) != 3:
        return None
    try:
        horas, minutos, segundos = (int(partes[0]), int(partes[1]), int(partes[2]))
    except ValueError:
        return None
    return horas * 3600 + minutos * 60 + segundos


def leer_gtfs(carpeta_gtfs):
    """Carga las tablas necesarias del GTFS desde una carpeta extraida."""
    ruta_stops = os.path.join(carpeta_gtfs, "stops.txt")
    ruta_stop_times = os.path.join(carpeta_gtfs, "stop_times.txt")

    for ruta in (ruta_stops, ruta_stop_times):
        if not os.path.isfile(ruta):
            raise FileNotFoundError(
                f"Falta el archivo GTFS requerido: {ruta}"
            )

    stops = pd.read_csv(
        ruta_stops,
        dtype={"stop_id": str},
        usecols=["stop_id", "stop_name", "stop_lat", "stop_lon"],
    )
    stop_times = pd.read_csv(
        ruta_stop_times,
        dtype={"trip_id": str, "stop_id": str},
        usecols=["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"],
    )
    return stops, stop_times


def construir_grafos(stops, stop_times, salida_nodos="nodos.csv",
                    salida_min="grafo_min.txt",
                    salida_media="grafo_media.txt"):
    """Construye nodos.csv y dos grafos dirigidos con pesos minimos y medios."""
    stops = stops.drop_duplicates("stop_id").copy()
    stops["node_id"] = range(len(stops))
    id_a_nodo = dict(zip(stops["stop_id"], stops["node_id"]))

    stops_a_guardar = stops[
        ["node_id", "stop_id", "stop_name", "stop_lat", "stop_lon"]
    ].copy()
    stops_a_guardar.to_csv(salida_nodos, index=False)

    stop_times = stop_times[
        stop_times["stop_id"].isin(id_a_nodo)
    ].copy()
    stop_times = stop_times.sort_values(
        ["trip_id", "stop_sequence"],
        kind="stable",
    )

    aristas_min = {}
    aristas_media = defaultdict(list)

    for _, viaje in stop_times.groupby("trip_id", sort=False):
        filas = list(viaje.itertuples(index=False))
        for anterior, siguiente in zip(filas, filas[1:]):
            origen = id_a_nodo.get(anterior.stop_id)
            destino = id_a_nodo.get(siguiente.stop_id)
            if origen is None or destino is None or origen == destino:
                continue

            salida = (
                _segundos_hora(anterior.departure_time)
                if pd.notna(anterior.departure_time)
                else _segundos_hora(anterior.arrival_time)
            )
            llegada = (
                _segundos_hora(siguiente.arrival_time)
                if pd.notna(siguiente.arrival_time)
                else _segundos_hora(siguiente.departure_time)
            )
            if salida is None or llegada is None:
                continue

            duracion = (llegada - salida) / 60.0
            if duracion < 0:
                continue

            clave = (origen, destino)
            aristas_media[clave].append(duracion)
            if clave not in aristas_min or duracion < aristas_min[clave]:
                aristas_min[clave] = duracion

    num_nodos = len(stops)

    def escribir_grafo(ruta, pesos):
        num_aristas = len(pesos)
        with open(ruta, "w", encoding="utf-8") as salida:
            salida.write(f"{num_nodos} {num_aristas}\n")
            for (origen, destino), peso in sorted(pesos.items()):
                salida.write(f"{origen} {destino} {peso:.6f}\n")

    pesos_media = {
        clave: sum(duraciones) / len(duraciones)
        for clave, duraciones in aristas_media.items()
    }
    escribir_grafo(salida_min, aristas_min)
    escribir_grafo(salida_media, pesos_media)

    print(
        f"Preparados {num_nodos} nodos y {len(aristas_min)} aristas "
        f"(directas) en los grafos."
    )
    print(f"Generados: {salida_nodos}, {salida_min}, {salida_media}")


def preparar_todo(ruta_zip="google_transit.zip",
                 url=None,
                 carpeta_destino="gtfs_extraido",
                 forzar_descarga=False):
    ruta_zip = asegurar_dataset_gtfs(
        ruta_zip=ruta_zip,
        url=url,
        forzar_descarga=forzar_descarga,
    )
    carpeta = extraer_gtfs(ruta_zip, carpeta_destino)
    stops, stop_times = leer_gtfs(carpeta)
    construir_grafos(stops, stop_times)
    return ruta_zip, carpeta


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Abre el dataset GTFS y genera los CSV y grafos para Dijkstra."
    )
    parser.add_argument("--zip", default="google_transit.zip", help="Ruta al ZIP GTFS")
    parser.add_argument("--extraer-en", default="gtfs_extraido", help="Carpeta de extracción")
    parser.add_argument("--url", default=None, help="URL directa opcional del ZIP")
    parser.add_argument("--forzar-descarga", action="store_true")
    args = parser.parse_args()

    preparar_todo(
        ruta_zip=args.zip,
        url=args.url,
        carpeta_destino=args.extraer_en,
        forzar_descarga=args.forzar_descarga,
    )


if __name__ == "__main__":
    main()