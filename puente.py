"""Puente: gestión y seguimiento de actividades pedagógicas en contextos hospitalarios.

Transcripción en Python orientado a objetos del prototipo funcional de la Actividad 4.
Todos los datos son ficticios. El sistema no almacena información clínica.
"""
from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

AREAS = [
    "Comunicación y lenguaje", "Pensamiento matemático", "Ciencias y exploración",
    "Arte y expresión", "Juego y lúdica", "Desarrollo socioemocional",
]
MODALIDADES = ["Aula hospitalaria", "A pie de cama", "Atención ambulatoria"]
PARTICIPACIONES = [
    "Completa", "Parcial",
    "No participó (condición de salud)", "No participó (otro motivo)",
]
NIVELES_LOGRO = {1: "Inicial", 2: "En proceso", 3: "Alcanzado", 4: "Destacado"}
ROLES = ("docente", "coordinador", "admin")

# Matriz de permisos: cada permiso lista los roles que lo tienen.
PERMISOS = {
    "ver_todos_los_ninos": {"coordinador"},
    "registrar_nino": {"docente", "coordinador"},
    "registrar_actividad": {"docente"},
    "validar_actividad": {"coordinador"},
    "reportes": {"docente", "coordinador"},
    "autorizaciones": {"coordinador", "admin"},
    "administrar_usuarios": {"admin"},
    "administrar_periodos": {"admin"},
    "bitacora": {"coordinador", "admin"},
}


class ReglaNegocioError(Exception):
    """Se lanza cuando una operación incumple una regla de negocio."""


class AccesoDenegadoError(Exception):
    """Se lanza cuando el usuario no tiene el permiso requerido."""


def _hash_clave(clave: str) -> str:
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()


class Usuario:
    """Persona autorizada a usar el sistema, con un rol y un estado."""

    def __init__(self, uid: str, usuario: str, nombre: str, rol: str, clave: str):
        if rol not in ROLES:
            raise ValueError(f"Rol no válido: {rol}")
        self.uid = uid
        self.usuario = usuario
        self.nombre = nombre
        self.rol = rol
        self.activo = True
        self._clave_hash = _hash_clave(clave)

    def verificar_clave(self, clave: str) -> bool:
        return self._clave_hash == _hash_clave(clave)

    def tiene_permiso(self, permiso: str) -> bool:
        return self.rol in PERMISOS.get(permiso, set())


@dataclass
class Autorizacion:
    """Autorización firmada por el representante legal (Ley 1581 de 2012)."""

    estado: str = "Pendiente"  # Vigente, Pendiente o Retirado
    acudiente: str = ""
    parentesco: str = ""
    fecha: Optional[date] = None
    registrada_por: str = ""


@dataclass
class Nino:
    """Niño o niña en seguimiento. Solo datos mínimos, sin información clínica."""

    codigo: str
    nombre: str
    inicial: str
    edad: int
    grado: str
    colegio: str
    servicio: str
    estado: str  # Hospitalizado, Ambulatorio o Egresado
    docente_id: str
    autorizacion: Autorizacion = field(default_factory=Autorizacion)

    def __post_init__(self):
        if not 3 <= self.edad <= 17:
            raise ReglaNegocioError("La edad debe estar entre 3 y 17 años.")

    @property
    def vigente(self) -> bool:
        return self.autorizacion.estado == "Vigente" and self.estado != "Egresado"

    def etiqueta(self) -> str:
        """Nombre visible. Tras el retiro de la autorización se muestra el código."""
        if self.autorizacion.estado == "Retirado":
            return f"{self.codigo} (registro anonimizado)"
        return f"{self.nombre} {self.inicial}"

    def anonimizar(self) -> None:
        """RN-12: al retirar la autorización se conserva el historial sin datos personales."""
        self.nombre = "—"
        self.inicial = ""
        self.colegio = "(anonimizado)"
        self.autorizacion.estado = "Retirado"
        self.autorizacion.fecha = date.today()


@dataclass
class Participacion:
    """Registro de un niño o niña dentro de una actividad (RF-04, RN-02)."""

    codigo_nino: str
    participacion: str
    logro: Optional[int]
    observacion: str

    def __post_init__(self):
        if self.participacion not in PARTICIPACIONES:
            raise ReglaNegocioError(f"Participación no válida: {self.participacion}")
        if len(self.observacion.strip()) < 15:
            raise ReglaNegocioError(
                f"La observación de {self.codigo_nino} debe tener al menos 15 caracteres."
            )
        if self.asistio:
            if self.logro not in NIVELES_LOGRO:
                raise ReglaNegocioError(
                    f"Asigne un nivel de logro (1 a 4) a {self.codigo_nino}."
                )
        else:
            self.logro = None  # RN-02: si no participó, no hay logro

    @property
    def asistio(self) -> bool:
        return not self.participacion.startswith("No participó")


