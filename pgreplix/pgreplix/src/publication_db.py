import asyncio
import subprocess
import traceback
from src.db import Execute, ClientSideDb

class RemotePublicationManager:
    def __init__(
        self,
        dbconnection,  
        pg_username="postgres",
        pg_password="55555",
        pg_dbname="knitting",
        pg_port="5432",
    ):
        self.dbconnection = dbconnection
        self.PG_USERNAME = pg_username
        self.PG_PASSWORD = pg_password
        self.PG_DBNAME = pg_dbname
        self.PG_PORT = pg_port

    async def return_publication_details(self):
        
        try:
            print(self.dbconnection["pgreplix"]) 
            query = "SELECT * FROM publication_details ORDER BY replication_name ASC"
            publication = await self.dbconnection["pgreplix"].select(query)
            return publication if publication else []
        except Exception:
            traceback.print_exc()
            return []

    async def create_publication(self, host_info):
        try:
            mill = host_info["replication_name"]
            host = host_info["machine_ip"]
            ssh_command = f"""
            ssh -o StrictHostKeyChecking=no {self.PG_USERNAME}@{host} "PGPASSWORD='{self.PG_PASSWORD}' psql -U {self.PG_USERNAME} -d {self.PG_DBNAME} -p {self.PG_PORT} -c \\"CREATE PUBLICATION {mill}_publication FOR ALL TABLES WITH (publish='insert, update');\\""
            """
            await asyncio.to_thread(
                subprocess.run,
                ssh_command,
                shell=True,
                check=True,
                capture_output=True,
                text=True,
            )
            print(f"✅ [{host}] Publication '{mill}_publication' created successfully!")
        except subprocess.CalledProcessError as e:
            print(f"❌ [{host}] Error creating publication:\n{e.stderr}")
        except Exception:
            traceback.print_exc()

    async def create_all_publications(self):
        try:
            hosts = await self.return_publication_details()
            print("hosts",hosts)
            if not hosts:
                print("⚠ No publication details found.")
                return []
            tasks = [self.create_publication(host) for host in hosts]
            await asyncio.gather(*tasks)
            return [host["machine_ip"] for host in hosts]
        except Exception:
            traceback.print_exc()
            return []
