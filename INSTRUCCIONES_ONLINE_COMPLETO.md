# Estado de Pago Online - Paquete base para varios PC

Este paquete deja listo el **servidor online** para que el programa Estado de Pago pueda compartir datos entre computadores con distintas redes de internet.

## Qué debes comprar o crear

1. Un servidor cloud con PostgreSQL. Recomendado: Render o Railway.
2. Dominio opcional, por ejemplo `estadopago.cl`, comprado en NIC Chile.
3. Una clave API privada para conectar los PC.

## Instalación recomendada en Render

1. Crear cuenta en Render.
2. Crear un nuevo Web Service desde este backend.
3. Crear una base PostgreSQL.
4. Configurar variables:
   - `DATABASE_URL`: connection string de PostgreSQL.
   - `API_KEY`: clave larga privada, ejemplo `Tesoro_2026_Clave_Segura_123`.
5. Deploy.
6. Probar en navegador: `https://TU-SERVIDOR.onrender.com/health`.

## Configurar cada PC

1. Copiar la carpeta `cliente_online` dentro de la carpeta del programa.
2. Editar `config_online.json`:
   - `api_url`: URL del servidor.
   - `api_key`: misma clave configurada en el servidor.
   - `client_id`: nombre de cada PC, ejemplo `PC-FAENA-01`.
3. Ejecutar `SINCRONIZAR_ESTADO_PAGO.bat`.

## Importante

Este paquete crea la base online y permite sincronizar los datos locales actuales. Para que el programa quede 100% en línea en tiempo real, el siguiente paso técnico es conectar los botones Guardar/Actualizar del programa directamente a la API, o ejecutar la sincronización automática cada ciertos minutos.

No uses Google Drive, Dropbox ni OneDrive para compartir los archivos `.db`, porque se pueden corromper si dos PC escriben al mismo tiempo.
