from flask import Flask, render_template, request, send_from_directory
import os
import pandas as pd
from scraper_onpe import consultar_dni_onpe

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/procesar", methods=["POST"])
def procesar():
    if "archivo" not in request.files:
        return render_template("index.html", mensaje="No se envió ningún archivo.")

    archivo = request.files["archivo"]

    if archivo.filename == "":
        return render_template("index.html", mensaje="No seleccionaste ningún archivo.")

    ruta_entrada = os.path.join(UPLOAD_FOLDER, archivo.filename)
    archivo.save(ruta_entrada)

    try:
        df = pd.read_excel(ruta_entrada)

        if "dni" not in df.columns:
            return render_template(
                "index.html",
                mensaje="El Excel debe tener una columna llamada 'dni'."
            )

        resultados = []

        for _, fila in df.iterrows():
            dni = str(fila["dni"]).strip()

            if dni.endswith(".0"):
                dni = dni[:-2]

            if not dni.isdigit() or len(dni) != 8:
                resultados.append({
                    "dni": dni,
                    "estado_miembro_mesa": "",
                    "nombres_apellidos": "",
                    "region": "",
                    "provincia": "",
                    "distrito": "",
                    "ubicacion": "",
                    "local_votacion": "",
                    "direccion_local": "",
                    "numero_mesa": "",
                    "numero_orden": "",
                    "pabellon": "",
                    "piso": "",
                    "aula": "",
                    "observacion": "DNI inválido"
                })
                continue

            data = consultar_dni_onpe(dni)
            resultados.append(data)

        df_resultado = pd.DataFrame(resultados)

        columnas_ordenadas = [
            "dni",
            "estado_miembro_mesa",
            "nombres_apellidos",
            "region",
            "provincia",
            "distrito",
            "ubicacion",
            "local_votacion",
            "direccion_local",
            "numero_mesa",
            "numero_orden",
            "pabellon",
            "piso",
            "aula",
            "observacion"
        ]

        df_resultado = df_resultado[columnas_ordenadas]

        nombre_salida = "resultado_consulta_onpe.xlsx"
        ruta_salida = os.path.join(OUTPUT_FOLDER, nombre_salida)
        df_resultado.to_excel(ruta_salida, index=False)

        return render_template(
            "index.html",
            mensaje="Proceso completado correctamente.",
            archivo_salida=nombre_salida
        )

    except Exception as e:
        return render_template("index.html", mensaje=f"Error al procesar: {str(e)}")


@app.route("/descargar/<nombre_archivo>")
def descargar(nombre_archivo):
    return send_from_directory(OUTPUT_FOLDER, nombre_archivo, as_attachment=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)