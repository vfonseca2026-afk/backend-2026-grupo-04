# Autenticación, recuperación y permisos

```mermaid
erDiagram
    USUARIOS ||--o| CUENTAS : tiene
    CUENTAS ||--o{ REFRESH_TOKENS : abre
    USUARIOS ||--o{ RESENAS : publica
```

La identidad de acceso vive en `cuentas`. El registro crea un perfil de negocio en `usuarios` y una cuenta en una transacción. Los perfiles históricos se conservan. Editar el correo del perfil mantiene el identificador de acceso original.

| Operación | Acceso |
| --- | --- |
| Consultar géneros, catálogo y reseñas | Público |
| Modificar géneros o películas y gestionar perfiles en `/usuarios` | Administrador |
| Publicar, editar o eliminar reseñas | Autor o administrador |
| `POST /auth/registro` | Público. Correo único, contraseña de 12 a 128 caracteres, rol miembro |
| `POST /auth/login` | Correo y contraseña. Cinco fallos bloquean la cuenta 15 minutos |
| `GET /auth/me` | Bearer de una cuenta activa |
| `POST /auth/refresh` y `POST /auth/logout` | Cookie y origen permitido |
| `POST /auth/recuperacion` | Respuesta genérica. Envía un JWT por SMTP al correo registrado |
| `POST /auth/restablecer` | JWT de recuperación y contraseña nueva |

Para la demostración registra dos cuentas en Swagger. Promueve una con `docker compose run --rm api python -m app.administrar_cuenta ID admin`. Los perfiles sembrados no tienen credenciales.

Login, renovación y logout exigen un `Origin` exacto de `CORS_ORIGINS`. En Postman agrega el encabezado y conserva la cookie. En navegador la interfaz y la API deben estar en el mismo sitio para `SameSite=Strict`. La cookie es `HttpOnly` y en HTTPS se usa `COOKIE_SECURE=true`. Los errores 401 indican credencial ausente o inválida y los 403 indican falta de permiso u origen no autorizado.

El access dura 15 minutos y viaja como Bearer. Se verifican algoritmo, firma, emisor, sujeto, caducidad, propósito y versión. El refresh opaco se guarda por huella SHA-256. Se rota al usarlo y vence siete días después del login. Reutilizar un refresh anterior revoca su familia. El logout revoca la familia y el access conserva su vencimiento normal. Recuperar una cuenta invalida ambos.

La recuperación entrega un JWT de propósito `reset` válido por 15 minutos y limita solicitudes a una por minuto por cuenta. El sujeto validado determina la cuenta. Restablecer consume el identificador único, cambia el hash Argon2id, incrementa la versión y revoca los refresh en la misma transacción.

El router y los DTO viven en `presentation/`. Los servicios `auth_service.py` y `recuperacion_service.py` coordinan los casos. `domain/auth.py` resuelve permisos. `infrastructure/security/` encapsula Argon2id, JWT y SMTP. El repositorio persiste las cuentas y sesiones. El transporte por cookie se maneja en `presentation/security/sesion_http.py`.


## Prueba visual desde el navegador

Abre la ruta /cuenta en el mismo origen que la API. La pantalla usa las rutas de
registro, login, consulta de identidad, logout y recuperación descritas arriba.
Para probar el cambio, crea una cuenta de demostración, solicita el código desde
«Olvidé mi contraseña» y búscalo en el Mailpit del entorno. Pégalo en el
formulario de nueva contraseña. Prueba el ingreso con la clave anterior y luego
con la nueva. También puedes abrir de nuevo «Ya tengo un código» para comprobar
que el código consumido se rechaza.
