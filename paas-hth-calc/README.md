# HTH Calc (PaaS · AWS Elastic Beanstalk)

Cotizador de renta de autos con reglas ficticias. Es la **Actividad B** de la práctica: una app pequeña e
independiente del SaaS (HTH Car Rent), sin login, sin base de datos y sin datos personales.

## Qué hace

| Ruta | Método | Descripción |
|---|---|---|
| `/` | GET | Formulario de cotización con la versión visible |
| `/cotizar` | POST | Valida y calcula desde el formulario |
| `/api/cotizar?dias=8&km=1500` | GET | La misma operación en JSON, para pruebas repetibles |
| `/health` | GET | Responde `200 {"status":"ok"}` sin revelar configuración |

**Reglas de v1:** costo = días × $2,500 MXN. Días de 1 a 30, kilometraje de 0 a 20,000. Una entrada inválida
devuelve 400 con mensajes claros.

**Registros:** cada petición se registra con `request_id`, método, ruta, estado, duración y versión, sin
parámetros ni encabezados. En Elastic Beanstalk aparecen en `/var/log/web.stdout.log`. La respuesta lleva el
encabezado `X-Request-ID` para rastrear una petición (P10).

## Probar en tu PC

```powershell
cd paas-hth-calc
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python application.py
```

Abre http://127.0.0.1:5000 y http://127.0.0.1:5000/health.

## Desplegar en Elastic Beanstalk

1. Empaqueta la versión: `.\scripts\empaquetar.ps1 v1` → crea `hth-calc-v1.zip`.
2. Consola de Elastic Beanstalk (us-east-2) → **Crear aplicación** `hth-calc`.
3. Entorno web: plataforma **Python** (Amazon Linux 2023), **instancia única**, rol de servicio y perfil de
   instancia, código = `hth-calc-v1.zip` con etiqueta de versión `v1`.
4. Antes de crear: revisa los recursos y el costo estimado (captura).
5. Restringe el acceso: en el grupo de seguridad del entorno, el puerto 80 solo desde tu IP.

## Versiones

| Versión | Cambio | Caso de prueba: 8 días, 1,500 km |
|---|---|---|
| v1 | costo = días × $2,500 | $20,000.00 |
| v2 | + 150 km incluidos por día; cada km excedido cuesta $10 | $20,000 + 300 km × $10 = $23,000.00 |

Para restaurar v1: consola de Elastic Beanstalk → **Versiones de la aplicación** → `v1` → **Implementar**.

## Scripts de evidencia

- `scripts\disponibilidad.ps1 -Url <URL> -N 20`: porcentaje de respuestas 200 de `/health`.
- `scripts\medir_recuperacion.ps1 -Url <URL> -Version v1`: tiempo hasta que v1 vuelve a responder (P09).
  Inícialo justo al darle **Implementar**.

## Configuración

No usa secretos ni variables de entorno. Todo lo necesario para desplegar está en este directorio.
