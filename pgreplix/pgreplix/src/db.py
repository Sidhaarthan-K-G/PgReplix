import asyncio, asyncpg, traceback, subprocess


class Execute:
    def __init__(self, database="central_database", host="100.110.255.110"):
        self.database = database
        self.host = host
        self.db_pool = None

    async def connect(self, retries=3, delay=2):
        if self.db_pool is None:
            for attempt in range(retries):
                try:
                    async def init_connection(conn):
                        await conn.execute("SET timezone TO 'Asia/Kolkata'")
                    self.db_pool = await asyncpg.create_pool(
                        database=self.database,
                        user="postgres",
                        password="55555",
                        host=self.host,
                        port="5432",
                        ssl="disable",
                        min_size=5,
                        max_size=20,
                        init=init_connection,
                        # command_timeout=30,
                    )
                    print(f"✅ Connected to {self.database}")
                    return
                except Exception:
                    traceback.print_exc()
                    await asyncio.sleep(delay)
            print("🚨 Max retries reached. Could not connect to database.")

    async def close(self):
        if self.db_pool:
            await self.db_pool.close()
            self.db_pool = None

    async def select(self, query, *args):
        if self.db_pool is None:
            await self.connect()
        async with self.db_pool.acquire() as conn:
            try:
                rows = await conn.fetch(query, *args)
                main_data = [dict(row) for row in rows]

                # for data in main_data:
                #     row_dict = dict(data)
                #     if 'timestamp' in row_dict and isinstance(row_dict['timestamp'], datetime):
                #         # Convert UTC to IST
                #         row_dict['timestamp'] = row_dict['timestamp'].astimezone(IST)
                #         data = row_dict

                return main_data
            except Exception:
                traceback.print_exc()
                return False

    async def update(self, query, *args):
        if self.db_pool is None:
            await self.connect()
        async with self.db_pool.acquire() as conn:
            try:
                await conn.execute(query, *args)
                return True
            except Exception:
                traceback.print_exc()
                return False

    async def insert(self, query, *args):
        if self.db_pool is None:
            await self.connect()
        async with self.db_pool.acquire() as conn:
            try:
                await conn.execute(query, *args)
                return True
            except Exception:
                traceback.print_exc()
                return False

    async def insert_return_id(self, query, return_column, *args):
        if self.db_pool is None:
            await self.connect()
        async with self.db_pool.acquire() as conn:
            try:
                row = await conn.fetchrow(query, *args)
                return row[return_column] if row else None
            except Exception:
                traceback.print_exc()
                return None

    async def update_return_id(self, query, return_column, *args):
        if self.db_pool is None:
            await self.connect()
        async with self.db_pool.acquire() as conn:
            try:
                row = await conn.fetchrow(query, *args)
                return row[return_column] if row else None
            except Exception:
                traceback.print_exc()
                return None


