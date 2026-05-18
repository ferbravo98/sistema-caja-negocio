"""Módulo de acceso a datos (SQLite) para la aplicación.

Contiene la clase `Database` que gestiona la tabla `movimientos`.
"""
import sqlite3
from typing import List, Optional, Tuple

from .validation import validar_movimiento, ValidationError

DB_NAME = "caja_negocio.db"


class Database:
    def __init__(self, db_name: str = DB_NAME):
        self.conn = sqlite3.connect(db_name)
        self.create_tables()

    def create_tables(self) -> None:
        query = """
        CREATE TABLE IF NOT EXISTS movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('Ingreso', 'Egreso')),
            categoria TEXT NOT NULL,
            descripcion TEXT,
            monto REAL NOT NULL CHECK(monto > 0)
        )
        """
        self.conn.execute(query)
        self.conn.commit()

    def agregar_movimiento(self, fecha: str, tipo: str, categoria: str, descripcion: str, monto) -> int:
        monto_normalizado = validar_movimiento(fecha, tipo, categoria, monto)
        query = """
        INSERT INTO movimientos (fecha, tipo, categoria, descripcion, monto)
        VALUES (?, ?, ?, ?, ?)
        """
        cursor = self.conn.execute(query, (fecha, tipo, categoria.strip(), descripcion.strip(), monto_normalizado))
        self.conn.commit()
        return cursor.lastrowid

    def obtener_movimientos(self, fecha_desde: Optional[str] = None, fecha_hasta: Optional[str] = None) -> List[Tuple]:
        query = "SELECT id, fecha, tipo, categoria, descripcion, monto FROM movimientos"
        params = []

        # Validaciones de formato de fechas se delegan a quien llama si es necesario
        if fecha_desde and fecha_hasta:
            if fecha_desde > fecha_hasta:
                raise ValidationError("La fecha 'Desde' no puede ser mayor que la fecha 'Hasta'.")
            query += " WHERE fecha BETWEEN ? AND ?"
            params.extend([fecha_desde, fecha_hasta])
        elif fecha_desde:
            query += " WHERE fecha >= ?"
            params.append(fecha_desde)
        elif fecha_hasta:
            query += " WHERE fecha <= ?"
            params.append(fecha_hasta)

        query += " ORDER BY fecha DESC, id DESC"
        return self.conn.execute(query, params).fetchall()

    def eliminar_movimiento(self, movimiento_id: int) -> None:
        self.conn.execute("DELETE FROM movimientos WHERE id = ?", (movimiento_id,))
        self.conn.commit()

    def obtener_resumen_dia(self, fecha_objetivo: str) -> Tuple[float, float, float]:
        ingresos = self.conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE fecha = ? AND tipo = 'Ingreso'",
            (fecha_objetivo,),
        ).fetchone()[0]

        egresos = self.conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE fecha = ? AND tipo = 'Egreso'",
            (fecha_objetivo,),
        ).fetchone()[0]

        return float(ingresos), float(egresos), float(ingresos - egresos)

    def obtener_resumen_mes(self, anio_mes: str) -> Tuple[float, float, float]:
        ingresos = self.conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE substr(fecha, 1, 7) = ? AND tipo = 'Ingreso'",
            (anio_mes,),
        ).fetchone()[0]

        egresos = self.conn.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM movimientos WHERE substr(fecha, 1, 7) = ? AND tipo = 'Egreso'",
            (anio_mes,),
        ).fetchone()[0]

        return float(ingresos), float(egresos), float(ingresos - egresos)

    def cerrar(self) -> None:
        self.conn.close()
