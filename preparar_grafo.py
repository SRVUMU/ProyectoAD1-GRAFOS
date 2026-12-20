import os
import urllib.request
import zipfile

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
        zf.extractall(carpeta_destino)
    print(f"Archivos GTFS extraídos en: {carpeta_destino}")
    return carpeta_destino
