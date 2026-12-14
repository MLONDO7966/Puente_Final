# Puente · Plataforma web para la gestión y seguimiento de actividades pedagógicas en contextos hospitalarios

Proyecto de software — Universidad Iberoamericana.
Autora: Maria Isabel Londoño Alvarez (ID Banner 100175322).

## Contenido del repositorio

| Archivo | Descripción |
|---|---|
| `puente.py` | Implementación en **Python orientado a objetos** del modelo del sistema (clases Usuario, Nino, Autorizacion, Actividad, Participacion, Periodo, Bitacora y SistemaPuente). |
| `test_puente.py` | Pruebas automatizadas de los criterios de aceptación CA-01 a CA-14 (unittest). |
| `index.html` | Prototipo funcional de interfaz (Actividad 4), ejecutable en el navegador. |
| `Manual_tecnico_Puente.pdf` | Documento final: formulación, proceso de implementación, manual técnico con líneas de código y resultados de pruebas. |

## Requisitos

- Python 3.10 o superior (solo biblioteca estándar; no requiere instalar paquetes).
- Navegador actualizado (Chrome, Edge o Firefox) para el prototipo `index.html`.

## Ejecución

```bash
# Demostración con datos ficticios
python puente.py

# Pruebas de aceptación
python -m unittest test_puente -v

# Prototipo de interfaz: abrir index.html en el navegador
```

Cuentas del prototipo (contraseña `demo123`): `laura.gomez`, `andres.ruiz`, `marta.rincon`, `admin`.

## Advertencia de datos

Todos los datos son ficticios. El sistema no registra diagnósticos, tratamientos ni historias clínicas, en concordancia con el alcance definido en la formulación del proyecto.