class ClientSideDb:
    def __init__(self, db: Execute):
        self.execute = db
        self.dbconnection = {}

    async def connect_all_db(self):
        try:
            all_db_names = await self.mill_machine_name()

            for item in all_db_names:
                db_name = item["db_name"]
                droplet_ip = item["droplet_ip"]
                if "sha--" in db_name:
                    self.dbconnection[db_name] = Execute(db_name, droplet_ip)
                    await self.dbconnection[db_name].connect()

            self.dbconnection["pg_replix"] = Execute("pgreplix", "localhost")
            await self.dbconnection["pg_replix"].connect()
            self.dbconnection["postgres"] = Execute("postgres", "localhost")
            await self.dbconnection["postgres"].connect()
        except Exception:
            traceback.print_exc()
            return []

    async def mill_machine_name(self):
        try:
            query = """
                SELECT *
                FROM public.mill_details
                INNER JOIN public.machine_details
                ON mill_details.milldetails_id = machine_details.milldetails_id
                WHERE ccd_status = '1' and kafka_sts = 2
                ORDER BY mill_details.milldetails_id ASC, machine_details.machinedetail_id ASC
            """
            result = await self.execute.select(query)
            return result if result else []
        except Exception:
            traceback.print_exc()
            return []

    async def insert_replication_details(
        self,
        dbname,
        replication_name,
        machine_ip,
        username,
        password,
        machine_name,
        db_version,
        progress,
        server_ip,
        live_data,
        symbolic_link,
    ):
        try:
            query = """
                INSERT INTO replication_details (
                    dbname, replication_name, machine_ip, username, password, machine_name,
                    db_version, progress, server_ip, live_data, symbolic_link
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                ON CONFLICT (dbname, replication_name) DO UPDATE SET
                    machine_ip     = EXCLUDED.machine_ip,
                    username       = EXCLUDED.username,
                    password       = EXCLUDED.password,
                    machine_name   = EXCLUDED.machine_name,
                    db_version     = EXCLUDED.db_version,
                    progress       = EXCLUDED.progress,
                    server_ip      = EXCLUDED.server_ip,
                    live_data      = EXCLUDED.live_data,
                    symbolic_link  = EXCLUDED.symbolic_link;
            """
            return await self.dbconnection["pg_replix"].insert(
                query,
                dbname,
                replication_name,
                machine_ip,
                username,
                password,
                machine_name,
                db_version,
                str(progress),
                server_ip,
                live_data,
                symbolic_link,
            )

        except Exception:
            traceback.print_exc()
            return False

    async def update_replication_details(
        self, dbname, replication_name, machine_ip, username, password
    ):
        try:
            query = """
                UPDATE replication_details
                SET machine_ip = %s, username = %s, password = %s
                WHERE dbname = %s AND replication_name = %s
            """
            return await self.dbconnection["pg_replix"].update(
                query, machine_ip, username, password, dbname, replication_name
            )
        except Exception:
            traceback.print_exc()
            return False

    async def return_replication_details(self):
        try:
            query = "SELECT * FROM replication_details ORDER BY replication_name ASC"
            replication = await self.dbconnection["pg_replix"].select(query)
            return replication if replication else []
        except Exception:
            traceback.print_exc()
            return []

    async def delete_replication_detail(self, dbname, replication_name):
        try:
            query = """
                DELETE FROM replication_details
                WHERE dbname = $1 AND replication_name = $2
            """
            return await self.dbconnection["pg_replix"].update(
                query, dbname, replication_name
            )
        except Exception:
            traceback.print_exc()
            return False

    async def insert_publication_details(
        self,
        dbname,
        replication_name,
        machine_ip,
        username,
        password,
        machine_name,
        symbolic_link,
    ):
        try:
            query = """
                INSERT INTO publication_details (
                    dbname, replication_name, machine_ip, username, password, machine_name, symbolic_link
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                ON CONFLICT (dbname, replication_name) DO UPDATE SET
                    machine_ip = EXCLUDED.machine_ip,
                    username = EXCLUDED.username,
                    password = EXCLUDED.password,
                    machine_name = EXCLUDED.machine_name,
                    symbolic_link = EXCLUDED.symbolic_link;
            """
            return await self.dbconnection["pg_replix"].insert(
                query,
                dbname,
                replication_name,
                machine_ip,
                username,
                password,
                machine_name,
                symbolic_link,
            )
        except Exception:
            traceback.print_exc()
            return False

    async def return_publication_details(self):
        try:
            query = "SELECT * FROM publication_details ORDER BY replication_name ASC"
            db_key = next(iter(self.dbconnection)) 
            publication = await self.dbconnection[db_key].select(query)
            return publication if publication else []
        except Exception:
            traceback.print_exc()
            return []

    async def delete_publication_detail(self, dbname, replication_name):
        try:
            query = """
                DELETE FROM publication_details
                WHERE dbname = $1 AND replication_name = $2
            """
            return await self.dbconnection["pg_replix"].update(
                query, dbname, replication_name
            )
        except Exception:
            traceback.print_exc()
            return False

    async def insert_subscription_details(
        self,
        dbname,
        replication_name,
        machine_ip,
        username,
        password,
        machine_name,
        live_data,
        server_ip,
    ):
        try:
            query = """
                INSERT INTO subscription_details (
                    dbname, replication_name, machine_ip, username, password, machine_name, live_data, server_ip
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (dbname, replication_name) DO UPDATE SET
                    machine_ip = EXCLUDED.machine_ip,
                    username = EXCLUDED.username,
                    password = EXCLUDED.password,
                    machine_name = EXCLUDED.machine_name,
                    live_data = EXCLUDED.live_data,
                    server_ip = EXCLUDED.server_ip;
            """
            return await self.dbconnection["pg_replix"].insert(
                query,
                dbname,
                replication_name,
                machine_ip,
                username,
                password,
                machine_name,
                live_data,
                server_ip,
            )
        except Exception:
            traceback.print_exc()
            return False

    async def return_subscription_details(self):
        try:
            query = "SELECT * FROM subscription_details ORDER BY replication_name ASC"
            subscription = await self.dbconnection["pg_replix"].select(query)
            return subscription if subscription else []
        except Exception:
            traceback.print_exc()
            return []

    async def delete_subscription_detail(self, dbname, replication_name):
        try:
            query = """
                DELETE FROM subscription_details
                WHERE dbname = $1 AND replication_name = $2
            """
            return await self.dbconnection["pg_replix"].update(
                query, dbname, replication_name
            )
        except Exception:
            traceback.print_exc()
            return False

    async def return_server_details(self):
        try:
            query = "SELECT server_id, server_name, server_ip FROM server_details order by server_name asc;"
            result = await self.dbconnection["pg_replix"].select(query)
            return result if result else []
        except Exception:
            traceback.print_exc()
            return []

    async def fetch_slot_data_by_ip(self, server_ip):
        try:
            query = """
                SELECT server_id, server_name, server_ip
                FROM server_details
                WHERE server_ip = $1
            """
            rows = await self.dbconnection["postgres"].select(query, server_ip)

            return [
                {"server_id": r[0], "server_name": r[1], "server_ip": r[2]}
                for r in rows
            ]
        except Exception:
            traceback.print_exc()
            return []

    async def return_dbname_by_ip(self, ip):
        try:
            query = "SELECT db_name FROM machine_details WHERE droplet_ip = $1;"
            result = await self.execute.select(query, ip)
            dbnames = [
                row["db_name"].strip()
                for row in result
                if "db_name" in row and row["db_name"]
            ]
            return dbnames
        except Exception:
            traceback.print_exc()
            return []

    async def get_repeated_query(self, hostip, db_name, hours):
        try:
            connection_key = f"postgres_{hostip}"
            if connection_key not in self.dbconnection:
                self.dbconnection[connection_key] = Execute("postgres", hostip)
                await self.dbconnection[connection_key].connect()

            conn = self.dbconnection[connection_key]

            if db_name == "postgres":  
                query = """
                    SELECT * FROM public.query_stats
                    WHERE recorded_at >= NOW() - ($1 * INTERVAL '1 hour')
                    ORDER BY id ASC
                """
                results = await conn.select(query, hours)
            else:
                query = """
                    SELECT * FROM public.query_stats
                    WHERE dbname ILIKE $1
                    AND recorded_at >= NOW() - ($2 * INTERVAL '1 hour')
                    ORDER BY id ASC
                """
                results = await conn.select(query, db_name, hours)

            return results
        except Exception:
            traceback.print_exc()
            return []

    async def get_cpu_memory_usage(self, pid, hostip):
        try:
            pid = str(pid)
            remote_cmd = f"ps -p {pid} -o %cpu,%mem --no-headers"
            output = subprocess.check_output(
                [
                    "ssh",
                    "-o",
                    "BatchMode=yes",
                    "-o",
                    "StrictHostKeyChecking=no",
                    "-o",
                    "UserKnownHostsFile=/dev/null",
                    f"root@{hostip}",
                    remote_cmd,
                ],
                text=True,
                timeout=10,
                stderr=subprocess.DEVNULL,
            )
            cpu_mem = output.strip().split()

            if len(cpu_mem) == 2:
                cpu = float(cpu_mem[0])
                mem = float(cpu_mem[1])

                return cpu, mem
            else:
                return None, None

        except subprocess.CalledProcessError as e:
            traceback.print_exc()
        except subprocess.TimeoutExpired:
            traceback.print_exc()
        except Exception as e:
            traceback.print_exc()
        return None, None

    async def get_activity_with_usage(self, db_name, hostip):
        try:
            connection_key = f"{db_name}_{hostip}"
            if connection_key not in self.dbconnection:
                self.dbconnection[connection_key] = Execute(db_name, hostip)
                await self.dbconnection[connection_key].connect()
            dynamic_connection = self.dbconnection[connection_key]
            query = "SELECT pid, datname, usename, query FROM pg_stat_activity;"
            activity = await dynamic_connection.select(query)
            result = []
            for data in activity:

                if db_name == "postgres":
                    pass 
                elif data.get("datname") != db_name:
                    continue 
                try:
                    query_text = data.get("query", "")
                    if not query_text.strip():
                        continue 
                    cpu, mem = await self.get_cpu_memory_usage(data.get("pid"), hostip)
                    if cpu is not None and mem is not None:
                        result.append(
                            {
                                "pid": data.get("pid"),
                                "database": data.get("datname"),
                                "user": data.get("usename"),
                                "query": query_text[:100],
                                "cpu_percent": cpu,
                                "memory_percent": mem,
                            }
                        )
                except Exception as inner_e:
                    traceback.print_exc()
                    

            
            result.sort(key=lambda x: x["cpu_percent"], reverse=True)
            return result

        except Exception:
            traceback.print_exc()
            return []

    async def mark_progress_complete(self, progress: int, row_id: int):
        try:
            query = """
                UPDATE replication_details
                SET progress = $1
                WHERE id = $2
            """
            return await self.dbconnection["pg_replix"].update(
                query, str(progress), int(row_id)
            )  
        except Exception:
            traceback.print_exc()
            return False

    async def get_update_progress_data(self, rows_id):
        try:
            rows_id_tuple = tuple(rows_id)
            if len(rows_id_tuple) == 1:
                query = f"""
                    SELECT id, progress FROM public.replication_details
                    where id = {rows_id_tuple[0]}
                    ORDER BY id ASC;
                """
            else:
                query = f"""
                    SELECT id, progress FROM public.replication_details
                    where id IN {rows_id_tuple}
                    ORDER BY id ASC;
                """

            result = await self.dbconnection["pg_replix"].select(query)
            return result if result else []
        except Exception:
            traceback.print_exc()
            return []
