"""
LYO Database Service
Servicio centralizado para conexión a Supabase/PostgreSQL
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import pool
from contextlib import contextmanager
from typing import Optional, List, Dict, Any
from datetime import datetime
import json

from config import DATABASE_URL


class DatabaseService:
    """Servicio singleton para manejo de conexiones a la base de datos"""
    
    _instance = None
    _pool = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._pool is None:
            self._pool = pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=10,
                dsn=DATABASE_URL
            )
            print("✅ Database connection pool initialized")
    
    @contextmanager
    def get_connection(self):
        """Context manager para obtener conexión del pool"""
        conn = None
        try:
            conn = self._pool.getconn()
            yield conn
        finally:
            if conn:
                self._pool.putconn(conn)
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """Ejecuta una query y retorna resultados como lista de diccionarios"""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, params)
                if cur.description:
                    return cur.fetchall()
                return []
    
    def execute_write(self, query: str, params: tuple = None) -> int:
        """Ejecuta una query de escritura y retorna rows affected"""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                conn.commit()
                return cur.rowcount
    
    def close(self):
        """Cierra el pool de conexiones"""
        if self._pool:
            self._pool.closeall()
            print("🔌 Database pool closed")


# ============================================================================
# MODELS / TABLE OPERATIONS
# ============================================================================

class TasksQueue:
    """Operaciones para la tabla tasks_queue"""
    
    def __init__(self, db: DatabaseService):
        self.db = db
    
    def get_pending_tasks(self) -> List[Dict]:
        """Obtiene tareas pendientes"""
        return self.db.execute_query(
            "SELECT * FROM tasks_queue WHERE estado = 'PENDIENTE' ORDER BY created_at ASC"
        )
    
    def update_task_status(self, task_id: int, status: str, result: str = None):
        """Actualiza el estado de una tarea"""
        self.db.execute_write(
            """UPDATE tasks_queue 
               SET estado = %s, resultado = %s, updated_at = %s 
               WHERE id = %s""",
            (status, result, datetime.utcnow(), task_id)
        )
    
    def create_task(self, instruction: str, context: Dict, source: str = "system") -> int:
        """Crea una nueva tarea"""
        with self.db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO tasks_queue (instruccion_natural, contexto_operativo, origen, estado, created_at)
                       VALUES (%s, %s, %s, 'PENDIENTE', %s) RETURNING id""",
                    (instruction, json.dumps(context), source, datetime.utcnow())
                )
                conn.commit()
                return cur.fetchone()[0]


class Alerts:
    """Operaciones para la tabla de alertas"""
    
    def __init__(self, db: DatabaseService):
        self.db = db
    
    def create_alert(self, user_id: str, alert_type: str, message: str, 
                     channel: str = "whatsapp", priority: str = "normal",
                     metadata: Dict = None) -> int:
        """Crea una nueva alerta"""
        with self.db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO alerts 
                       (user_id, alert_type, message, channel, priority, metadata, status, created_at)
                       VALUES (%s, %s, %s, %s, %s, %s, 'PENDING', %s) RETURNING id""",
                    (user_id, alert_type, message, channel, priority, 
                     json.dumps(metadata or {}), datetime.utcnow())
                )
                conn.commit()
                return cur.fetchone()[0]
    
    def get_pending_alerts(self) -> List[Dict]:
        """Obtiene alertas pendientes de envío"""
        return self.db.execute_query(
            "SELECT * FROM alerts WHERE status = 'PENDING' ORDER BY priority DESC, created_at ASC"
        )
    
    def update_alert_status(self, alert_id: int, status: str, sent_at: datetime = None):
        """Actualiza el estado de una alerta"""
        self.db.execute_write(
            "UPDATE alerts SET status = %s, sent_at = %s, updated_at = %s WHERE id = %s",
            (status, sent_at, datetime.utcnow(), alert_id)
        )
    
    def get_user_alerts(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Obtiene las últimas alertas de un usuario"""
        return self.db.execute_query(
            "SELECT * FROM alerts WHERE user_id = %s ORDER BY created_at DESC LIMIT %s",
            (user_id, limit)
        )


