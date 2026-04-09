# Caso 2 - Consulta ONPE por Excel con Flask, Playwright y Docker

## Descripción del proyecto

Este proyecto permite cargar un archivo Excel con una lista de DNIs, consultar la página oficial de ONPE y generar un nuevo archivo Excel con la información obtenida de la consulta electoral.

La aplicación fue desarrollada con:

- Python
- Flask
- Playwright
- Pandas
- OpenPyXL
- Docker

## Objetivo

Automatizar la consulta de DNIs en el portal de ONPE para obtener información como:

- DNI
- Estado de miembro de mesa
- Nombres y apellidos
- Región
- Provincia
- Distrito
- Ubicación
- Local de votación
- Dirección del local
- Número de mesa
- Número de orden
- Pabellón
- Piso
- Aula
- Observación

## Estructura del proyecto

```bash
semana4_PC1/
│
├── app.py
├── scraper_onpe.py
├── requirements.txt
├── Dockerfile
├── Dockerfile.optimizado
├── Dockerfile.multistage
├── README.md
├── templates/
│   └── index.html
├── uploads/
├── outputs/
└── debug/