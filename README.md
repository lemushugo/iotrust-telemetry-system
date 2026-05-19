# IoTRust: Sistema de Telemetría IoT Espacial y Auditoría Forense en la Nube

Este repositorio contiene el ecosistema de software e infraestructura como servicio desarrollado para el proyecto de tesis **IoTRust** (Maestría en TICs - USAC). El sistema implementa un control automatizado de geocercas perimetrales y análisis espacial en tiempo real para dispositivos de campo utilizando servicios nativos de AWS y capacidades Geoespaciales.

---

## Arquitectura General del Sistema

El proyecto está diseñado bajo un enfoque Serverless de alta disponibilidad, estructurado en tres componentes principales:

### 1. Capa de Visualización (Front-end)
* **Tecnología:** HTML5, CSS3, JavaScript Asíncrono (Fetch API) y **Leaflet.js**.
* **Funcionalidad:** Renderizado dinámico sobre capas de OpenStreetMap. Cuenta con un motor reactivo de *Live Tracking* con refresco automático cada 10 segundos y cálculo dinámico de encuadre espacial (`fitBounds`).
* **Lógica Visual:** Clasificación cromática de marcadores (Verde: Dentro de zona autorizada en Campus USAC | Rojo: Alerta de desvío fuera de ruta).

### 2. Capa de Ingesta y Seguridad (Backend Processor)
* **Tecnología:** AWS Lambda (`fn-tesis-iotrust-processor`), AWS Secrets Manager, PostgreSQL Native Client.
* **Seguridad (ISO 27001):** Validación perimetral estricta en cabeceras mediante tokens criptográficos y extracción dinámica de credenciales en memoria para mitigar riesgos de contraseñas embebidas en el código.

### 3. Capa de Exposición Analítica (Backend Reader)
* **Tecnología:** AWS API Gateway (REST API), AWS Lambda (`fn-tesis-iotrust-reader`) optimizada con `pg8000`.
* **Motor Espacial:** Consultas analíticas avanzadas integrando PostGIS en una base de datos relacional Aurora PostgreSQL, aislando los datos redundantes y extrayendo únicamente el último estado vectorial (`MAX(created_at)`) de forma eficiente.

---

## Estructura del Repositorio

* `/frontend`: Contiene la interfaz interactiva del mapa del despachador (`index.html`).
* `/backend-reader`: Código fuente de la función Lambda de lectura optimizada y API Gateway Proxy Integration.
* `/backend-processor`: Código fuente encargado de procesar, auditar y validar espacialmente las tramas entrantes de los dispositivos IoT.

---
**Desarrollado por:** Hugo Lemus  
**Institución:** Universidad de San Carlos de Guatemala (USAC)  
**Año:** 2026
