import unittest

from caja.database import Database
from caja.validation import ValidationError


class TestCajaNegocio(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")

    def tearDown(self):
        self.db.cerrar()

    def test_agregar_y_listar_movimientos(self):
        self.db.agregar_movimiento("2026-03-30", "Ingreso", "Ventas", "Venta mostrador", 1500)
        movimientos = self.db.obtener_movimientos()
        self.assertEqual(len(movimientos), 1)
        self.assertEqual(movimientos[0][2], "Ingreso")
        self.assertEqual(movimientos[0][5], 1500.0)

    def test_resumen_dia_y_mes(self):
        self.db.agregar_movimiento("2026-03-30", "Ingreso", "Ventas", "Venta 1", 2000)
        self.db.agregar_movimiento("2026-03-30", "Egreso", "Proveedores", "Compra", 500)
        ingresos, egresos, saldo = self.db.obtener_resumen_dia("2026-03-30")
        self.assertEqual((ingresos, egresos, saldo), (2000.0, 500.0, 1500.0))

        ingresos_mes, egresos_mes, saldo_mes = self.db.obtener_resumen_mes("2026-03")
        self.assertEqual((ingresos_mes, egresos_mes, saldo_mes), (2000.0, 500.0, 1500.0))

    def test_validacion_fecha_invalida(self):
        with self.assertRaises(ValidationError):
            self.db.agregar_movimiento("30-03-2026", "Ingreso", "Ventas", "Mal", 100)

    def test_validacion_monto_invalido(self):
        with self.assertRaises(ValidationError):
            self.db.agregar_movimiento("2026-03-30", "Ingreso", "Ventas", "Mal", 0)

    def test_filtrado_por_rango(self):
        self.db.agregar_movimiento("2026-03-01", "Ingreso", "Ventas", "A", 100)
        self.db.agregar_movimiento("2026-03-15", "Ingreso", "Ventas", "B", 200)
        self.db.agregar_movimiento("2026-03-29", "Egreso", "Servicios", "C", 50)
        movimientos = self.db.obtener_movimientos("2026-03-10", "2026-03-20")
        self.assertEqual(len(movimientos), 1)
        self.assertEqual(movimientos[0][4], "B")

    def test_rango_invertido_da_error(self):
        with self.assertRaises(ValidationError):
            self.db.obtener_movimientos("2026-03-20", "2026-03-10")


if __name__ == "__main__":
    unittest.main()
