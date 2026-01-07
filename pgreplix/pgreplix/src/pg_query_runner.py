import subprocess
from typing import Dict, List, Optional


class PGQueryRunner:
    def __init__(
        self,
        username: str = "postgres",
        password: str = "55555",
        dbname: str = "postgres",
        port: str = "5432"
    ) -> None:
        self.username = username
        self.password = password
        self.dbname = dbname
        self.port = port

    def run_query(self, host: str, choice: int) -> Optional[List[Dict[str, str]]]:
        query_map = {
            1: "SELECT * FROM pg_stat_subscription;",
            2: "SELECT * FROM pg_subscription;"
        }

        query = query_map.get(choice)
        if not query:
            print("❌ Invalid choice. Please use 1 or 2.")
            return None

        
        if not host:
            print("❌ HOST not provided in host_info.")
            return None

        command = (
            f"PGPASSWORD='{self.password}' psql -h {host} -U {self.username} "
            f"-p {self.port} -d {self.dbname} -c \"{query}\""
        )

        print(f"Running: {command}")

        try:
            result = subprocess.run(
                command, shell=True, check=True, text=True, capture_output=True
            )
            return self._parse_psql_output(result.stdout)

        except subprocess.CalledProcessError as e:
            print(f"❌ Error running query on {host}: {e}")
            return None

    def _parse_psql_output(self, output: str) -> List[Dict[str, str]]:
        lines = output.strip().splitlines()
        content_lines = [line for line in lines if line and not line.startswith('(')]

        if len(content_lines) < 2:
            return []

        headers = [h.strip() for h in content_lines[0].split('|')]
        data_lines = content_lines[2:]

        result = []
        for line in data_lines:
            values = [v.strip() for v in line.split('|')]
            if len(values) == len(headers):
                result.append(dict(zip(headers, values)))

        return result



# runner = PGQueryRunner()
# host_info = {"HOST": "100.110.255.110"}

# choice = 2  # 1 for pg_stat_subscription, 2 for pg_subscription
# slot_details = runner.run_query(host_info, choice)
  