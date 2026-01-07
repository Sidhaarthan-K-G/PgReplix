import subprocess
import traceback
from src.db import Execute, ClientSideDb

NEW_POSTGRES_SETTINGS = """
# LOGICAL REPLICATION CONFIGURATION
listen_addresses = '*'
wal_level = logical
max_wal_senders = 10
max_replication_slots = 10
"""

class RemoteReplicationConfigurator:

     def __init__(self, client_db: ClientSideDb):
          self.db = client_db

     def _get_conf_paths(self, username):
          try:
               if username == "kniti":
                    return (
                         "/etc/postgresql/12/main/postgresql.conf",
                         "/etc/postgresql/12/main/pg_hba.conf",
                    )
               elif username == "supernova":
                    return (
                         "/etc/postgresql/15/main/postgresql.conf",
                         "/etc/postgresql/15/main/pg_hba.conf",
                    )
               else:
                    raise ValueError(f"Unknown username: {username}")
          except Exception as e:
               print(f"❌ Error getting conf paths: {e}")
               traceback.print_exc()
               raise

     async def update_postgresql_configuration(self, host_info):
          try:
               POSTGRES_CONF_PATH, _ = self._get_conf_paths(host_info["username"])
               escaped_settings = NEW_POSTGRES_SETTINGS.replace("'", "'\\''")
               bash_command = (
                    f"echo '{escaped_settings}' | sudo tee -a {POSTGRES_CONF_PATH}"
               )
               ssh_command = (
                    f"ssh -o StrictHostKeyChecking=no {host_info['username']}@{host_info['machine_ip']} "
                    f"\"echo '{host_info['password']}' | sudo -S bash -c \\\"{bash_command}\\\"\""
               )
               subprocess.run(
                    ssh_command, shell=True, check=True, capture_output=True, text=True
               )
               print(f"✅ [{host_info['machine_ip']}] postgresql.conf updated")
          except Exception as e:
               print(
                    f"❌ Failed to update postgresql.conf for {host_info['machine_ip']}: {e}"
               )
               traceback.print_exc()

     async def update_pg_hba_configuration(self, host_info):
          try:
               _, PG_HBA_CONF_PATH = self._get_conf_paths(host_info["username"])
               pg_hba_entries = [
                    f"host    all             all             {host_info['machine_ip']}/32      md5\n",
                    f"host    all             postgres        {host_info['server_ip']}/32      md5\n",
                    f"host    replication     postgres        {host_info['server_ip']}/32      md5\n",
                    f"hostssl replication     postgres        {host_info['server_ip']}/32      md5\n",
                    f"hostnossl replication   postgres        {host_info['server_ip']}/32      md5\n",
               ]
               pg_hba_settings = "".join(pg_hba_entries)
               pg_hba_settings = "# LOGICAL REPLICATION CONFIGURATION\n" + pg_hba_settings
               escaped_settings = pg_hba_settings.replace("'", "'\\''")
               bash_command = f"echo '{escaped_settings}' | sudo tee -a {PG_HBA_CONF_PATH}"
               ssh_command = (
                    f"ssh -o StrictHostKeyChecking=no {host_info['username']}@{host_info['machine_ip']} "
                    f"\"echo '{host_info['password']}' | sudo -S bash -c \\\"{bash_command}\\\"\""
               )
               subprocess.run(
                    ssh_command, shell=True, check=True, capture_output=True, text=True
               )
               print(f"✅ [{host_info['machine_ip']}] pg_hba.conf updated")
          except Exception as e:
               print(f"❌ pg_hba.conf update failed for {host_info['machine_ip']}: {e}")
               traceback.print_exc()

     async def restart_postgresql(self, host_info):
          try:
               ssh_command = (
                    f"ssh -o StrictHostKeyChecking=no {host_info['username']}@{host_info['machine_ip']} "
                    f"\"echo '{host_info['password']}' | sudo -S systemctl restart postgresql\""
               )
               subprocess.run(
                    ssh_command, shell=True, check=True, capture_output=True, text=True
               )
               print(f"🔄 [{host_info['machine_ip']}] PostgreSQL restarted")
          except Exception as e:
               print(f"❌ Failed to restart PostgreSQL on {host_info['machine_ip']}: {e}")
               traceback.print_exc()
