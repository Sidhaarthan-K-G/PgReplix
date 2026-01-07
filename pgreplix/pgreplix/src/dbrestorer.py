import os
import asyncio
import asyncpg
from io import BytesIO
from mega import Mega
import time
import traceback

class AsyncMegaBackupRestore:
     def __init__(self):
          self.dbname = None
          self.source_dbname = "knitting"
          self.machine_ip = None
          self.server_ip = None

          self.user = "postgres"
          self.password_pg = "55555"
          self.port = 5432

          self.mega = Mega()
          self.mega_session = None
          self.backup_data = None

          self.email = "ksidhaarthan@gmail.com"
          self.password = "Sidhaarthan@123"

     def configure(self, dbname: str, machine_ip: str, server_ip: str):
          self.dbname = dbname
          self.machine_ip = machine_ip
          self.server_ip = server_ip

     async def login(self):
          try:
               print("🔐 Logging into MEGA...")
               self.mega_session = await asyncio.to_thread(self.mega.login, self.email, self.password)
               print("✅ MEGA login successful.")
          except Exception:
               print(f"❌ Error during MEGA login")
               traceback.print_exc()

     async def logout(self):
          try:
               self.mega_session = None
               print("🚪 MEGA session cleared.")
          except Exception:
               print(f"❌ Error during MEGA logout")
               traceback.print_exc()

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
               print(f"❌ Error checking DB existence")
               traceback.print_exc()
               return False

     async def stream_pg_dump(self):
          try:
               print(f"📦 Streaming dump of '{self.source_dbname}' from {self.machine_ip}...")
               env = os.environ.copy()
               env["PGPASSWORD"] = self.password_pg

               start = time.time()
               proc = await asyncio.create_subprocess_exec(
                    "pg_dump",
                    "-h", self.machine_ip,
                    "-U", self.user,
                    "-p", str(self.port),
                    "-F", "c",
                    self.source_dbname,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env=env
               )

               print("📥 Receiving dump stream...")
               stdout_data = bytearray()
               total_read = 0
               last_printed_mb = -1

               while True:
                    chunk = await proc.stdout.read(1024 * 1024)
                    if not chunk:
                         break
                    stdout_data.extend(chunk)
                    total_read += len(chunk)
                    current_mb = total_read // (1024 * 1024)
                    if current_mb > last_printed_mb:
                         print(f"   ⏳ {current_mb} MB received...", end="\r")
                         last_printed_mb = current_mb

               stderr = await proc.stderr.read()
               await proc.wait()
               elapsed = time.time() - start
               print(f"\n🔚 pg_dump finished with return code {proc.returncode}")

               if proc.returncode != 0:
                    print(f"❌ pg_dump failed:\n{stderr.decode()}")
                    return False

               self.backup_data = BytesIO(stdout_data)
               print(f"✅ pg_dump completed in {elapsed:.2f}s, size: {len(stdout_data) // (1024 * 1024)} MB")
               return True

          except Exception:
               print(f"❌ Exception during pg_dump:")
               traceback.print_exc()
               return False

     async def upload_to_mega(self, folder_name="database"):
          try:
               print("☁️ Uploading dump to MEGA from memory...")
               start = time.time()

               files = await asyncio.to_thread(self.mega_session.get_files)
               folder = next(
                    (info for info in files.values()
                    if info["t"] == 1 and info["a"]["n"] == folder_name),
                    None
               )
               if not folder:
                    folder = await asyncio.to_thread(self.mega_session.create_folder, folder_name)

               folder_id = folder["h"] if isinstance(folder, dict) else folder
               temp_path = f"/tmp/{self.dbname}.dump"

               with open(temp_path, "wb") as f:
                    data = self.backup_data.getvalue()
                    f.write(data)
                    size_mb = len(data) / (1024 * 1024)
                    print(f"💾 Dump size to upload: {size_mb:.2f} MB")

               print("🚀 Uploading to MEGA (this may take a while)...")
               await asyncio.to_thread(
                    self.mega_session.upload,
                    temp_path,
                    dest=folder_id,
                    dest_filename=f"{self.dbname}.dump"
               )
               os.remove(temp_path)

               elapsed = time.time() - start
               print(f"✅ Upload to MEGA complete in {elapsed:.2f} seconds.")
          except Exception:
               print(f"❌ Error during upload to MEGA")
               traceback.print_exc()

     async def download_and_restore(self):
          try:
               print("📥 Downloading from MEGA and restoring to target server...")
               start = time.time()

               filename = f"{self.dbname}.dump"
               file = await asyncio.to_thread(self.mega_session.find, filename)
               if not file:
                    raise Exception(f"❌ '{filename}' not found on MEGA.")

               temp_path = f"/tmp/{filename}"
               await asyncio.to_thread(self.mega_session.download, file, dest_path="/tmp")

               if not os.path.exists(temp_path):
                    raise Exception("❌ Downloaded file not found.")

               file_size_mb = os.path.getsize(temp_path) / (1024 * 1024)

               await self.create_database()

               command = f"pg_restore -h {self.server_ip} -p {self.port} -U {self.user} -d {self.dbname} {temp_path}"
               restore_start = time.time()
               success = await self.run_command(command)
               restore_elapsed = time.time() - restore_start

               os.remove(temp_path)
               total_elapsed = time.time() - start

               if success:
                    print(f"✅ Downloaded {file_size_mb:.2f} MB and restored in {restore_elapsed:.2f}s (total: {total_elapsed:.2f}s).")
               else:
                    print(f"❌ Restore failed after {restore_elapsed:.2f}s (total: {total_elapsed:.2f}s).")
               return success
          except Exception:
               print(f"❌ Error during download and restore:")
               traceback.print_exc()
               return False

     async def create_database(self):
          try:
               print(f"📂 Creating database '{self.dbname}' on target...")
               command = f'psql -h {self.server_ip} -U {self.user} -p {self.port} -c "CREATE DATABASE \\"{self.dbname}\\";"'
               return await self.run_command(command)
          except Exception:
               print(f"❌ Error creating database")
               traceback.print_exc()
               return False

     async def truncate_all_tables(self):
          try:
               print(f"🧹 Truncating selected tables in '{self.dbname}'...")
               truncate_sql = """
               TRUNCATE TABLE 
                    combined_alarm_defect_details,
                    alarm_status,
                    defect_details,
                    rotation_details,
                    roll_details
               CASCADE;
               """
               command = (
                    f'psql -h {self.server_ip} -U {self.user} -p {self.port} '
                    f'-d {self.dbname} -c "{truncate_sql}"'
               )
               return await self.run_command(command)
          except Exception:
               print(f"❌ Error truncating tables")
               traceback.print_exc()
               return False

     async def create_processed_data_table(self):
          try:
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
               return await self.run_command(command)
          except Exception:
               print(f"❌ Error creating processed_data table")
               traceback.print_exc()
               return False

     async def alter_alarm_status(self):
          try:
               print("🔧 Altering 'alarm_status' table...")
               sql = """
                    ALTER TABLE IF EXISTS alarm_status
                    ADD COLUMN IF NOT EXISTS check_defect_mode varchar;
               """
               command = f'psql -h {self.server_ip} -U {self.user} -p {self.port} -d {self.dbname} -c "{sql}"'
               return await self.run_command(command)
          except Exception:
               print(f"❌ Error altering alarm_status table")
               traceback.print_exc()
               return False

     async def set_timezone(self):
          try:
               print("🌏 Setting timezone to 'Asia/Kolkata'...")
               command = (
                    f'psql -h {self.server_ip} -U {self.user} -p {self.port} -d "{self.dbname}" '
                    f'-c "ALTER DATABASE \\"{self.dbname}\\" SET TIMEZONE TO \'Asia/Kolkata\';"'
               )
               return await self.run_command(command)
          except Exception:
               print(f"❌ Error setting timezone")
               traceback.print_exc()
               return False

     async def run_command(self, command):
          try:
               print(f"⚙️ Running command:\n{command}")
               start = time.time()

               env = os.environ.copy()
               env["PGPASSWORD"] = self.password_pg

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
               print(f"❌ Exception running command")
               traceback.print_exc()
               return False

     async def run(self):
          try:
               print("\n🚀 Starting full backup and restore pipeline...\n")

               if not all([self.dbname, self.machine_ip, self.server_ip]):
                    print("❌ Missing required parameters (dbname, machine_ip, server_ip).")
                    return

               if not await self.check_database_exists():
                    print(f"❌ Source database '{self.source_dbname}' not found on {self.machine_ip}. Exiting.")
                    return

               await self.login()

               dump_success = await self.stream_pg_dump()
               if not dump_success:
                    print("❌ pg_dump failed. Exiting.")
                    return

               await self.upload_to_mega()

               if not await self.download_and_restore():
                    print("❌ Restore failed.")
                    return

               await self.truncate_all_tables()
               await self.create_processed_data_table()
               await self.alter_alarm_status()
               await self.set_timezone()
               await self.logout()

               print(f"\n✅ '{self.dbname}' successfully restored and configured on {self.server_ip}'.")
          except Exception:
               print(f"❌ Exception in pipeline")
               traceback.print_exc()