@dataclass
class Periodo:
    """Corte de seguimiento (RN-09). Las actividades se asocian por fecha."""

    codigo: str
    nombre: str
    desde: date
    hasta: date

    def contiene(self, fecha: date) -> bool:
        return self.desde <= fecha <= self.hasta


class Actividad:
    """Actividad pedagógica con sus participantes y su estado (RN-04 a RN-07)."""

    ESTADOS = ("Registrada", "Validada", "Devuelta")

    def __init__(self, codigo, titulo, fecha, area, modalidad, objetivo,
                 recursos, duracion, autor_id):
        if len(titulo.strip()) < 4:
            raise ReglaNegocioError("El título debe tener al menos 4 caracteres.")
        if area not in AREAS:
            raise ReglaNegocioError(f"Área no válida: {area}")
        if modalidad not in MODALIDADES:
            raise ReglaNegocioError(f"Modalidad no válida: {modalidad}")
        if len(objetivo.strip()) < 20:
            raise ReglaNegocioError("El objetivo debe tener al menos 20 caracteres.")
        if not 10 <= duracion <= 180:
            raise ReglaNegocioError("La duración debe estar entre 10 y 180 minutos.")
        self.codigo = codigo
        self.titulo = titulo.strip()
        self.fecha = fecha
        self.area = area
        self.modalidad = modalidad
        self.objetivo = objetivo.strip()
        self.recursos = recursos.strip()
        self.duracion = duracion
        self.autor_id = autor_id
        self.estado = "Registrada"
        self.comentario = ""
        self.participantes: list[Participacion] = []

    def agregar_participante(self, participacion: Participacion) -> None:
        self.participantes.append(participacion)

    def editable_por(self, usuario: Usuario) -> bool:
        """RN-07: solo el docente autor, y solo mientras no esté validada."""
        return usuario.uid == self.autor_id and self.estado != "Validada"

    def validar(self, comentario: str = "") -> None:
        self.estado = "Validada"  # RN-06: queda bloqueada
        self.comentario = comentario.strip()

    def devolver(self, comentario: str) -> None:
        if len(comentario.strip()) < 10:
            raise ReglaNegocioError(
                "El comentario de devolución debe tener al menos 10 caracteres."
            )
        self.estado = "Devuelta"
        self.comentario = comentario.strip()


class Bitacora:
    """Registro de eventos de solo lectura para trazabilidad (RF-12)."""

    def __init__(self):
        self._eventos: list[tuple[str, str, str]] = []

    def registrar(self, usuario_id: str, accion: str, detalle: str = "") -> None:
        self._eventos.append((usuario_id, accion, detalle))

    def eventos(self) -> tuple:
        return tuple(self._eventos)


