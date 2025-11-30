import os
import sys
import json
import asyncio
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Add parent directory to path to import lyo_agent
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lyo_agent import create_lyo_agent

# Load env vars
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

DB_CONFIG = {
    "dbname": "mi_db",
    "user": "admin",
    "password": "admin123",
    "host": "localhost",
    "port": "5432"
}

async def process_task(agent, task):
    task_id = task['id']
    instruction = task['instruccion_natural']
    context_raw = task.get('contexto_operativo')
    
    # Parse context if it's a string
    context = {}
    if isinstance(context_raw, str):
        try:
            context = json.loads(context_raw)
        except:
            context = {"raw": context_raw}
    elif isinstance(context_raw, dict):
        context = context_raw

    print(f"⚡ Processing Task ID {task_id}: {instruction[:50]}...")
    
    # Construct the prompt for LYO
    # We combine the natural instruction with the operational context
    full_message = f"""
    EJECUTA ESTA TAREA:
    {instruction}
    
    CONTEXTO OPERATIVO:
    {json.dumps(context, ensure_ascii=False)}
    """
    
    result_text = ""
    try:
        # Use a unique session ID for each task
        session_id = f"task_resolver_{task_id}"
        user_id = str(context.get("usuario_id", "system_task_resolver"))
        
        print(f"   ▶ Session: {session_id} | User: {user_id}")
        
        async for event in agent.process_message(user_id, session_id, full_message):
            if event.get("text"):
                print(f"   🤖 LYO: {event['text'][:100]}...")
                result_text += event['text'] + "\n"
                
        return True, result_text
    except Exception as e:
        print(f"❌ Error processing task {task_id}: {e}")
        return False, str(e)

import time

async def main():
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        print("❌ GEMINI_API_KEY not found in .env")
        return

    # Initialize Agent
    print("🚀 Initializing LYO Agent...")
    try:
        agent = await create_lyo_agent(gemini_key)
    except Exception as e:
        print(f"❌ Failed to initialize LYO Agent: {e}")
        return

    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        print("🔄 Task Resolver Service Started (Press Ctrl+C to stop)")
        
        while True:
            try:
                # Check for pending tasks
                cur.execute("SELECT * FROM tasks_queue WHERE estado = 'PENDIENTE'")
                tasks = cur.fetchall()
                
                if tasks:
                    print(f"🔍 Found {len(tasks)} pending tasks...")
                    
                    for task in tasks:
                        print(f"\n--- Task {task['id']} ---")
                        # Update status to EN_PROGRESO
                        cur.execute("UPDATE tasks_queue SET estado = 'EN_PROGRESO' WHERE id = %s", (task['id'],))
                        conn.commit()
                        
                        success, output = await process_task(agent, task)
                        
                        new_status = 'RESUELTO' if success else 'ERROR'
                        
                        # Update result
                        try:
                            cur.execute(
                                "UPDATE tasks_queue SET estado = %s, resultado = %s WHERE id = %s", 
                                (new_status, output, task['id'])
                            )
                        except psycopg2.Error:
                            conn.rollback()
                            cur.execute("UPDATE tasks_queue SET estado = %s WHERE id = %s", (new_status, task['id']))
                        
                        conn.commit()
                        print(f"✅ Task {task['id']} finished with status: {new_status}")
                
                # Wait before next poll
                await asyncio.sleep(5)
                
            except psycopg2.OperationalError:
                print("⚠️ Database connection lost. Reconnecting...")
                if conn: conn.close()
                conn = psycopg2.connect(**DB_CONFIG)
                cur = conn.cursor(cursor_factory=RealDictCursor)
            except Exception as e:
                print(f"❌ Error in loop: {e}")
                await asyncio.sleep(5)

    except KeyboardInterrupt:
        print("\n🛑 Stopping service...")
    except Exception as e:
        print(f"❌ Fatal Error: {e}")
    finally:
        if conn: conn.close()
        print("🔌 Closing agent...")
        await agent.close()

if __name__ == "__main__":
    asyncio.run(main())
