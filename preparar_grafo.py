import os
import urllib.request
import zipfile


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

    if not url:
        if os.path.exists(ruta_zip):
            return ruta_zip
        raise FileNotFoundError(
            f"No se encontró {ruta_zip} y no se proporcionó una URL de descarga."
        )

    print(f"Descargando dataset desde {url} ...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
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