class SistemaPuente:
    """Fachada del sistema: reúne usuarios, niños, actividades y reglas de acceso."""

    def __init__(self):
        self.usuarios: dict[str, Usuario] = {}
        self.ninos: dict[str, Nino] = {}
        self.actividades: dict[str, Actividad] = {}
        self.periodos: list[Periodo] = []
        self.bitacora = Bitacora()
        self._seq = {"nino": 0, "actividad": 0, "usuario": 0}

    def _siguiente(self, clave: str, prefijo: str) -> str:
        self._seq[clave] += 1
        return f"{prefijo}{self._seq[clave]:03d}"

    @staticmethod
    def _exigir(actor: Usuario, permiso: str) -> None:
        if not actor.tiene_permiso(permiso):
            raise AccesoDenegadoError(f"El rol '{actor.rol}' no tiene el permiso '{permiso}'.")

    def periodo_de(self, fecha: date) -> Optional[Periodo]:
        return next((p for p in self.periodos if p.contiene(fecha)), None)

    # ---------- usuarios ----------
    def crear_usuario(self, actor: Usuario, usuario: str, nombre: str, rol: str,
                      clave: str) -> Usuario:
        self._exigir(actor, "administrar_usuarios")
        usuario = usuario.strip().lower()
        if not (4 <= len(usuario) <= 30 and all(c.isalnum() or c in "._" for c in usuario)):
            raise ReglaNegocioError("Nombre de usuario no válido.")
        if any(u.usuario == usuario for u in self.usuarios.values()):
            raise ReglaNegocioError("Ese usuario ya existe.")
        uid = self._siguiente("usuario", "u")
        nuevo = Usuario(uid, usuario, nombre, rol, clave)
        self.usuarios[uid] = nuevo
        self.bitacora.registrar(actor.uid, "Creó usuario", usuario)
        return nuevo

    def autenticar(self, usuario: str, clave: str) -> Usuario:
        u = next((x for x in self.usuarios.values() if x.usuario == usuario), None)
        if u is None or not u.verificar_clave(clave):
            raise AccesoDenegadoError("Usuario o contraseña incorrectos.")
        if not u.activo:
            raise AccesoDenegadoError("Este usuario está inactivo.")
        self.bitacora.registrar(u.uid, "Inició sesión")
        return u

    def desactivar_usuario(self, actor: Usuario, uid: str) -> None:
        self._exigir(actor, "administrar_usuarios")
        self.usuarios[uid].activo = False  # los usuarios no se eliminan (trazabilidad)
        self.bitacora.registrar(actor.uid, "Desactivó usuario", uid)

    # ---------- niños y niñas ----------
    def ninos_visibles(self, actor: Usuario) -> list[Nino]:
        if actor.tiene_permiso("ver_todos_los_ninos"):
            return list(self.ninos.values())
        if actor.rol == "docente":  # RN-08
            return [n for n in self.ninos.values() if n.docente_id == actor.uid]
        return []  # administración no ve información pedagógica

    def registrar_nino(self, actor: Usuario, nombre: str, inicial: str, edad: int,
                       grado: str, colegio: str, servicio: str, estado: str,
                       docente_id: str, acudiente: str = "", parentesco: str = "") -> Nino:
        self._exigir(actor, "registrar_nino")
        codigo = self._siguiente("nino", "NH-")
        autorizacion = Autorizacion()
        if acudiente and parentesco:  # RN-01: sin autorización queda pendiente
            autorizacion = Autorizacion("Vigente", acudiente, parentesco,
                                        date.today(), actor.uid)
        nino = Nino(codigo, nombre.strip(), inicial.strip(), edad, grado.strip(),
                    colegio.strip(), servicio, estado,
                    actor.uid if actor.rol == "docente" else docente_id, autorizacion)
        self.ninos[codigo] = nino
        self.bitacora.registrar(actor.uid, "Registró niño(a)", codigo)
        return nino

    def retirar_autorizacion(self, actor: Usuario, codigo: str) -> None:
        self._exigir(actor, "autorizaciones")
        self.ninos[codigo].anonimizar()
        self.bitacora.registrar(actor.uid, "Registró retiro de autorización", codigo)

    # ---------- actividades ----------
    def actividades_visibles(self, actor: Usuario) -> list[Actividad]:
        if actor.rol == "coordinador":
            return list(self.actividades.values())
        if actor.rol == "docente":
            return [a for a in self.actividades.values() if a.autor_id == actor.uid]
        return []

    def registrar_actividad(self, actor: Usuario, titulo: str, fecha: date, area: str,
                            modalidad: str, objetivo: str, recursos: str, duracion: int,
                            participantes: list[dict]) -> Actividad:
        self._exigir(actor, "registrar_actividad")
        if fecha > date.today():  # RN-04
            raise ReglaNegocioError("La fecha no puede ser posterior a hoy.")
        if self.periodo_de(fecha) is None:
            raise ReglaNegocioError("La fecha no pertenece a ningún período configurado.")
        if not participantes:
            raise ReglaNegocioError("Seleccione al menos un niño o niña participante.")

        codigo = self._siguiente("actividad", "A-")
        actividad = Actividad(codigo, titulo, fecha, area, modalidad, objetivo,
                              recursos, duracion, actor.uid)
        for p in participantes:
            nino = self.ninos.get(p["codigo_nino"])
            if nino is None or not nino.vigente:  # RN-01
                raise ReglaNegocioError(
                    f"{p['codigo_nino']} no tiene autorización vigente y no puede vincularse."
                )
            if actor.rol == "docente" and nino.docente_id != actor.uid:  # RN-08
                raise AccesoDenegadoError(f"{p['codigo_nino']} no está asignado(a) a usted.")
            actividad.agregar_participante(Participacion(
                p["codigo_nino"], p["participacion"], p.get("logro"), p["observacion"]))
        self.actividades[codigo] = actividad
        self.bitacora.registrar(actor.uid, "Creó actividad", codigo)
        return actividad

    def validar_actividad(self, actor: Usuario, codigo: str, comentario: str = "") -> None:
        self._exigir(actor, "validar_actividad")
        self.actividades[codigo].validar(comentario)
        self.bitacora.registrar(actor.uid, "Validó actividad", codigo)

    def devolver_actividad(self, actor: Usuario, codigo: str, comentario: str) -> None:
        self._exigir(actor, "validar_actividad")
        self.actividades[codigo].devolver(comentario)
        self.bitacora.registrar(actor.uid, "Devolvió actividad", codigo)

    # ---------- seguimiento y reportes ----------
    def seguimiento(self, actor: Usuario, codigo_nino: str, periodo: Periodo,
                    solo_validadas: bool = False) -> dict:
        """Calcula sesiones, participación y logro promedio de un niño en un período."""
        if codigo_nino not in {n.codigo for n in self.ninos_visibles(actor)}:
            raise AccesoDenegadoError("No tiene acceso a este niño o niña.")
        filas = []
        for a in self.actividades.values():
            if not periodo.contiene(a.fecha):
                continue
            if solo_validadas and a.estado != "Validada":
                continue
            for p in a.participantes:
                if p.codigo_nino == codigo_nino:
                    filas.append((a, p))
        asistidas = [p for _, p in filas if p.asistio]
        logros = [p.logro for p in asistidas if p.logro]
        return {
            "sesiones": len(filas),
            "participacion_pct": round(len(asistidas) * 100 / len(filas)) if filas else 0,
            "logro_promedio": round(sum(logros) / len(logros), 1) if logros else None,
            "detalle": sorted(filas, key=lambda x: x[0].fecha),
        }

    def reporte_csv(self, actor: Usuario, periodo: Periodo, solo_validadas: bool = True) -> str:
        """Genera el reporte CSV (RF-08). Una fila por niño y actividad."""
        self._exigir(actor, "reportes")
        visibles = {n.codigo for n in self.ninos_visibles(actor)}
        salida = io.StringIO()
        escritor = csv.writer(salida, delimiter=";")
        escritor.writerow(["Fecha", "Código actividad", "Actividad", "Área", "Estado",
                           "Código niño(a)", "Participación", "Nivel de logro", "Observación"])
        for a in sorted(self.actividades.values(), key=lambda x: x.fecha):
            if not periodo.contiene(a.fecha) or (solo_validadas and a.estado != "Validada"):
                continue
            for p in a.participantes:
                if p.codigo_nino not in visibles:
                    continue
                escritor.writerow([a.fecha.isoformat(), a.codigo, a.titulo, a.area, a.estado,
                                   p.codigo_nino, p.participacion,
                                   NIVELES_LOGRO.get(p.logro, ""), p.observacion])
        return salida.getvalue()


