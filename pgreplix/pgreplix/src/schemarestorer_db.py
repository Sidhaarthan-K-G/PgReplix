import os
import asyncio
import asyncpg
import time
import tempfile
import traceback

class AsyncSchemaBackupRestore:
     def __init__(self, dbname=None, machine_ip=None, server_ip=None):
          self.dbname = dbname
          self.machine_ip = machine_ip
          self.server_ip = server_ip
          self.user = "postgres"
          self.password_pg = "55555"
          self.port = 5432
          self.source_dbname = "knitting"

     def configure(self, dbname, machine_ip, server_ip):
          self.dbname = dbname
          self.machine_ip = machine_ip
          self.server_ip = server_ip

     async def check_database_exists(self):
          try:
               conn = await asyncpg.connect(
                    user=self.user,
                    password=self.password_pg,
                    host=self.machine_ip,
                    port=self.port,
                    database=self.source_dbname,
               )
               result = await conn.fetchval(
                    "SELECT 1 FROM pg_database WHERE datname = $1", self.source_dbname
               )
               await conn.close()
               return result == 1
          except Exception:
               print("❌ Error checking DB existence:")
               traceback.print_exc()
               return False

     async def extract_and_restore_schema(self):
          print("📥 Extracting schema from source and restoring to target...")
          start = time.time()
          temp_path = f"/tmp/{self.dbname}_schema.sql"
          env = os.environ.copy()
          env["PGPASSWORD"] = self.password_pg
          dump_command = (
               f'pg_dump --schema-only -h {self.machine_ip} -p {self.port} -U {self.user} '
               f'-d {self.source_dbname} -f {temp_path}'
          )
          restore_command = (
               f'psql -h {self.server_ip} -U {self.user} -p {self.port} -d {self.dbname} -f {temp_path}'
          )
          try:
               await self.create_database()
               print("📤 Dumping schema from source...")
               success_dump = await self.run_command(dump_command)
               if not success_dump:
                    print("❌ Failed to dump schema.")
                    return False
               print("📥 Restoring schema to target...")
               success_restore = await self.run_command(restore_command)
               if not success_restore:
                    print("❌ Failed to restore schema.")
                    return False
               elapsed = time.time() - start
               print(f"✅ Schema transfer completed in {elapsed:.2f} seconds.")
               return True
          except Exception:
               print("❌ Error during extract and restore schema:")
               traceback.print_exc()
               return False
          finally:
               try:
                    if os.path.exists(temp_path):
                         os.remove(temp_path)
               except Exception:
                    traceback.print_exc()

     async def create_database(self):
          print(f"📂 Creating database '{self.dbname}' on target...")
          command = (
               f'psql -h {self.server_ip} -U {self.user} -p {self.port} '
               f'-c "CREATE DATABASE \\"{self.dbname}\\";"'
          )
          try:
               return await self.run_command(command)
          except Exception:
               print("❌ Error creating database:")
               traceback.print_exc()
               return False

     async def truncate_all_tables(self):
          print(f"🧹 Truncating all tables in schema 'public' of database '{self.dbname}'...")
          truncate_sql = """DO $$
          DECLARE
               r RECORD;
          BEGIN
               FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public')
               LOOP
                    EXECUTE 'TRUNCATE TABLE ' || quote_ident(r.tablename) || ' CASCADE;';
               END LOOP;
          END $$;"""
          temp_file_path = None
          try:
               with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".sql") as temp_file:
                    temp_file.write(truncate_sql)
                    temp_file_path = temp_file.name
               command = (
                    f'psql -h {self.server_ip} -U {self.user} -p {self.port} '
                    f'-d {self.dbname} -f "{temp_file_path}"'
               )
               result = await self.run_command(command)
               return result
          except Exception:
               print("❌ Error truncating tables:")
               traceback.print_exc()
               return False
          finally:
               try:
                    if temp_file_path and os.path.exists(temp_file_path):
                         os.remove(temp_file_path)
               except Exception:
                    traceback.print_exc()

     async def create_processed_data_table(self):
          print("📝 Creating 'processed_data' table...")
          sql = """
               CREATE TABLE IF NOT EXISTS public.processed_data (
                    process_id serial PRIMARY KEY,
                    alarm_id integer,
                    "timestamp" timestamp with time zone,
                    user_feedback integer,
                    check_defect_mode varchar,
                    defecttyp_id integer,
                    defect_name varchar,
                    defect_id integer,
                    file_path varchar,
                    filename varchar,
                    revolution varchar,
                    angle varchar,
                    roll_id integer,
                    cam_id integer,
                    bypass_state varchar,
                    coordinate varchar,
                    last_defect_id integer,
                    end_doff varchar,
                    end_angle varchar,
                    roll_end_date timestamp with time zone
               );
               ALTER TABLE IF EXISTS public.processed_data OWNER TO postgres;
          """
          command = f'psql -h {self.server_ip} -U {self.user} -p {self.port} -d {self.dbname} -c "{sql}"'
          try:
               return await self.run_command(command)
          except Exception:
               print("❌ Error creating processed_data table:")
               traceback.print_exc()
               return False

     async def alter_alarm_status(self):
          print("🔧 Altering 'alarm_status' table...")
          sql = """
               ALTER TABLE IF EXISTS alarm_status
               ADD COLUMN IF NOT EXISTS check_defect_mode varchar;
          """
          command = f'psql -h {self.server_ip} -U {self.user} -p {self.port} -d {self.dbname} -c "{sql}"'
          try:
               return await self.run_command(command)
          except Exception:
               print("❌ Error altering alarm_status table:")
               traceback.print_exc()
               return False

     async def set_timezone(self):
          print("🌏 Setting timezone to 'Asia/Kolkata'...")
          command = (
               f'psql -h {self.server_ip} -U {self.user} -p {self.port} -d "{self.dbname}" '
               f'-c "ALTER DATABASE \\"{self.dbname}\\" SET TIMEZONE TO \'Asia/Kolkata\';"'
          )
          try:
               return await self.run_command(command)
          except Exception:
               print("❌ Error setting timezone:")
               traceback.print_exc()
               return False

     async def run_command(self, command):
          print(f"⚙️ Running command:\n{command}")
          start = time.time()
          env = os.environ.copy()
          env["PGPASSWORD"] = self.password_pg
          try:
               proc = await asyncio.create_subprocess_shell(
                    command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env=env
               )
               stdout_data = bytearray()
               while True:
                    chunk = await proc.stdout.read(1024 * 1024)
                    if not chunk:
                         break
                    stdout_data.extend(chunk)
               stderr = await proc.stderr.read()
               await proc.wait()
               elapsed = time.time() - start
               if proc.returncode == 0:
                    print(f"✅ Command succeeded in {elapsed:.2f} seconds.")
                    return True
               else:
                    print(f"❌ Command failed in {elapsed:.2f} seconds:\n{stderr.decode()}")
                    return False
          except Exception:
               print("❌ Error running command:")
               traceback.print_exc()
               return False

     async def run(self):
          print("\n🚀 Starting schema-only restore pipeline...\n")
          try:
               if not all([self.dbname, self.machine_ip, self.server_ip]):
                    print("❌ Missing required parameters (dbname, machine_ip, server_ip).")
                    return
               if not await self.check_database_exists():
                    print(f"❌ Source database '{self.source_dbname}' not found on {self.machine_ip}. Exiting.")
                    return
               success = await self.extract_and_restore_schema()
               if not success:
                    print("❌ Schema restore failed. Exiting.")
                    return
               await self.truncate_all_tables()
               await self.create_processed_data_table()
               await self.alter_alarm_status()
               await self.set_timezone()
               print(f"\n✅ '{self.dbname}' schema successfully restored and configured on {self.server_ip}.")
          except Exception:
               print("❌ Error in run pipeline:")
               traceback.print_exc()