class Contacts:
    """Operaciones para la tabla contactos"""
    
    def __init__(self, db: DatabaseService):
        self.db = db
    
    def find_by_identifier(self, identifier: str) -> Optional[Dict]:
        """Busca un contacto por cualquier identificador"""
        results = self.db.execute_query(
            """SELECT nombre, identifiers, notas 
               FROM contactos 
               WHERE EXISTS (
                   SELECT 1 FROM jsonb_each_text(identifiers) 
                   WHERE value = %s OR value = %s
               )""",
            (identifier, f"+{identifier}")
        )
        return results[0] if results else None
    
    def get_all(self, limit: int = 100) -> List[Dict]:
        """Obtiene todos los contactos"""
        return self.db.execute_query(
            "SELECT * FROM contactos LIMIT %s", (limit,)
        )


class CalendarEvents:
    """Operaciones para eventos del calendario (alertas programadas)"""
    
    def __init__(self, db: DatabaseService):
        self.db = db
    
    def get_upcoming_events(self, minutes_ahead: int = 15) -> List[Dict]:
        """Obtiene eventos próximos para alertar"""
        return self.db.execute_query(
            """SELECT * FROM calendar_alerts 
               WHERE event_time <= NOW() + INTERVAL '%s minutes'
               AND event_time > NOW()
               AND notified = FALSE
               ORDER BY event_time ASC""",
            (minutes_ahead,)
        )
    
    def mark_as_notified(self, event_id: int):
        """Marca un evento como notificado"""
        self.db.execute_write(
            "UPDATE calendar_alerts SET notified = TRUE, notified_at = %s WHERE id = %s",
            (datetime.utcnow(), event_id)
        )


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

_db_service = None

def get_db() -> DatabaseService:
    """Obtiene la instancia singleton del servicio de base de datos"""
    global _db_service
    if _db_service is None:
        _db_service = DatabaseService()
    return _db_service


def get_tasks_queue() -> TasksQueue:
    """Obtiene el servicio de tasks"""
    return TasksQueue(get_db())


def get_alerts() -> Alerts:
    """Obtiene el servicio de alertas"""
    return Alerts(get_db())


def get_contacts() -> Contacts:
    """Obtiene el servicio de contactos"""
    return Contacts(get_db())


# ============================================================================
# DATABASE SCHEMA SETUP
# ============================================================================

SCHEMA_SQL = """
-- Tabla de alertas
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    alert_type VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    channel VARCHAR(50) DEFAULT 'whatsapp',
    priority VARCHAR(20) DEFAULT 'normal',
    metadata JSONB DEFAULT '{}',
    status VARCHAR(50) DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT NOW(),
    sent_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Tabla de alertas de calendario
CREATE TABLE IF NOT EXISTS calendar_alerts (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    event_id VARCHAR(255),
    event_title VARCHAR(500),
    event_time TIMESTAMP NOT NULL,
    reminder_minutes INTEGER DEFAULT 15,
    notified BOOLEAN DEFAULT FALSE,
    notified_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Índices
CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);
CREATE INDEX IF NOT EXISTS idx_alerts_user ON alerts(user_id);
CREATE INDEX IF NOT EXISTS idx_calendar_alerts_time ON calendar_alerts(event_time);
"""

def setup_database():
    """Crea las tablas necesarias si no existen"""
    db = get_db()
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
            conn.commit()
    print("✅ Database schema initialized")


if __name__ == "__main__":
    print("🔧 Testing Database Service...")
    
    try:
        db = get_db()
        
        # Test connection
        results = db.execute_query("SELECT NOW() as current_time")
        print(f"✅ Connected! Server time: {results[0]['current_time']}")
        
        # Setup schema
        setup_database()
        
        db.close()
    except Exception as e:
        print(f"❌ Error: {e}")
