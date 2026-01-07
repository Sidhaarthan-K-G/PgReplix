import asyncio
import subprocess
import traceback
from src.db import Execute, ClientSideDb


class RemoteSubscriptionManager:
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

     async def return_subscription_details(self):
          try:
               query = "SELECT * FROM subscription_details ORDER BY replication_name ASC"
               subscription = await self.dbconnection["pgreplix"].select(query)
               return subscription if subscription else []
          except Exception:
               traceback.print_exc()
               return []

     async def create_subscription(self, host_info):
          print("Host_Info:", host_info)
          mill = host_info["replication_name"]
          publisher_host = host_info["machine_ip"]  
          subscriber_host = host_info[
               "server_ip"
          ]  
          db_name = host_info["dbname"]
          live_data = host_info.get("live_data", True)

          
          if live_data:
               subscription_query = f"""
                    CREATE SUBSCRIPTION {mill}_subscription 
                    CONNECTION 'host={publisher_host} port=5432 user={self.PG_USERNAME} dbname={self.PG_DBNAME} connect_timeout=60 password={self.PG_PASSWORD} sslmode=prefer'
                    PUBLICATION {mill}_publication
                    WITH (copy_data = false);
                    """
          else:
               subscription_query = f"""
                    CREATE SUBSCRIPTION {mill}_subscription 
                    CONNECTION 'host={publisher_host} port=5432 user={self.PG_USERNAME} dbname={self.PG_DBNAME} connect_timeout=60 password={self.PG_PASSWORD} sslmode=prefer'
                    PUBLICATION {mill}_publication;
                    """

          
          cmd = (
               f"PGPASSWORD='{self.PG_PASSWORD}' "
               f"psql -h {subscriber_host} -U {self.PG_USERNAME} -p {self.PG_PORT} -d {db_name} "
               f'-c "{subscription_query.strip()}"'
          )

          try:
               print(
                    f"✅ [{subscriber_host}] Subscription '{mill}_subscription' created successfully!"
               )
               
               process = await asyncio.create_subprocess_shell(
                    cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
               )
               stdout, stderr = await process.communicate()
               if process.returncode == 0:
                    print(stdout.decode())
               else:
                    print(stderr.decode())
          except Exception:
               traceback.print_exc()

     async def create_all_subscriptions(self):
          try:
               hosts = await self.return_subscription_details()
               if not hosts:
                    print("⚠ No subscription details found.")
                    return []

               tasks = [self.create_subscription(host) for host in hosts]
               await asyncio.gather(*tasks)
               return [host["host"] for host in hosts]
          except Exception:
               traceback.print_exc()
               return []
