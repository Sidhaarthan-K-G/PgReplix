import json, os, psycopg2, logging # type: ignore
from psycopg2.extras import RealDictCursor # type: ignore


class Execute:
    """
    This class provides methods to execute SELECT, INSERT, and UPDATE queries on a PostgreSQL database.
    """

    # This class provides methods to execute SELECT, INSERT, and UPDATE queries on a PostgreSQL database.
    # Each method handles database connection, query execution, error handling, and reconnecting if necessary.

    def select(self, db_config, query, parameters=None):
        """
        Execute a SELECT query on the database.

        Args:
            db_config (dict): Database connection parameters.
            query (str): SQL query to execute.
            parameters (tuple, optional): Parameters to pass to the query.

        Returns:
            list or None: List of tuples containing query results, or None if an error occurs.
        """
        connection = None
        try:
            connection = psycopg2.connect(**db_config)
            cursor = connection.cursor()
            cursor.execute(query, parameters)
            return cursor.fetchall()
        except psycopg2.Error as e:
            print("Error executing SELECT query:", e)
            return None
        except psycopg2.OperationalError as e:
            print("OperationalError occurred. Reconnecting...")
            return self.select(db_config, query, parameters)
        finally:
            if connection:
                cursor.close()
                connection.close()

    

    def insert(self, db_config, query, parameters=None):
        """
        Execute an INSERT query on the database.

        Args:
            db_config (dict): Database connection parameters.
            query (str): SQL query to execute.
            parameters (tuple, optional): Parameters to pass to the query.

        """
        connection = None
        try:
            connection = psycopg2.connect(**db_config)
            cursor = connection.cursor()
            cursor.execute(query, parameters)
            connection.commit()
            print("Data inserted successfully.")
        except psycopg2.Error as e:
            print("Error inserting data:", e)
        except psycopg2.OperationalError as e:
            print("OperationalError occurred. Reconnecting...")
            self.insert(db_config, query, parameters)
        finally:
            if connection:
                cursor.close()
                connection.close()

    def update(self, db_config, query, parameters=None):
        """
        Execute an UPDATE query on the database.

        Args:
            db_config (dict): Database connection parameters.
            query (str): SQL query to execute.
            parameters (tuple, optional): Parameters to pass to the query.

        Returns:
            bool: True if the update was successful, False otherwise.
        """
        connection = None
        try:
            connection = psycopg2.connect(**db_config)
            cursor = connection.cursor()
            cursor.execute(query, parameters)
            connection.commit()
            print("Record updated successfully.")
            return True
        except psycopg2.Error as e:
            print("Error updating record:", e)
            return False
        except psycopg2.OperationalError as e:
            print("OperationalError occurred. Reconnecting...")
            self.update(db_config, query, parameters)
        finally:
            if connection:
                cursor.close()
                connection.close()


class Database:
    """
    This class manages operations related to fetching, inserting, updating, and validating data in PostgreSQL databases.
    """

    def __init__(self):
        self.db_config = {
            "user": "postgres",
            "password": "55555",
            "host": "localhost",
            "port": "5432",
            "database": "pgreplix",
        }

        
    def insert_replication_details(self, dbname, replication_name, machine_ip, username, password):
        query = """
            INSERT INTO replicaon_details (dbname, replication_name, machine_ip, username, password)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (dbname, replication_name) DO UPDATE SET
                machine_ip = EXCLUDED.machine_ip,
                username = EXCLUDED.username,
                password = EXCLUDED.password;
        """
        params = (dbname, replication_name, machine_ip, username, password)
        executor = Execute()
        executor.insert(self.db_config, query, params)

    def update_replication_details(self, dbname, replication_name, machine_ip, username, password):
        
        query = """
            UPDATE replicaon_details
            SET machine_ip = %s, username = %s, password = %s
            WHERE dbname = %s AND replication_name = %s
        """
        params = (machine_ip, username, password, dbname, replication_name)
        print("Executing query:", query)
        print("With parameters:", params)
        executor = Execute()
        return executor.update(self.db_config, query, params)

    def return_server_details(self):
        query = "SELECT server_id, server_name, server_ip FROM server_details;"
        executor = Execute()
        return executor.select(self.db_config, query)


    def fetch_slot_data_by_ip(self, server_ip):
        query = """
            SELECT server_id, server_name, server_ip
            FROM server_details
            WHERE server_ip = %s
        """
        params = (server_ip,)
        executor = Execute()
        result = executor.select(self.db_config, query, params)
        print("Raw DB result:", result)  # debug print

        # Convert list of tuples to list of dicts
        converted = [
            {"server_id": r[0], "server_name": r[1], "server_ip": r[2]}
            for r in result
        ]
        print("Converted result:", converted)  # debug print
        return converted

    # """
    # def retuen _dbname(ip)    # Define the DB connection config
        # db_config = {
        #     'host': '100.110.255.110',
        #     'database': 'central_database',
        # }

        # query = "SELECT db_name FROM machine_details WHERE droplet_ip = %s;"
        # params = (ip,)

        # executor = Execute()
        # result = executor.select(db_config, query, params)

        # if result:
        #     return result[0][0]  # Return the first db_name
        # return None
    #     self.db_con[host]=100.110.255.110
    #     self.db_conf[db_name]=central_database
    #     central_database=# select db_name from machine_details where droplet_ip ='100.99.9.108';
    #     retuen db_names

        
    # """

    def return_dbname_by_ip(self, ip):
        # Override the self.db_config for this specific call
        custom_config = {
            'host': '100.110.255.110',
            'database': 'central_database',
            'user': 'postgres',
            'password': '55555',
            'port': '5432',
        }

        print("Using DB config:", custom_config)

        query = "SELECT db_name FROM machine_details WHERE droplet_ip = %s;"
        
        params = (ip,)

        executor = Execute()
        result = executor.select(custom_config, query, params)
        print("Query Result:", result)

        # Return a flat list of all db_name values
        return [row[0] for row in result] if result else []




