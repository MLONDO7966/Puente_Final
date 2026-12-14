"""Pruebas automatizadas de los criterios de aceptación CA-01 a CA-14 (versión Python)."""
import unittest
from datetime import date
from puente import (SistemaPuente, Usuario, Periodo, ReglaNegocioError,
                    AccesoDenegadoError)

HOY = date.today()

def base():
    s = SistemaPuente()
    s.usuarios["u0"] = Usuario("u0", "admin", "Admin", "admin", "demo123")
    s.usuarios["u9"] = Usuario("u9", "marta.rincon", "Marta", "coordinador", "demo123")
    s.periodos.append(Periodo("C1", "Corte 1", date(2026, 10, 1), date(2026, 10, 31)))
    s.usuarios["u1"] = Usuario("u1", "laura.gomez", "Laura", "docente", "demo123")
    s.usuarios["u2"] = Usuario("u2", "andres.ruiz", "Andrés", "docente", "demo123")
    return s

def nino(s, docente, codigo_docente=None, acudiente="Claudia M.", parentesco="Madre"):
    return s.registrar_nino(docente, "Sofía", "M.", 8, "3.°", "IED Los Alpes",
                            "Oncopediatría", "Hospitalizado", docente.uid, acudiente, parentesco)

def part(codigo, obs="Participa con atención durante toda la sesión."):
    return {"codigo_nino": codigo, "participacion": "Completa", "logro": 3, "observacion": obs}

class Criterios(unittest.TestCase):
    def test_ca01_clave_incorrecta(self):
        s = base()
        with self.assertRaises(AccesoDenegadoError):
            s.autenticar("laura.gomez", "mal")

    def test_ca02_usuario_inactivo(self):
        s = base(); s.usuarios["u2"].activo = False
        with self.assertRaises(AccesoDenegadoError):
            s.autenticar("andres.ruiz", "demo123")

    def test_ca03_docente_solo_ve_sus_ninos(self):
        s = base(); a = s.usuarios["u1"]; b = s.usuarios["u2"]
        nino(s, a); nino(s, a); nino(s, b)
        self.assertEqual(len(s.ninos_visibles(b)), 1)
        self.assertEqual(len(s.ninos_visibles(a)), 2)

    def test_ca04_observacion_corta(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        with self.assertRaises(ReglaNegocioError):
            s.registrar_actividad(d, "Cuentos", date(2026, 10, 5),
                                  "Comunicación y lenguaje", "Aula hospitalaria",
                                  "Objetivo suficientemente largo aquí.", "", 30,
                                  [part(n.codigo, "Corta")])

    def test_ca05_sin_autorizacion_no_se_vincula(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d, acudiente="", parentesco="")
        with self.assertRaises(ReglaNegocioError):
            s.registrar_actividad(d, "Cuentos", date(2026, 10, 5),
                                  "Comunicación y lenguaje", "Aula hospitalaria",
                                  "Objetivo suficientemente largo aquí.", "", 30,
                                  [part(n.codigo)])

    def test_ca06_fecha_futura(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        with self.assertRaises(ReglaNegocioError):
            s.registrar_actividad(d, "Cuentos", date(2099, 1, 1),
                                  "Comunicación y lenguaje", "Aula hospitalaria",
                                  "Objetivo suficientemente largo aquí.", "", 30,
                                  [part(n.codigo)])

    def test_ca07_validada_no_editable(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        act = s.registrar_actividad(d, "Cuentos", date(2026, 10, 5),
                                    "Comunicación y lenguaje", "Aula hospitalaria",
                                    "Objetivo suficientemente largo aquí.", "", 30,
                                    [part(n.codigo)])
        self.assertTrue(act.editable_por(d))
        s.validar_actividad(s.usuarios["u9"], act.codigo, "Bien")
        self.assertFalse(act.editable_por(d))

    def test_ca08_devolver_sin_comentario(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        act = s.registrar_actividad(d, "Cuentos", date(2026, 10, 5),
                                    "Comunicación y lenguaje", "Aula hospitalaria",
                                    "Objetivo suficientemente largo aquí.", "", 30,
                                    [part(n.codigo)])
        with self.assertRaises(ReglaNegocioError):
            s.devolver_actividad(s.usuarios["u9"], act.codigo, "corto")

    def test_ca09_filtro_fechas_por_periodo(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        s.registrar_actividad(d, "Cuentos", date(2026, 10, 5),
                              "Comunicación y lenguaje", "Aula hospitalaria",
                              "Objetivo suficientemente largo aquí.", "", 30, [part(n.codigo)])
        with self.assertRaises(ReglaNegocioError):
            s.registrar_actividad(d, "Fuera", date(2026, 9, 1),
                                  "Comunicación y lenguaje", "Aula hospitalaria",
                                  "Objetivo suficientemente largo aquí.", "", 30, [part(n.codigo)])

    def test_ca10_promedio_y_participacion(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        for dia, logro in [(5, 2), (6, 4)]:
            s.registrar_actividad(d, "Sesión", date(2026, 10, dia),
                                  "Comunicación y lenguaje", "Aula hospitalaria",
                                  "Objetivo suficientemente largo aquí.", "", 30,
                                  [{"codigo_nino": n.codigo, "participacion": "Completa",
                                    "logro": logro, "observacion": "Observación válida de prueba."}])
        r = s.seguimiento(d, n.codigo, s.periodos[0])
        self.assertEqual(r["sesiones"], 2)
        self.assertEqual(r["logro_promedio"], 3.0)
        self.assertEqual(r["participacion_pct"], 100)

    def test_ca11_csv_con_tildes(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        s.registrar_actividad(d, "Cuentos", date(2026, 10, 5),
                              "Comunicación y lenguaje", "Aula hospitalaria",
                              "Objetivo suficientemente largo aquí.", "", 30, [part(n.codigo)])
        s.validar_actividad(s.usuarios["u9"], next(iter(s.actividades)))
        csv_txt = s.reporte_csv(d, s.periodos[0])
        self.assertIn("Comunicación y lenguaje", csv_txt)
        self.assertEqual(len(csv_txt.strip().splitlines()), 2)

    def test_ca12_retiro_anonimiza(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        s.retirar_autorizacion(s.usuarios["u9"], n.codigo)
        self.assertEqual(n.etiqueta(), f"{n.codigo} (registro anonimizado)")
        self.assertNotIn(n.codigo, {x.codigo for x in s.ninos_visibles(d) if x.vigente})

    def test_ca13_bitacora_registra(self):
        s = base(); d = s.usuarios["u1"]; nino(s, d)
        acciones = [e[1] for e in s.bitacora.eventos()]
        self.assertIn("Registró niño(a)", acciones)

    def test_ca14_admin_no_ve_pedagogia(self):
        s = base(); d = s.usuarios["u1"]; nino(s, d)
        self.assertEqual(s.ninos_visibles(s.usuarios["u0"]), [])

    def test_permiso_validar_solo_coordinacion(self):
        s = base(); d = s.usuarios["u1"]; n = nino(s, d)
        act = s.registrar_actividad(d, "Cuentos", date(2026, 10, 5),
                                    "Comunicación y lenguaje", "Aula hospitalaria",
                                    "Objetivo suficientemente largo aquí.", "", 30,
                                    [part(n.codigo)])
        with self.assertRaises(AccesoDenegadoError):
            s.validar_actividad(d, act.codigo)

if __name__ == "__main__":
    unittest.main(verbosity=2)