def demo() -> None:
    """Recorrido de demostración con datos ficticios."""
    sistema = SistemaPuente()
    admin = Usuario("u0", "admin", "Admin Sistema", "admin", "demo123")
    sistema.usuarios["u0"] = admin
    coordinadora = Usuario("u9", "marta.rincon", "Marta Rincón", "coordinador", "demo123")
    sistema.usuarios["u9"] = coordinadora
    sistema.periodos.append(Periodo("C1", "Corte 1", date(2026, 10, 1), date(2026, 10, 15)))
    sistema.periodos.append(Periodo("C2", "Corte 2", date(2026, 10, 16), date(2026, 10, 31)))
    docente = sistema.crear_usuario(admin, "laura.gomez", "Laura Gómez", "docente", "demo123")
    nino = sistema.registrar_nino(docente, "Sofía", "M.", 8, "3.° primaria",
                                  "IED Los Alpes", "Oncopediatría", "Hospitalizado",
                                  docente.uid, "Claudia M.", "Madre")
    actividad = sistema.registrar_actividad(
        docente, "Cuentos que viajan", date(2026, 10, 2), "Comunicación y lenguaje",
        "Aula hospitalaria", "Fortalecer la comprensión lectora con preguntas inferenciales.",
        "Libro álbum, tarjetas", 45,
        [{"codigo_nino": nino.codigo, "participacion": "Completa", "logro": 3,
          "observacion": "Identifica personajes y secuencia de hechos sin apoyo."}])
    sistema.validar_actividad(coordinadora, actividad.codigo, "Objetivo y observación adecuados.")
    resumen = sistema.seguimiento(docente, nino.codigo, sistema.periodos[0], True)
    print(f"{nino.etiqueta()}: {resumen['sesiones']} sesión(es), "
          f"participación {resumen['participacion_pct']}%, "
          f"logro promedio {resumen['logro_promedio']}")
    print(sistema.reporte_csv(docente, sistema.periodos[0]))


if __name__ == "__main__":
    demo()
