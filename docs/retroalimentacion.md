# Retroalimentación y seguimiento

El registro recoge hallazgos comprobados en el repositorio. Las observaciones docentes de las Entregas I y II se incorporarán cuando el equipo tenga acceso a ellas.

| ID y observación | Cambio y evidencia | Estado |
| --- | --- | --- |
| QA-01. En T28 falló la primera consulta tras reiniciar PostgreSQL con la API en ejecución. | `58f610a` comprueba el estado de la conexión al recuperarla del pool. `tests/integration/test_reconexion.py` termina una conexión del pool y verifica una consulta con otra conexión. | Fallo reproducido antes del cambio y prueba aprobada después. [Evidencia histórica](../tests_manual/evidencias.md#observación-adicional-t28--reconexión-con-api-abierta-fallida). |

La prueba histórica de contrato conserva las 21 operaciones de negocio. La nueva suite utiliza PostgreSQL migrado, Mailpit y solicitudes HTTP contra Uvicorn. Los resultados de la revisión evaluada se obtienen según la [guía de pruebas](pruebas-finales.md).
